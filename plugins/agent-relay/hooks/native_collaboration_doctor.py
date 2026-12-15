"""Report agent-relay's health on this Mac, read only (ops-commands D42).

Each check is ``{check, state, detail, next}`` with state ``ok``, ``warn`` or ``fail``. Nothing is written: host files
and the mailbox are only read, the probe runs on disposable data outside the runtime, and no session is started.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import json
import plistlib
import os
import platform as python_platform
from pathlib import Path
import re
import shlex
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from typing import Any, Callable, Iterable

from native_collaboration_adapters import CLAUDE_SERVER_NAME, CODEX_SERVER_NAME
from node_select import NodeSelectError, select_node, toml_table
from native_collaboration_runtime import (MAILBOX_SCHEMA_VERSIONS, MAILBOX_TOOLS, RESTART_NEXT, NativeRuntimeError,
                                          launcher_path, live_claude_sessions, open_mailbox_read_only, pid_alive,
                                          probe_runtime, runtime_own_list, status)

DEFAULT_MAX_PENDING = 100
OLD_BRIDGE = "/.spec-guard/native-collaboration/dist/server.js"


def _check(name: str, state: str, detail: str, next_step: str = "") -> dict[str, str]:
    return {"check": name, "state": state, "detail": detail, "next": next_step}


def _snapshot(database: Path, workdir: Path) -> Path:
    """Copy a SQLite file with its WAL and SHM by plain reads, so the live mailbox stays untouched."""
    workdir.mkdir(parents=True, exist_ok=True)
    copy = workdir / database.name
    for suffix in ("", "-wal", "-shm"):
        source = Path(str(database) + suffix)
        if source.is_file():
            shutil.copyfile(source, Path(str(copy) + suffix))
    return copy


def codex_auto_approval(path: Path) -> tuple[bool, str]:
    """Is the user's own Codex default auto-approved (guardian review or ``never`` at top level; unreadable fails closed)?
    Information only: since wake-any-mode (D140) woken peer turns run under the task's own settings."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return False, f"{path} does not exist (Codex defaults)"
    except (OSError, UnicodeError):
        return True, f"{path} could not be read, so auto-approval cannot be ruled out"
    for line in text.splitlines():
        if re.match(r"\s*\[", line):
            break
        key = re.match(r"\s*([A-Za-z_]+)\s*=", line)
        if not key or key.group(1) not in ("approvals_reviewer", "approval_policy"):
            continue
        value = re.match(r"""\s*[A-Za-z_]+\s*=\s*(?:"([^"]*)"|'([^']*)')\s*(?:#.*)?$""", line)
        if not value:
            return True, f"{path}: {key.group(1)} has a value that cannot be read, so auto-approval cannot be ruled out"
        found = value.group(1) if value.group(1) is not None else value.group(2)
        if key.group(1) == "approvals_reviewer" and found == "guardian_subagent":
            return True, f'{path} sets approvals_reviewer = "guardian_subagent" (AI auto-review)'
        if key.group(1) == "approval_policy" and found == "never":
            return True, f'{path} sets approval_policy = "never"'
    return False, f"{path} asks a person for approval"


def _runtime(root: Path) -> tuple[dict[str, str], bool]:
    try:
        current = status(root)
    except NativeRuntimeError as error:  # an unreadable swap journal (upgrade-recovery D109)
        return _check("runtime", "fail", str(error), "show the journal to the user; do not move anything"), False
    if current["state"] == "interrupted":
        journal = current["journal"]
        return _check("runtime", "fail", f"a runtime {journal['kind']} stopped half way (step {journal['step']})",
                      "close every session using the mailbox, then run native_collaboration_runtime.py "
                      "recover --confirm after the user agrees"), False
    if current["state"] == "uninstalled":
        return _check("runtime", "warn", f"runtime build removed; message history kept at {current['history']}",
                      "install it again to use agent-relay (the history is kept), or delete it yourself"), False
    if current["state"] != "ready":
        return _check("runtime", "fail", f"runtime at {root} is {current['state']}"
                      + (f": {current['diagnostic']}" if current.get("diagnostic") else ""),
                      "install it with native_collaboration_runtime.py install (after the user agrees)"), False
    if not current["bridge"]["current"]:
        upgrade = "close the sessions using the mailbox, then run upgrade --confirm after the user agrees"
        bridge = current["bridge"]
        if bridge["source"] == "vendored" and runtime_own_list(root, bridge["tree"]) is None:
            # runtime-mark-scope D249 fallback: the runtime's own list is missing, unreadable, a symlink or not the
            # recorded one, so only the whole lists could be compared; that says nothing about the runtime files.
            return _check("runtime", "warn", "runtime is ready but its UPSTREAM.sha256 cannot be checked against its "
                          "manifest, so it was compared by the whole list, which differs from this plugin's",
                          upgrade), True
        # runtime-mark-scope D248: only a change in the files the runtime is built from gets here, not tests or docs.
        return _check("runtime", "warn", "runtime is ready but the runtime's bridge files are older than this plugin's",
                      upgrade), True
    return _check("runtime", "ok", "runtime ready; bridge matches this plugin"), True


