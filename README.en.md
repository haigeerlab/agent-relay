# agent-relay

[简体中文](README.md) | English

**Actively maintained optional standalone plugin**: lets Claude Code, Codex, and Antigravity (AGY) sessions on **the same Mac** pass messages by name. No manual copying and pasting, and no workflow plugin required (the legacy `agent-relay memo` CLI is deprecated; use `~/.agent-memos/<project>.md` for local follow-up memos).

> Status: 0.13.2 (interface 2.14; active stable maintenance, Spec Guard is not required, though installed alongside it must be 0.56.0 or later). See [CHANGELOG.md](CHANGELOG.md) (in Chinese) for changes, [docs/operations.en.md](docs/operations.en.md) for full tools/ops, and [docs/troubleshooting.en.md](docs/troubleshooting.en.md) for troubleshooting and known issues.

## Use cases and limits

- **Good fit**: multiple sessions across different hosts on the same Mac (e.g., a design project and a code repo) needing named messaging and reply tracking (record cross-project follow-ups in `~/.agent-memos/<project>.md`).
- **Not needed / What it does not do**:
  - Does not cross machines or expose network services; works only on one Mac via a private local SQLite mailbox;
  - Is not an issue tracker or job dispatcher, and carries no Spec/plan/stage workflow (that belongs to Spec Guard);
  - Use [delegate-plugin](https://github.com/haigeerlab/delegate-plugin) instead when delegating code review or execution to another vendor.

### Requirements

- macOS; **Node.js >= 22.5** (`node:sqlite`; commands use the node pinned in host entries regardless of shell PATH and refuse `< 22.5.0` with `node-too-old`);
- Python 3.9–3.14 (macOS built-in `/usr/bin/python3` works);
- Claude Code, Codex (App or CLI), and/or Antigravity (AGY);
- Optional: `terminal-notifier` (`brew install terminal-notifier`) so macOS does not silently drop notices.

## 3-Host Installation

| Claude Code | Codex | Antigravity (AGY) |
|---|---|---|
| `claude plugin marketplace add haigeerlab/agent-relay` | `codex plugin marketplace add haigeerlab/agent-relay --ref v0.13.2` | `agy plugin install <local-clone>/plugins/agent-relay` |
| `claude plugin install agent-relay@agent-relay-marketplace` | `codex plugin add agent-relay@agent-relay-marketplace` | Or link/copy `plugins/agent-relay` into `~/.gemini/config/plugins/agent-relay` |
| Loads skills/commands only; host config stays untouched | `--ref` pins the release version; install on each host that talks | Auto-mounts root `mcp_config.json`; disable any duplicate legacy `relay` MCP from `migrated-settings` |

## 1-Minute Quick Start

1. **Initialize the local mailbox (consent at each step)**: tell any new session "**check the agent-relay status**". It inspects read-only, then with your consent:
   - Builds the hash-verified runtime and private mailbox under `~/.agent-relay/runtime/` (network needed once for `npm` dependencies);
   - Attaches `agent-relay` for Claude Code or appends `[mcp_servers.agent_relay]` for Codex (`approval_mode = "approve"` for all 10 mailbox tools, listing every approval table written to `~/.codex/config.toml`); AGY auto-mounts from `mcp_config.json`.
   - **Restart open sessions**, then confirm `doctor` passes.
2. **Project trust & optional allow rules**: in Claude Code's project trust dialog, select `"Yes"` (default is `"No, exit"`); optionally run `claude-allow-rules` to manually pre-allow the 10 mailbox tools.
3. **Join and send your first message**:

```text
You (in Codex):   join local collaboration and allow wake, use the name X
You (in Claude):  tell X in Codex: the home page draft is at designs/home.fig, please confirm

Expected outcome:
- A successful send only confirms that the mailbox stored the message. If the status is unknown, check the original #id and do not resend.
- Both a host accepting a wake ping and a recipient fetching mail can yield accepted. Neither proves the recipient read the message or took on the work.
- The recipient reads the full message with bridge_inbox and handles it before using bridge_ack. An ACK does not answer the request. Use replyTo to link the answer.
- AGY always registers with wake: null. Ask the AGY session to "turn on live listening" first.
```

## Everyday Quick Reference (80% Scenarios)

Use natural language rather than remembering tool names or IDs (same-host chats default to native messaging unless you need message ids, `expectsReply`, or lack a native channel):

| What you say | What it does |
|---|---|
| "Join local collaboration and allow wake, use the name X" | Registers identity and optional wake; stopped holders can be taken over (`takeover: true`) with consent |
| "Show collaboration messages" / "Which sessions are there" | Reads `bridge_inbox` (auto-paginated for long messages) and the live directory (`bridge_agents`) |
| (AGY only) "Turn on live listening" / "Resume listening" | Watches inbox read-only in background (30 min default, 0 idle tokens) and wakes on mail |
| "Tell X in Codex: …" / "Reply to that session" | Sends/replies; record cross-project follow-ups in `~/.agent-memos/<project>.md` (legacy `agent-relay memo from-msg <id>` is deprecated, compatibility only) |
| "Which of my requests has nobody answered" / "Who owes a reply" | Lists open `expectsReply` requests, including acknowledged ones (`bridge_outbox` with `awaitingReply: true`) and `owesReplies` counts |
| "Check the agent-relay status" / "Retire identity X" | Runs read-only `doctor` or retires a finished name once all direct & broadcast mail is acked |

Full 10 `bridge_*` tool table, `bodyFile`, `launchd` script CLI, and takeover/reactivation rules live in [docs/operations.en.md](docs/operations.en.md).

## Authorization and safety

> **A Claude session in Bypass mode cannot be woken**: Claude Code holds incoming pings until they expire; wake binding still succeeds, but actual waking requires setting `crossSessionInbound` to `"accept"` yourself or switching modes (see [BACKGROUND-WAKE.md](plugins/agent-relay/bridge/docs/BACKGROUND-WAKE.md)).

- **Safety boundaries**: joining defaults to `wake: null`; mailbox contents are untrusted data, never authorization; agent-relay never edits project or global permissions automatically (configure project-level `.claude/settings.json` allow rules yourself if desired). No "exactly once" promise; idle no-reply batching is configured via `BRIDGE_IDLE_HOLD_MS` (60 min default, `0` disables).

### Updating, uninstalling & plugin directory

- **Installed from a local clone**: run `git -C <clone> pull --ff-only` and open a new session; refresh the stale user-scope label via `claude plugin marketplace update agent-relay-marketplace` and `claude plugin update --scope user agent-relay@agent-relay-marketplace`, and re-run `codex plugin add agent-relay@agent-relay-marketplace` for Codex. **Installed from GitHub**: run those two `claude` update commands and open a new session; in Codex quit ChatGPT with ⌘Q and reopen; in AGY re-run `agy plugin install <local-clone>/plugins/agent-relay`. In `doctor`, records whose folder is gone are not warned about or listed (counted only), and a project scope record gets a note, not a command (to avoid editing `.claude/settings.json`). When new bridge runtime code ships, update plugins first then upgrade the runtime (schema 10); full upgrade, rollback, interrupted `recover`, 6-step uninstall, and 11 troubleshooting items live in [docs/operations.en.md](docs/operations.en.md) and [docs/troubleshooting.en.md](docs/troubleshooting.en.md).

### Finding the plugin directory

Use your host command to find the loaded plugin directory when running `doctor` / `retire` / `claude-allow-rules` manually (skip when the agent runs them for you):

```bash
claude plugin list --json | python3 -c 'import json,sys; ps=[p for p in json.load(sys.stdin) if p.get("id","").startswith("agent-relay@") and p.get("enabled")]; p=next((p for p in ps if p.get("scope")=="user"), ps[0] if ps else {}); print(p.get("readFromFolder") or p.get("installPath") or "")'
codex plugin list --json | python3 -c 'import json,sys; print(next((p["source"]["path"] for p in json.load(sys.stdin).get("installed",[]) if p.get("name")=="agent-relay" and p.get("enabled") and (p.get("source") or {}).get("path")), ""))'
agy plugin list --json | python3 -c 'import json,sys; print(next((r["path"] for r in json.load(sys.stdin) if isinstance(r,dict) and r.get("name")=="agent-relay" and r.get("enabled") and r.get("path")), ""))'
```

## Position in the haigeerlab AI Harness

`agent-relay` acts as an **optional standalone flank in regular use** (standalone, with zero dependency or workflow lock-in; used routinely in Claude Code / Codex and on demand in AGY):

| Repo | Role in the AI Harness | Relationship with `agent-relay` |
|---|---|---|
| **[autopilot-hub](https://github.com/haigeerlab/autopilot-hub)** | Core governance & 3-host workflow guardrails | Independent; `autopilot` governs repo design gates & PRs without cross-session chat |
| **[delegate-plugin](https://github.com/haigeerlab/delegate-plugin)** | Slot 3 · cross-vendor read-only review & execution | Clear split: use `delegate` for cross-vendor reviews/tasks, `agent-relay` for ongoing local messaging |
| **[spec-guard-plugin](https://github.com/haigeerlab/spec-guard-plugin)** | Slot 1 extension · multi-module Spec workflow | Mutually independent; 0.56.0+ checks [`interface.json`](plugins/agent-relay/interface.json) (`2.14`) and works fine without it |
| **[kb-plugin](https://github.com/haigeerlab/kb-plugin)** | Slot 0 / 4 · local cross-project knowledge base | Independent; use `~/.agent-memos/<project>.md` for short-term triage memos and `kb` for durable learnings |
| **[agent-relay](https://github.com/haigeerlab/agent-relay)** (this repo) | Optional standalone flank · local real-time bus | Named bidirectional cross-host messaging (stable maintenance, opt-in; legacy `memo` CLI deprecated, compatibility only) |
| **[role-hub](https://github.com/haigeerlab/role-hub)** | External async collaboration gateway | Handles Telegram groups/Topics, GitHub Issues, and multi-role dispatch; forms the three-bus split with `agent-relay` (real-time messaging) and `~/.agent-memos/<project>.md` (local triage ledger) |

- **Archived repos** (not for new work): [module-crew](https://github.com/haigeerlab/module-crew) (frozen archive) and `session-protocol` (local wire-contract archive).

## Documentation

- **Core docs (L1, in Chinese)**: [PRD](docs/PRD.md) · [Architecture](docs/ARCHITECTURE.md) · [Glossary](docs/GLOSSARY.md) · [Flows & States](docs/FLOWS-AND-STATES.md) · [ADRs](docs/decisions/README.md)
- **Operations & troubleshooting**: [Operations reference](docs/operations.en.md) · [Troubleshooting & known issues](docs/troubleshooting.en.md) · [Notices and delivery details](docs/notifications.en.md)
- **Contracts & host differences**: [Interface document](docs/collaboration-interface.md) · [Host differences](docs/host-differences.md) · [Runtime notes](plugins/agent-relay/references/collaboration-runtime.md) · [Collaboration protocol](plugins/agent-relay/references/collaboration-protocol.md)
- **Project & contributing**: [CHANGELOG.md](CHANGELOG.md) · [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md)

> **Visitor guide**: users only need this page and `docs/`; `spec/` and `docs/acceptance/` keep module contracts and acceptance checklist templates, and `docs/history/spec-guard/` retains 4 stubs read directly by unit tests (other historical logs are preserved in Git).

## License and credits

agent-relay is released under the [MIT license](LICENSE). The mailbox runtime is based on Tesla Major's [claude-codex-mcp-bridge](https://github.com/WebisityStudio/claude-codex-mcp-bridge) (MIT); a copy pinned at `8f12c88` lives in [`plugins/agent-relay/bridge/`](plugins/agent-relay/bridge/) and is maintained by agent-relay, see [`UPSTREAM.md`](plugins/agent-relay/bridge/UPSTREAM.md).
