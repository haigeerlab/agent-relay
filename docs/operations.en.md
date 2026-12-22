# agent-relay Operations, Tools, and Advanced Reference

English | [简体中文](operations.md)

This reference holds the full mailbox tool table, everyday edge cases, authorization and notice details, script/launchd CLI usage, plugin/runtime upgrade, rollback, recovery, full 6-step uninstall, environment variables, and glossary moved out of [README.en.md](../README.en.md).

## The ten mailbox tools

You do not call them directly; the agent selects them from natural language (in Claude Code the full name is `mcp__agent-relay__<tool>`). Full schemas and return fields are in the [interface document](collaboration-interface.md), §2.1.

| Tool | What it does |
|---|---|
| `bridge_register` | Register this session's name, optionally binding wake (`wake`); `takeover` to take over another session's name, `reactivate` to reuse a retired one |
| `bridge_send` | Send: `replyTo` answers a message, `expectsReply` marks a request, `idempotencyKey` prevents duplicates, `bodyFile` reads the body from a file |
| `bridge_inbox` | Read the inbox (oldest first, long messages in pages); only the identity itself records a read |
| `bridge_ack` | Mark handled; history kept |
| `bridge_outbox` | How far your sent messages got; with `awaitingReply`, only requests still waiting for an answer |
| `bridge_agents` | Directory: each session's state, unhandled messages and owed replies |
| `bridge_sessions` | Live Claude sessions on this Mac, and "who am I" (`whoami`) |
| `bridge_wake_status` | Wake records; with `messageId`, one message's progress |
| `bridge_thread` | A whole conversation by thread |
| `bridge_wait` | Wait in the current turn for a new message, or for one message's outcome |

## Everyday advanced details

- **Long messages (`long-messages`)**: `bridge_send` returns only id and length; when the recipient cannot read it in one page (~12k tokens, safe for both Chinese and English host limits), `continue` gives the next `bridge_inbox` arguments (`messageId`, `bodyOffset`), no Bash needed.
- **Long bodies or special characters (`$`, backticks, quotes)**: write to a file first and pass `bodyFile` (absolute path, regular file you own, `<= 256 KiB`, UTF-8) for byte-exact delivery.
- **"Who am I in the mailbox"**: checks this session's identity, host, session title, and project via `bridge_sessions` (`whoami`).
- **Takeover and disabling wake**:
  - When a stopped session holds a name, ask "which sessions are there" to confirm `stopped`, then say "take over this name" and consent explicitly (`takeover: true`); a still-running Claude holder is refused (`holder-still-running`).
  - To stop wake: say "turn off wake"; the session re-registers with `wake: null`, cancels pending pings, and keeps the identity and messages.