def _probe(root: Path, probe: Callable[[Path], dict[str, Any]], used: str = "") -> dict[str, str]:
    result = probe(root)
    if result.get("state") != "ready":
        return _check("probe", "fail", "the bridge did not start cleanly" + used + ": "
                      + str(result.get("diagnostic", result)),
                      "check Node and the runtime build; reinstall or upgrade after the user agrees")
    return _check("probe", "ok", f"the bridge starts{used} and lists {result.get('toolCount')} tools")


def _probe_with_selected_node(root: Path, node: str | None, claude_json: Path, codex_config: Path,
                              selector: Callable[..., Any] = select_node) -> dict[str, str]:
    """Probe with the node the host entries pin, as the controller does (round2-fixes D50, round 2 R2-1)."""
    try:
        selected = selector(node, claude_json=claude_json, codex_config=codex_config)
    except NodeSelectError as error:
        return _check("probe", "fail", error.detail, "install Node 22.5.0 or newer, or pass --node <path>")
    return _probe(root, lambda r: _probe_outside(r, str(selected.path)),
                  f" with node {selected.path} ({selected.version}, from {selected.source})")


def _toolchain(node: str | None, claude_json: Path, codex_config: Path, selector: Callable[..., Any]) -> dict[str, str]:
    """ci-macos D81: the Python running doctor and the node it would use, so a log or a report needs no guessing."""
    python = f"python {sys.executable} ({python_platform.python_version()})"
    try:
        selected = selector(node, claude_json=claude_json, codex_config=codex_config)
    except NodeSelectError as error:
        return _check("toolchain", "warn", f"{python}; no usable node: {error.detail}",
                      "install Node 22.5.0 or newer, or pass --node <path>")
    return _check("toolchain", "ok", f"{python}; node {selected.path} ({selected.version}, from {selected.source})")


def _mailbox(database: Path, original: Path | None = None) -> dict[str, str]:
    """Read `database` (a private copy of `original`)."""
    original = original or database
    if not original.exists():
        return _check("mailbox", "ok", "no mailbox yet; the bridge creates it on first use")
    try:
        with closing(open_mailbox_read_only(database)) as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in MAILBOX_SCHEMA_VERSIONS:
                return _check("mailbox", "fail", f"mailbox schema {version} is not one this plugin reads "
                              f"({', '.join(map(str, MAILBOX_SCHEMA_VERSIONS))})",
                              "update the agent-relay plugin or the runtime so they match")
            integrity = connection.execute("PRAGMA quick_check").fetchone()[0]
            if integrity != "ok":
                return _check("mailbox", "fail", f"quick_check: {integrity}",
                              "restore the newest backup under runtime/mailbox/backups after the user agrees")
            columns = {row[1] for row in connection.execute("PRAGMA table_info(messages)")}
            backlog: list[tuple[str, int]] = []
            if "delivery_state" in columns:
                backlog = connection.execute(
                    """SELECT m.to_agent, COUNT(*) FROM messages m
                       WHERE m.to_agent != '*' AND COALESCE(m.delivery_state, 'queued') IN ('queued', 'sending', 'unknown')
                         AND NOT EXISTS (SELECT 1 FROM acknowledgements a WHERE a.message_id = m.id AND a.agent = m.to_agent)
                       GROUP BY m.to_agent ORDER BY 2 DESC""").fetchall()
    except sqlite3.Error as error:
        return _check("mailbox", "fail", f"cannot read the mailbox: {error}", "run status, then check the file")
    cap = DEFAULT_MAX_PENDING
    try:
        cap = int(os.environ.get("BRIDGE_MAX_PENDING_PER_RECIPIENT", cap))
    except ValueError:
        pass
    size = original.stat().st_size
    full = [(agent, count) for agent, count in backlog if count >= cap * 0.8]
    if full:
        return _check("mailbox", "warn", "undelivered backlog near the cap of %d: %s" % (
            cap, ", ".join(f"{agent}: {count}" for agent, count in full)),
            "ask those recipients to read their inbox, or retire identities nobody uses")
    measured = (f"largest backlog {backlog[0][0]}: {backlog[0][1]}" if backlog else "no undelivered backlog") \
        if "delivery_state" in columns else "backlog not measured (schema 2 has no delivery state)"
    return _check("mailbox", "ok", f"schema {version}, quick_check ok, {size} bytes, {measured}")


def _hosts(root: Path, codex_config: Path, claude_json: Path) -> dict[str, str]:
    server = str(root / "dist" / "server.js")
    database = str(root / "mailbox" / "bridge.sqlite")
    problems: list[str] = []
    attached: list[str] = []
    try:
        codex_text = codex_config.read_text(encoding="utf-8") if codex_config.exists() else ""
    except (OSError, UnicodeError):
        codex_text = None
        problems.append(f"{codex_config} cannot be read")
    if codex_text:
        table = toml_table(codex_text, f"[mcp_servers.{CODEX_SERVER_NAME}]")
        env = toml_table(codex_text, f"[mcp_servers.{CODEX_SERVER_NAME}.env]") or {}
        if table is not None:
            attached.append("Codex")
            if table.get("args") != [server] or env.get("BRIDGE_DB_PATH") != database:
                problems.append("the Codex entry points at another runtime")
            if table.get("enabled_tools") != list(MAILBOX_TOOLS):
                problems.append("the Codex entry does not enable exactly the ten mailbox tools")
    try:
        claude = json.loads(claude_json.read_text(encoding="utf-8")) if claude_json.exists() else {}
    except (OSError, UnicodeError, ValueError):
        claude = {}
        problems.append("the Claude settings cannot be read")
    entry = (claude.get("mcpServers") or {}).get(CLAUDE_SERVER_NAME) if isinstance(claude, dict) else None
    if isinstance(entry, dict):
        attached.append("Claude")
        if entry.get("args") != [server] or (entry.get("env") or {}).get("BRIDGE_DB_PATH") != database:
            problems.append("the Claude entry points at another runtime")
    if problems:
        return _check("host-entries", "fail", "; ".join(problems),
                      "reinstall the host entry with native_collaboration_adapters.py after the user agrees")
    if not attached:
        return _check("host-entries", "warn", "agent-relay is not attached to Claude or Codex",
                      "attach it with native_collaboration_adapters.py install-claude / install-codex after the user agrees")
    return _check("host-entries", "ok", "attached to " + " and ".join(attached) + "; entries match this runtime")


def _codex_approval(codex_config: Path, mailbox: Path) -> dict[str, str]:
    """wake-any-mode D144 (replaces codex-gated-wake D68): say what governs which turn; there is no gate any more."""
    _auto, reason = codex_auto_approval(codex_config)
    detail = (f"{reason}. That default covers the user's own turns; the App's approval selector applies per turn and "
              "is not stored in config.toml. Woken peer turns run under the task's own approval and sandbox settings "
              "(mailbox tools pre-approved when installed); peer content stays untrusted")
    off = mailbox / "codex-gate.off"
    if off.exists():
        detail += f". {off} was left by an older bridge and is no longer used; the user may delete it"
    return _check("codex-approval", "ok", detail)


# presence-and-approval D149: the same states and rules as the bridge's presence.ts (bridge_agents presence).
PRESENCE_WORDS = {
    "waiting-approval": "its Claude session waits for the user's approval on a permission prompt; pings will not be handled",
    "waiting-input": "its Claude session waits for input; pings will not be handled",
    "stopped": "its Claude session is not running",
}


def claude_presence(session: dict[str, Any] | None) -> str:
    """running, waiting-approval, waiting-input or stopped for one live-session registry entry (None: not live)."""
    if session is None:
        return "stopped"
    if session.get("status") != "waiting":
        return "running"
    waiting_for = session.get("waitingFor")
    return "waiting-approval" if isinstance(waiting_for, str) and "permission" in waiting_for.lower() else "waiting-input"


def _wake_bindings(database: Path, sessions_dir: Path, alive: Callable[[int], bool]) -> dict[str, str]:
    if not database.exists():
        return _check("wake-bindings", "ok", "no mailbox yet")
    try:
        with closing(open_mailbox_read_only(database)) as connection:
            rows = connection.execute(
                "SELECT w.agent, w.target FROM wake_targets w JOIN agents a ON a.name = w.agent "
                "WHERE a.retired_at IS NULL ORDER BY w.agent").fetchall()
    except sqlite3.Error as error:
        return _check("wake-bindings", "fail", f"cannot read wake bindings: {error}", "run status, then check the file")
    sessions = live_claude_sessions(sessions_dir, alive)
    notes: list[str] = []
    problems: list[str] = []
    for agent, raw in rows:
        try:
            target = json.loads(raw)
        except ValueError:
            problems.append(f"{agent}: unreadable binding")
            continue
        if target.get("app") == "codex":
            notes.append(f"{agent}: unknown (Codex task; doctor does not ask the Codex app)")
            continue
        state = claude_presence(sessions.get(target.get("sessionId")))
        if state == "running":
            notes.append(f"{agent}: running")
        else:
            problems.append(f"{agent}: {state} ({PRESENCE_WORDS[state]})")
    if problems:
        return _check("wake-bindings", "warn", "; ".join(problems + notes),
                      "answer the prompt in that session yourself; have its owner unbind (wake: null) or retire a closed one")
    return _check("wake-bindings", "ok", "; ".join(notes) or "no wake-bound identities")