- **Antigravity (AGY) live listening parameters**: AGY `bridge_register` always uses `wake: null` (do not pass `wake: "auto"`, `host`, or `desktop`); saying "turn on live listening" / "listen for 2 hours" / "resume listening" / "stop listening" runs the read-only watcher `<plugin dir>/hooks/agy_inbox_watch.py` in the background (30 min default, up to 2 hours, override default with `AGENT_RELAY_AGY_WATCH_TIMEOUT`). Uses 0 tokens while idle, wakes on incoming mail, resumes only after all messages are handled and acked (pausing when approval is needed), and stops cleanly on timeout; choose **Always Allow** once to approve just that script (see [Host differences](host-differences.md) `H28`, in Chinese).
- **Retiring an identity ("Retire identity X")**: once you approve, the agent runs:
  `python3 -B <plugin dir>/hooks/native_collaboration_retire.py --name <name> --confirm-retire` (`--note <text>` optional).
  Refused if unacknowledged messages remain (expired direct messages do not count, **broadcasts never expire** and must all be acked; sessions cannot retire identities or ack on another session's behalf). When refused: (1) handle & ack in the original session, (2) take over with `takeover: true` in a new session, read & ack, then retire, or (3) wait for direct messages to expire (24h default). Script identities read via `~/.agent-relay/bin/agent-relay inbox <name>` and ack via `ack <name> --ids …`.
- **Reusing a retired name**: refused by default; with consent, re-register with `reactivate: true` or pick a new name.
- **Self-test & version**:
  - `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py doctor` (read-only health check, exit code 1 on fail);
  - `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py probe` (disposable runtime health check without touching real mailbox);
  - `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py status` (read-only runtime readiness);
  - `~/.agent-relay/bin/agent-relay --version`.

## Authorization, permissions & notice details

- **A woken session runs under its own permissions (`wake-any-mode`)**: the bridge never lowers, alters, or approves permissions on a session's behalf. With Codex "approve for me" or Claude auto mode, that session's automatic reviewer/classifier governs woken turns. Codex App's per-prompt approval selector applies only to turns you start manually, not to `config.toml`.
- **Same-host vs cross-host channels**: Claude ↔ Claude and Codex ↔ Codex default to native host messaging (no mailbox id) unless you explicitly need message ids, `expectsReply`, or the host lacks a native channel.
- **Trust & optional allow rules**:
  - Claude Code's initial project trust dialog preselects `"No, exit"`; select `"Yes"` explicitly.
  - For an existing Codex install, run `python3 -B <plugin dir>/hooks/native_collaboration_adapters.py install-codex --approve-mailbox-tools` to add the 10 approval tables (`[mcp_servers.agent_relay.tools.<tool>]`; prints only the tables added).
  - Run `python3 -B <plugin dir>/hooks/native_collaboration_adapters.py claude-allow-rules` to print 10 exact allow rules you can manually add to `~/.claude/settings.json` or project-level `.claude/settings.json` (`mcp__agent-relay__bridge_*`). agent-relay **never** edits permission files automatically.
- **Notices, previews, and waiting list**:
  - Shows at most one macOS notice when Claude awaits approval, Codex cannot receive, or a stopped Claude session blocks delivery.
  - Undelivered Codex notices show a **single-line preview of at most 60 characters** (visible on lock/shared screens). Create `notify-preview.off` inside `~/.agent-relay/runtime/mailbox/` to show ids only, or `notify.off` to disable notices. See [Notices and delivery details](notifications.en.md).
  - Always inspectable without notices: ask any session "which messages are waiting for Codex" or read `codex-waiting` in `doctor`.
- **No "exactly once" promise**: direct messages track `queued`, `sending`, `accepted`, `failed`, `unknown`, `expired` (24h default TTL). Per-recipient cap, `idempotencyKey`, and reply rules live in [Notices and delivery details](notifications.en.md#delivery) and the [interface document](collaboration-interface.md), §6.

## Scripts and launchd

Scripts and launchd jobs (`PATH` `/usr/bin:/bin`, without access to user document folders) interact through `~/.agent-relay/bin/agent-relay` (generated by `install`/`upgrade` with hardcoded absolute `node` and runtime paths). `agents`, `outbox <name>`, and `sessions` are read-only; `send`, `inbox`, and `ack` require a confirmed script identity (`send` reads `--body-file` or stdin; `inbox` marks reads):

```bash
~/.agent-relay/bin/agent-relay register-script-identity my-patrol --confirm
printf 'patrol: #12 is still unhandled' | ~/.agent-relay/bin/agent-relay send --from my-patrol --to some-agent
~/.agent-relay/bin/agent-relay inbox my-patrol
~/.agent-relay/bin/agent-relay ack my-patrol --ids 12,15
~/.agent-relay/bin/agent-relay memo from-msg 12  # Deprecated (compat only); record local follow-up memos in ~/.agent-memos/<project>.md
```

Script identities are never woken (messages stay `queued` until `inbox` runs). Scripts may send `--expects-reply` and answer via `send --reply-to <id>`. Full exit codes and limits live in the [interface document](collaboration-interface.md), §2.4.

## Updating plugins and upgrading the runtime

### Updating the plugin

Claude Code locks plugin code and tool schemas at session start; **open a new session** after updating or new parameters will fail with `expected boolean`. In Codex, **quit ChatGPT completely with ⌘Q and reopen it**.

- **Installed from a local clone**: run `git -C <clone> pull --ff-only` and open a new session; refresh the stale user-scope version label via `claude plugin marketplace update agent-relay-marketplace` and `claude plugin update --scope user agent-relay@agent-relay-marketplace`. For Codex, re-run `codex plugin add agent-relay@agent-relay-marketplace`.
- **Installed from GitHub**: run `claude plugin marketplace update agent-relay-marketplace` then `claude plugin update --scope user agent-relay@agent-relay-marketplace` (omitting `--scope` only updates the current directory's project entry), then open a new session.
- **Antigravity (AGY)**: re-run `agy plugin install <local-clone>/plugins/agent-relay` and reopen the session (symlinked installs take effect on new sessions directly); disable any duplicate legacy `relay` MCP if previously migrated from `migrated-settings`.
- **How `doctor` handles install records**: `doctor` verifies the active `plugin.json` copy. Stale version labels trigger warnings with manual cleanup commands (`claude plugin uninstall --scope local`); records whose folder is gone are not warned about or listed (counted only); a project scope record gets a note, not a command, so committed `.claude/settings.json` files stay untouched.

### Upgrading, rolling back, and recovering the runtime

**Update the plugin on all hosts first, then upgrade the runtime** (newer bridges upgrade the mailbox to schema 10; older plugin hooks cannot read newer schemas).

1. **Stop running bridges**: close all Claude Code sessions and ⌘Q quit ChatGPT (or run `pkill -TERM -f "[a]gent-relay/runtime/dist/server.js"`, then ⌘Q restart ChatGPT later), and verify `pgrep -fl "agent-relay/runtime/dist/server.js"` outputs nothing.
2. **Run upgrade**: when `status` reports `bridge.current: false`, run:
   ```bash
   python3 -B <plugin dir>/hooks/native_collaboration_runtime.py upgrade --confirm
   ```
   Backs up the mailbox to `~/.agent-relay/backups/<time>/`, builds alongside, swaps `mailbox/` and `data/`, and keeps `runtime.previous-<time>`. Reopen sessions, re-register original names, and run `doctor` (`codex-restart` verifies ChatGPT restarted; restart terminal `codex` sessions manually).
3. **Rollback**: close all sessions and run `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py rollback --confirm` (keeps current copy as `runtime.rolled-back-<time>`). Note older plugins also need rollback or backup restore because schema 10 is forward-only for older hooks.
4. **Interrupted swap recovery**: if power loss/kill leaves `~/.agent-relay/runtime-swap.json` (`status` = `interrupted`, `doctor` fails), close all sessions and run `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py recover --confirm` to revert cleanly to the pre-swap runtime (`.runtime-*-failed-<time>` kept for inspection). Clean up leftover `runtime.previous-*`, `runtime.rolled-back-*`, and `.runtime-*-failed-*` folders manually once verified.

## Uninstalling (6 steps)

Message history is preserved by default; see also [collaboration-guide.md](../plugins/agent-relay/references/collaboration-guide.md):

1. Close every session using the mailbox (**every** Claude Code session for step 3).
2. Run `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py doctor` to see attached hosts.
3. Detach host configs **from a terminal** (pre-write backups go to `~/.agent-relay/backups/<UTC time>/host-config/`, mode `0700`/`0600`; delete them once done if they contain credentials):
   - `python3 -B <plugin dir>/hooks/native_collaboration_adapters.py uninstall-codex --confirm-uninstall`
   - `python3 -B <plugin dir>/hooks/native_collaboration_adapters.py uninstall-claude --confirm-uninstall` (if any Claude session is still open, legacy 0.4.0 deny rules are kept and a copy-paste terminal command is printed).
4. Remove the runtime: `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py uninstall --confirm` (`mailbox/` and `data/` remain).
5. Uninstall the plugin: `claude plugin uninstall agent-relay@agent-relay-marketplace`, `codex plugin remove agent-relay@agent-relay-marketplace`, `agy plugin uninstall agent-relay`.
6. Run `doctor` once more to confirm detached hosts and uninstalled runtime. Delete `~/.agent-relay/` (and any leftover `codex-gate.off`) manually if history is no longer needed.

## Advanced environment variables

- **`BRIDGE_IDLE_HOLD_MS`**: since interface 2.14, no-reply notifications to idle Claude sessions can be batched until activity or near expiry; sets the idle threshold in milliseconds (default 60 minutes; `0` disables).
- **`AGENT_RELAY_HOME`**: relocates `~/.agent-relay/` (must be an **absolute path**). Because attaching hosts writes the resolved path into host configs, re-install the runtime and re-attach hosts after changing this variable.

## Glossary

| Term | Meaning |
|---|---|
| Host | The application running a session: Claude Code (CLI or desktop app), Codex (ChatGPT app or CLI), or Antigravity (AGY) |
| Mailbox | Private local SQLite mailbox storing all agent-relay messages under `~/.agent-relay/runtime/mailbox/` |
| Bridge | The `agent-relay` MCP server in each session providing the 10 `bridge_*` tools for delivery and wake |
| Runtime | Built bridge program and mailbox under `~/.agent-relay/runtime/`; managed by `install`/`upgrade` |
| Identity | Session-registered name in the mailbox; owned by that session and retirable when finished |
| Wake binding | Binding an identity to the current session (`wake`) so incoming mail wakes it; off by default |
| Script identity | Terminal-registered identity for scripts/launchd using CLI send/inbox/ack; never woken |
| Delivery state | Direct-message state: `queued`, `sending`, `accepted`, `failed`, `unknown`, `expired` |
| `held` | Claude Code holding incoming pings (e.g. startup or Bypass permissions) |
| `expectsReply` | Marks a message as requiring a `replyTo` response (ack alone does not close it) |
| `not-loaded` | ChatGPT app has not opened that Codex task since restarting |