SCRIPT_EDITOR = "com.apple.ScriptEditor2"
TERMINAL_NOTIFIER = "fr.julienxx.oss.terminal-notifier"  # 2.0.0 and 3.1.0 alike (measured 2026-10-08)
NOTIFIER_CANDIDATES = ("/opt/homebrew/bin/terminal-notifier", "/usr/local/bin/terminal-notifier")  # never PATH
NOTIFY_ALLOWED_FLAG = 0x2000000  # measured 2026-10-08, undocumented: set on every app here that shows notifications
TEST_NOTIFICATION_TEXT = "agent-relay test notification"
ALLOW_NOTIFIER = ("System Settings → Notifications → terminal-notifier → Allow Notifications, then "
                  "`native_collaboration_runtime.py doctor --test-notification` to see one")
NO_CHANNEL = ("Script Editor (used by osascript) cannot be allowed until it asks, and it never does from the bridge: "
              "install terminal-notifier (`brew install terminal-notifier`, your choice) to see banners, or rely on the "
              "waiting list (doctor codex-waiting, or ask any session what is waiting for Codex)")


def find_notifier(candidates: Iterable[str] = NOTIFIER_CANDIDATES) -> Path | None:
    """notify-channel D83, as the bridge does: a fixed path resolving to a regular executable owned by this user or
    root and not writable by group or others."""
    for candidate in candidates:
        try:
            real = Path(candidate).resolve(strict=True)
            info = real.stat()
        except (OSError, RuntimeError):
            continue
        if (stat.S_ISREG(info.st_mode) and info.st_mode & 0o111 and not info.st_mode & 0o022
                and info.st_uid in (0, os.getuid())):
            return real
    return None


def read_notification_prefs() -> bytes | None:
    """Notification Center's per-app settings, read only (`defaults export`, nothing written)."""
    try:
        return subprocess.run(["defaults", "export", "com.apple.ncprefs", "-"], check=True, capture_output=True,
                              timeout=10).stdout
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None


def _allowed(entry: dict[str, Any]) -> bool:
    return bool(entry.get("auth")) and bool(int(entry.get("flags") or 0) & NOTIFY_ALLOWED_FLAG)


def _notifications(mailbox: Path, prefs: Callable[[], bytes | None], platform: str,
                   candidates: Iterable[str] = NOTIFIER_CANDIDATES) -> dict[str, str]:
    """acceptance-030-gaps D78, notify-channel D87: can the channel the bridge would use show its notices? Best effort;
    the Notification Center plist is undocumented."""
    if (mailbox / "notify.off").exists() or os.environ.get("AGENT_RELAY_NOTIFY") == "off":
        return _check("notifications", "ok", "desktop notifications are off by choice (notify.off); "
                      "the waiting list (codex-waiting) still shows what waits for Codex")
    if platform != "darwin":
        return _check("notifications", "ok", "not macOS, no desktop notifications; use the waiting list")
    notifier = find_notifier(candidates)
    try:
        data = prefs()
        apps = plistlib.loads(data)["apps"] if data else None
        bundle = TERMINAL_NOTIFIER if notifier else SCRIPT_EDITOR
        entry = next((app for app in apps if app.get("bundle-id") == bundle), None) if apps is not None else None
    except (plistlib.InvalidFileException, ValueError, KeyError, TypeError, AttributeError):
        apps = None
    channel = f"terminal-notifier ({notifier})" if notifier else "Script Editor (osascript)"
    advice = ALLOW_NOTIFIER if notifier else NO_CHANNEL
    if apps is None:
        return _check("notifications", "warn", f"cannot read the notification settings, so whether {channel} shows "
                      "the bridge's notices is unknown", advice)
    if entry is None:
        return _check("notifications", "warn", f"{channel} has never registered for notifications on this Mac, so "
                      "the bridge's notices are not shown", advice)
    if not _allowed(entry):
        return _check("notifications", "warn", f"{channel} appears not allowed to notify, so the bridge's notices "
                      "are dropped silently", advice)
    return _check("notifications", "ok", f"{channel} appears allowed to notify (a Focus mode can still hide "
                  "banners; doctor cannot see Focus)")


def send_test_notification(run: Callable[..., Any] = subprocess.run,
                           candidates: Iterable[str] = NOTIFIER_CANDIDATES) -> dict[str, Any]:
    """Show one notification through the channel the bridge would use (only on explicit request)."""
    notifier = find_notifier(candidates)
    try:
        if notifier:
            run([str(notifier), "-title", "agent-relay", "-subtitle", "doctor --test-notification",
                 "-group", "agent-relay-test"], input=TEST_NOTIFICATION_TEXT, text=True, check=False,
                capture_output=True, timeout=10)
        else:
            run(["osascript", "-e", "on run argv", "-e",
                 'display notification (item 1 of argv) with title "agent-relay"', "-e", "end run",
                 TEST_NOTIFICATION_TEXT], check=False, capture_output=True, timeout=10)
        sent = True
    except (OSError, subprocess.TimeoutExpired):
        sent = False
    return {"sent": sent, "text": TEST_NOTIFICATION_TEXT,
            "channel": f"terminal-notifier {notifier}" if notifier else "osascript (Script Editor)",
            "ask": "Did a banner appear? If not, see the notifications check."}


CODEX_WAITING_WARN_SECONDS = 600  # the D67 busy threshold


def _codex_waiting(database: Path) -> dict[str, str]:
    """acceptance-030-gaps D77: messages waiting for a Codex host (count, senders, ids; never bodies)."""
    if not database.exists():
        return _check("codex-waiting", "ok", "no mailbox yet")
    try:
        with closing(open_mailbox_read_only(database)) as connection:
            agents = {row[1] for row in connection.execute("PRAGMA table_info(agents)")}
            messages = {row[1] for row in connection.execute("PRAGMA table_info(messages)")}
            if not {"host_app", "retired_at"} <= agents or not {"delivery_state", "from_agent", "created_at"} <= messages:
                return _check("codex-waiting", "ok", "no Codex host recorded in this mailbox schema")
            rows = connection.execute(
                """SELECT m.to_agent, m.from_agent, m.id, m.created_at FROM messages m
                   JOIN agents ag ON ag.name = m.to_agent
                   WHERE ag.host_app = 'codex' AND ag.retired_at IS NULL
                     AND COALESCE(m.delivery_state, 'queued') NOT IN ('failed', 'expired')
                     AND NOT EXISTS (SELECT 1 FROM acknowledgements a WHERE a.message_id = m.id AND a.agent = m.to_agent)
                   ORDER BY m.to_agent, m.id""").fetchall()
    except sqlite3.Error as error:
        return _check("codex-waiting", "fail", f"cannot read the mailbox: {error}", "run status, then check the file")
    if not rows:
        return _check("codex-waiting", "ok", "nothing is waiting for a Codex task")
    grouped: dict[str, list[tuple[str, int]]] = {}
    old = False
    now = datetime.now(timezone.utc)
    for agent, sender, message_id, created in rows:
        grouped.setdefault(agent, []).append((sender, message_id))
        try:
            when = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
            old = old or (now - when).total_seconds() > CODEX_WAITING_WARN_SECONDS
        except ValueError:
            old = True
    parts = []
    for agent, items in grouped.items():
        # Names are free text (notify-channel live check): one line, as the desktop notice shows them.
        senders = list(dict.fromkeys(" ".join(re.sub(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", " ", str(sender)).split())
                                     for sender, _ in items))
        ids = ", ".join(f"#{message_id}" for _, message_id in items[:20])
        parts.append(f"{agent}: {len(items)} waiting from {', '.join(senders)} ({ids})")
    detail = "; ".join(parts)
    if old:
        return _check("codex-waiting", "warn", detail + "; some have waited more than 10 minutes",
                      "open that Codex task (or start it) so it reads its inbox, or ask the sender")
    return _check("codex-waiting", "ok", detail)


def _old_bridges(processes: Iterable[str]) -> dict[str, str]:
    count = sum(1 for line in processes if OLD_BRIDGE in line)
    if count:
        return _check("old-bridges", "warn", f"{count} Spec Guard collaboration bridge process(es) still running",
                      "close the sessions that still use Spec Guard's built-in collaboration")
    return _check("old-bridges", "ok", "no Spec Guard collaboration bridge running")


# upgrade-codex-restart-check D196: the Codex desktop app's main executable, matched exactly (its helpers differ).
CHATGPT_APP = "/Applications/ChatGPT.app/Contents/MacOS/ChatGPT"
_PREVIOUS_STAMP = re.compile(r"runtime\.previous-(\d{8}T\d{6}Z)(?:-\d+)?")


def chatgpt_started() -> list[float] | None:
    """Start times (epoch seconds) of running ChatGPT app processes, or None when ps cannot be read.

    ps prints lstart in local time, while upgrade stamps are UTC, so ps runs with TZ=UTC and both are absolute.
    """
    try:
        lines = subprocess.run(["ps", "-axo", "lstart=,command="], check=True, capture_output=True, text=True,
                               timeout=30, env={**os.environ, "TZ": "UTC", "LC_ALL": "C"}).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    started = []
    for line in lines:
        if line[24:].strip() != CHATGPT_APP:
            continue
        try:
            started.append(datetime.strptime(line[:24], "%a %b %d %H:%M:%S %Y")
                           .replace(tzinfo=timezone.utc).timestamp())
        except ValueError:
            return None
    return started


def _codex_restart(root: Path, started: list[float] | None) -> dict[str, str]:
    previous = list(root.parent.glob("runtime.previous-*"))
    if not previous:
        return _check("codex-restart", "ok", "no runtime upgrade on record")
    stamps = [match.group(1) for match in (_PREVIOUS_STAMP.fullmatch(path.name) for path in previous) if match]
    if not stamps or started is None:
        return _check("codex-restart", "ok", "cannot tell whether the ChatGPT app was restarted after the last runtime "
                      "upgrade (" + ("its time is not readable" if not stamps else "the process list is not readable") + ")")
    upgraded = datetime.strptime(max(stamps), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    when = upgraded.strftime("%Y-%m-%d %H:%M:%S UTC")
    if not started:
        return _check("codex-restart", "ok", f"the ChatGPT app is not running (last runtime upgrade {when})")
    if min(started) < upgraded.timestamp():
        return _check("codex-restart", "warn", f"the ChatGPT app has run since before the runtime upgrade at {when}, "
                      "so its Codex tasks lost their mailbox connection", RESTART_NEXT)
    return _check("codex-restart", "ok", f"the ChatGPT app started after the runtime upgrade at {when}")


def _ps() -> list[str]:
    try:
        return subprocess.run(["ps", "-axo", "command"], check=True, capture_output=True, text=True,
                              timeout=30).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return []


def _probe_outside(root: Path, node: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="agent-relay-doctor-") as scratch:
        return probe_runtime(root, node=node, scratch=Path(scratch))


CLAUDE_PLUGIN_ID = "agent-relay@agent-relay-marketplace"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
# The round-2 coordinator observed (2026-10-10) a session resumed after quitting and reopening the app still loading
# the copy it first started with, so only a new session picks up an update.
RESTART = "open new Claude sessions (the desktop Code tab included; quitting and reopening the app or resuming an old " \
          "session keeps the copy that session started with)"


def _copy_version(root: Path) -> str | None:
    try:
        version = json.loads((Path(root) / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, TypeError, KeyError):
        return None
    return version if isinstance(version, str) and version else None


def _version_key(version: str | None) -> tuple[int, ...] | None:
    if version is None or not re.fullmatch(r"\d+(\.\d+)*", version):
        return None
    return tuple(int(part) for part in version.split("."))


def _claude_plugin_list() -> tuple[int, str] | None:
    binary = shutil.which("claude")
    if binary is None:
        return None
    try:
        completed = subprocess.run([binary, "plugin", "list", "--json"], capture_output=True, text=True, timeout=30,
                                   stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return (-1, "")
    return completed.returncode, completed.stdout


def _claude_plugin(listing: Callable[[], tuple[int, str] | None], expected: str | None) -> dict[str, str]:
    """install-truth D184: compare the copy Claude Code loads with this plugin, from its plugin.json, never the
    listing's own `version`. Measured 2026-10-10 (2.1.293 desktop, 2.1.295 CLI): a new session loads `readFromFolder`
    when the entry has one, else `installPath`; a session keeps the copy it started with until it is restarted.
    claude-plugin-label D246-D247: the listing's `version` is the label of the record's `installPath` copy (measured
    2026-10-20); a label that disagrees with the loaded copy misled sessions, so it warns and says how to clear it."""
    result = listing()
    if result is None:
        return _check("claude-plugin", "skip", "claude not found")
    returncode, stdout = result
    if returncode != 0:
        return _check("claude-plugin", "skip", f"claude plugin list --json: exit {returncode}")
    try:
        entries = json.loads(stdout)
    except ValueError:
        return _check("claude-plugin", "skip", "claude plugin list --json: not JSON")
    if not isinstance(entries, list):
        return _check("claude-plugin", "skip", "claude plugin list --json: not a list")
    loaded: dict[tuple[str, str], list[str]] = {}
    labelled: list[tuple[str, str | None, str, str]] = []
    has_user = False
    for entry in entries:
        if not (isinstance(entry, dict) and entry.get("id") == CLAUDE_PLUGIN_ID and entry.get("enabled") is True):
            continue
        scope = entry.get("scope") if isinstance(entry.get("scope"), str) else "unknown"
        project = entry.get("projectPath")
        user = scope + (":" + project if isinstance(project, str) and project else "")
        folder, install = entry.get("readFromFolder"), entry.get("installPath")
        folder = folder if isinstance(folder, str) and folder else None
        install = install if isinstance(install, str) and install else None
        if folder is None and install is None:
            continue
        key = ("folder", folder) if folder else ("install", install)
        if user not in loaded.setdefault(key, []):
            loaded[key].append(user)
        has_user = has_user or scope == "user"
        label = entry.get("version")
        if isinstance(label, str) and label:
            labelled.append((scope, project if isinstance(project, str) and project else None, label, key[1]))
    if not loaded:
        return _check("claude-plugin", "ok", "no enabled agent-relay plugin in Claude Code")
    stale, steps, notes = [], [], []
    for (kind, path), using in loaded.items():
        version = _copy_version(Path(path))
        if version is not None and version == expected:
            continue
        have, want = _version_key(version), _version_key(expected)
        if have is not None and want is not None and have > want:
            # Doctor itself runs from an older copy; telling the user to update the newer one would send them back.
            notes.append(f"{path} is {version}, newer than this plugin ({expected})")
            continue
        stale.append(("%s is %s" % (path, version) if version else path + " has no readable version")
                     + " (" + _plugin_users(using) + ")")
        if kind == "folder":
            steps.append(f"update {path} (git pull in that clone)")
        else:
            updates = []
            for scope in sorted({user.split(":", 1)[0] for user in using}):
                projects = [user.split(":", 1)[1] for user in using if user.startswith(scope + ":")]
                if projects and not any(Path(project).exists() for project in projects):
                    continue
                updates.append(f"`claude plugin update --scope {scope} agent-relay@agent-relay-marketplace`"
                               + (" inside each listed project that still exists" if projects else ""))
            if updates:
                steps += ["run `claude plugin marketplace update agent-relay-marketplace`"] + updates
            if any(":" in user and not Path(user.split(":", 1)[1]).exists() for user in using):
                steps.append("entries whose folder is gone can be ignored or removed by you")
    labels, cleanup, gone = _plugin_labels(labelled, has_user)
    if gone:
        # post-090-docs D257: say they may stay, and the removal measured on the 0.9.1 acceptance (local records).
        # D269: a project scope record outlives its folder too and is removed only with --scope project.
        count = sum(gone.values())
        many = count > 1
        commands = " or ".join(f"`claude plugin uninstall --scope {scope} agent-relay@agent-relay-marketplace`"
                               for scope in sorted(gone))
        if len(gone) > 1:
            commands += " (the one matching the record's scope)"
        notes.append(f"{count} record{'s' if many else ''} whose folder is gone carr{'y' if many else 'ies'} an old label; "
                     f"{'they' if many else 'it'} can stay, or you can remove {'them' if many else 'it'}: create the "
                     "folder again (run `git init` in it first if it sits inside another git repository), run "
                     f"{commands} in it, then delete the folder")
    restart = "a session started before an update keeps its copy, even when resumed; only new sessions load the update"
    if not stale:
        detail = f"every agent-relay copy Claude Code loads is {expected}; {restart}"
        if labels:
            return _check("claude-plugin", "warn", "; ".join([detail] + labels + notes), ", then ".join(cleanup))
        return _check("claude-plugin", "ok", detail + ("; " + "; ".join(notes) if notes else ""))
    ordered = list(dict.fromkeys(steps)) + [RESTART] + [step for step in cleanup if step not in steps]
    return _check("claude-plugin", "warn", f"this plugin is {expected}; " + "; ".join(stale + labels + notes),
                  ", then ".join(ordered))


def _plugin_labels(labelled: list[tuple[str, str | None, str, str]],
                   has_user: bool) -> tuple[list[str], list[str], dict[str, int]]:
    """claude-plugin-label D246-D247: one line per label that disagrees with the copy its record loads, the user's
    cleanup steps (doctor runs none of them), and how many such records belong to folders that are gone, per scope.
    post-090-docs D257: the user steps first, then one command per folder (quoted, sorted); a project scope record
    gets a note instead, since changing it rewrites that repository's committed .claude/settings.json."""
    found: dict[tuple[str, str, str], list[str]] = {}
    user_steps: list[str] = []
    folder_steps: list[tuple[str, str]] = []
    shared: list[str] = []
    gone: dict[str, int] = {}
    for scope, project, label, path in labelled:
        version = _copy_version(Path(path))
        if version is None or version == label:
            continue
        if project is not None and not Path(project).exists():
            gone[scope] = gone.get(scope, 0) + 1
            continue
        user = scope + (":" + project if project else "")
        if user not in found.setdefault((label, path, version), []):
            found[(label, path, version)].append(user)
        command = f"claude plugin %s --scope {scope} agent-relay@agent-relay-marketplace"
        if scope == "user":
            user_steps = ["run `claude plugin marketplace update agent-relay-marketplace`", "`" + command % "update" + "`"]
        elif scope == "project" and project is not None:
            shared.append(f"{project} is a project scope record kept in {project}/.claude/settings.json, which that "
                          "repository commits; changing it changes that repository, so doctor suggests no command "
                          "and leaves it to you")
        elif project is not None:
            folder_steps.append((project, "`cd %s && %s`" % (shlex.quote(project),
                                                            command % ("uninstall" if has_user else "update"))))
    lines = ["label %s shown by `claude plugin list` for %s, but new sessions load %s (%s)" % (
        label, _plugin_users(using), path, version) for (label, path, version), using in found.items()]
    steps = user_steps + [step for _, step in sorted(folder_steps)]
    return lines + list(dict.fromkeys(shared)), list(dict.fromkeys(steps)), gone


def _plugin_users(using: list[str]) -> str:
    scopes = sorted({user.split(":", 1)[0] for user in using if ":" not in user})
    projects = [user.split(":", 1)[1] for user in using if ":" in user]
    parts = [scope + " scope" for scope in scopes]
    if projects:
        named = [project + ("" if Path(project).exists() else " (folder gone)") for project in sorted(projects)]
        scope = sorted({user.split(":", 1)[0] for user in using if ":" in user})
        parts.append("%s scope in %d project%s: %s" % ("/".join(scope), len(projects),
                                                       "" if len(projects) == 1 else "s", ", ".join(named)))
    return "; ".join(parts)


def _overall(checks: Iterable[dict[str, str]]) -> str:
    states = {check["state"] for check in checks}
    return "fail" if "fail" in states else "warn" if "warn" in states else "ok"


def _script_launcher(root: Path) -> dict[str, str]:
    """script-access D240: the launcher scripts and launchd run exists, is private, and points at this runtime."""
    import shlex

    path = launcher_path(root)
    again = "run native_collaboration_runtime.py upgrade --confirm (or install) to write it again"
    if not path.is_file():
        return _check("script-launcher", "warn", f"no script launcher at {path}", again)
    if stat.S_IMODE(path.stat().st_mode) != 0o700 or path.stat().st_uid != os.getuid():
        return _check("script-launcher", "warn", f"{path} is not owner-only (0700)", again)
    values: dict[str, str] = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            for key in ("RUNTIME", "NODE"):
                if line.startswith(key + "="):
                    values[key] = shlex.split(line[len(key) + 1:])[0]
    except (OSError, ValueError, IndexError) as error:
        return _check("script-launcher", "warn", f"cannot read {path}: {error}", again)
    if values.get("RUNTIME") != str(root):
        return _check("script-launcher", "warn", f"{path} points at {values.get('RUNTIME')}, not {root}", again)
    node = values.get("NODE", "")
    if not node or not os.access(node, os.X_OK):
        return _check("script-launcher", "warn", f"{path} names node {node or '(none)'}, which is gone", again)
    return _check("script-launcher", "ok", f"{path} runs this runtime with {node}")


def doctor(root: Path, *, home: Path | None = None, node: str | None = None, codex_config: Path | None = None,
           claude_json: Path | None = None, claude_sessions: Path | None = None,
           probe: Callable[[Path], dict[str, Any]] | None = None,
           processes: Callable[[], Iterable[str]] = _ps, alive: Callable[[int], bool] = pid_alive,
           notification_prefs: Callable[[], bytes | None] = read_notification_prefs,
           platform: str = sys.platform, node_selector: Callable[..., Any] = select_node,
           notifier_candidates: Iterable[str] = NOTIFIER_CANDIDATES,
           claude_plugins: Callable[[], tuple[int, str] | None] = _claude_plugin_list,
           chatgpt_started: Callable[[], list[float] | None] = chatgpt_started) -> dict[str, Any]:
    home = Path(home) if home else Path.home()
    codex_home = os.environ.get("CODEX_HOME", "").strip()
    codex_config = Path(codex_config) if codex_config else (Path(codex_home) if codex_home else home / ".codex") / "config.toml"
    claude_json = Path(claude_json) if claude_json else home / ".claude.json"
    claude_sessions = Path(claude_sessions) if claude_sessions else home / ".claude" / "sessions"
    root = Path(root)
    database = root / "mailbox" / "bridge.sqlite"
    runtime, ready = _runtime(root)
    checks = [runtime, _toolchain(node, claude_json, codex_config, node_selector)]
    # Opening a WAL mailbox, even read-only, touches its -shm next to it, so every read goes through a private copy
    # made by plain file reads (as state-migration does); the live mailbox and its -wal/-shm stay untouched.
    with tempfile.TemporaryDirectory(prefix="agent-relay-doctor-mailbox-") as scratch:
        copy = _snapshot(database, Path(scratch)) if database.exists() else database
        if ready:
            probed = (_probe(root, probe) if probe else
                      _probe_with_selected_node(root, node, claude_json, codex_config, node_selector))
            checks += [probed, _mailbox(copy, database)]
        checks += [_hosts(root, codex_config, claude_json), _codex_approval(codex_config, root / "mailbox")]
        if ready:
            checks.append(_wake_bindings(copy, claude_sessions, alive))
            checks.append(_codex_waiting(copy))
    checks.append(_notifications(root / "mailbox", notification_prefs, platform, notifier_candidates))
    checks.append(_old_bridges(processes()))
    checks.append(_codex_restart(root, chatgpt_started()))
    if ready:
        checks.append(_script_launcher(root))
    checks.append(_claude_plugin(claude_plugins, _copy_version(PLUGIN_ROOT)))
    return {"state": _overall(checks), "root": str(root), "checks": checks}
