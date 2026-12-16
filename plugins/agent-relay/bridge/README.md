<p align="center">
  <a href="https://www.webisitystudio.co.uk/">
    <img src="assets/webisity-studio-logo.svg" width="180" alt="WebiSity Studio logo">
  </a>
</p>

<h1 align="center">Claude Codex MCP Bridge</h1>

<p align="center">Built by <a href="https://www.webisitystudio.co.uk/">WebiSity Studio</a></p>

[![CI](https://github.com/WebisityStudio/claude-codex-mcp-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/WebisityStudio/claude-codex-mcp-bridge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

<p align="center">
  <img src="assets/bridge-demo.gif" alt="Claude Codex MCP Bridge send, wait, wake and acknowledge demo" width="900">
</p>

A local MCP bridge for Claude Code, OpenAI Codex, and Antigravity (AGY). It gives a team of Claude, Codex, and AGY conversations a durable SQLite mailbox, background pings for Claude/Codex (plus opt-in read-only inbox watching for AGY), and local per-project memos via the `agent-relay memo` CLI.

> **agent-relay copy.** agent-relay 0.5.0 removed the upstream Codex workers (`ask_codex`, `review_with_codex`,
> `bridge_orchestrate_codex`, `bridge_continue_codex`, `bridge_orchestration_wait`, `bridge_orchestration_status`) and the
> `bridge_retire` tool; the server offers only the ten mailbox tools below. Retire agents with the CLI `retire`. Tag
> `v0.4.0` of agent-relay has the last copy of the removed code (module `orchestrator-removal`, see `UPSTREAM.md`).

```text
Claude Code ──stdio MCP──┐
Codex       ──stdio MCP──┼── local SQLite WAL store (private to your user)
Antigravity ──stdio MCP──┘
```

The default mode has no account, cloud relay, HTTP server or listening network port.

## Why

Plain MCP tools are request-response. Writing a message to a mailbox does not automatically start a new model turn in another chat. The bridge supports two patterns:

1. **Background pings (experimental, macOS):** bind each conversation once with `wake: "auto"`; a durable message pings an idle recipient through its app's local interface. If a ping cannot be delivered, the sender is told automatically. See [background setup and limits](docs/BACKGROUND-WAKE.md).
2. **Active waits:** agents without pings use `bridge_wait` before going idle. The pending call returns when a matching message arrives.

See [INSTRUCTIONS.md](INSTRUCTIONS.md) for copy-paste prompts.

## Features

- Local SQLite WAL mailbox and per-project `memos` table (schema 10) with versioned, backed-up migrations and daily backups
- Direct messages, broadcasts, stable thread IDs and idempotency keys
- Recipient-scoped acknowledgements, an outbox of what others have not handled, and agent retirement that closes finished work with a recorded reason
- Recipient checks: unknown names are rejected with "did you mean" suggestions, and senders get warnings when a message is unlikely to be picked up
- Output paging so large inboxes and threads never overflow an MCP result
- Optional background pings with delivery receipts, a 24-hour window for busy recipients and automatic notices to the sender when a ping fails
- Installed, upgraded, checked and uninstalled by agent-relay's Python runtime

## Tools

| Tool | Purpose |
|---|---|
| `bridge_register` | Register an agent; `wake: "auto"` binds this conversation for background pings |
| `bridge_send` | Save a message, ping a bound recipient, and warn about delivery risks |
| `bridge_inbox` | Read unread messages in pages that fit the host's output limit; only the identity's own read counts as read (`readRecorded`) |
| `bridge_ack` | Acknowledge handled messages without deleting history |
| `bridge_wait` | Keep the current turn open until a matching message arrives |
| `bridge_thread` | Read a thread, newest page first, with cursors both ways |
| `bridge_outbox` | See which of your messages recipients have not handled, and why |
| `bridge_agents` | List agents with unread counts, last activity and ping health |
| `bridge_sessions` | Discover live Claude sessions and this conversation's own session |
| `bridge_wake_status` | Inspect ping outcomes separately from acknowledgements |
## Requirements

- Node.js 22.5 or newer
- Claude Code, OpenAI Codex, and/or Antigravity (AGY)

The mailbox works anywhere Node and the MCP clients run.

Core tests run on macOS, Linux and Windows in GitHub Actions. Background pings and the live Claude Desktop plus Codex Desktop workflow were developed and verified on macOS.

## Install

agent-relay installs this copy; the upstream `setup` command was removed (module `legacy-cli-cleanup`). From the
agent-relay plugin root, after the user agrees:

```bash
python3 hooks/native_collaboration_runtime.py install          # build and probe the runtime under ~/.agent-relay/runtime
python3 hooks/native_collaboration_adapters.py install-claude  # add the Claude MCP entry
python3 hooks/native_collaboration_adapters.py install-codex   # add the Codex entry (300-second tool timeout)
python3 hooks/native_collaboration_runtime.py doctor
```

Antigravity (AGY) automatically mounts `agent-relay` from the plugin root `mcp_config.json` (which launches `${PLUGIN_ROOT}/hooks/agy_mcp_server.py` against the same `BRIDGE_DB_PATH`) once the runtime is installed.

See agent-relay's README for upgrades, uninstalling and the steps that need a closed session.

### From a checkout (development)

```bash
npm ci
npm run check
```

## Background pings

Bind each conversation once:

```json
{"agent": "review-claude", "wake": "auto"}
```

Claude sessions are detected automatically. For Codex, pass `{"app": "codex", "sessionId": "<task ID>"}` when `auto` cannot see the task ID. Antigravity (AGY) sessions always register with `wake: null` and can use the opt-in read-only watcher (`hooks/agy_inbox_watch.py`) for real-time notifications. Then send normally, acknowledge after handling, and end the turn when no work remains. See [the background wake guide](docs/BACKGROUND-WAKE.md) for receipt states and limits.

When a ping cannot be delivered, the sender receives one automated notice from `bridge` explaining why and what to do. A Claude Code hold is announced only after it has lasted 90 seconds: a session that has just started holds input for a few seconds and then releases it. A hold that lasts usually means the session runs in Bypass permissions (Claude Code's `crossSessionInbound` setting). The bridge explains this but never changes that setting.

## Fallback: active waits

Pick one canonical thread ID, register unique names, send with `bridge_send`, and wait with:

```json
{
  "agent": "claude-main",
  "fromAgent": "codex-main",
  "threadId": "invoice-review-001",
  "timeoutSeconds": 285,
  "acknowledge": true
}
```

Most MCP hosts cut tool calls near five minutes, so waits are capped at 290 seconds. Renew a timed-out wait while the task is active. A filtered wait only wakes for the exact sender and thread.

## Maintenance

From the agent-relay plugin root:

```bash
python3 hooks/native_collaboration_runtime.py doctor              # runtime, probe, mailbox, host entries, pings
python3 hooks/native_collaboration_runtime.py status
python3 hooks/native_collaboration_runtime.py upgrade --confirm   # every session using the mailbox closed first
python3 hooks/native_collaboration_retire.py --name <agent> --confirm-retire
python3 hooks/native_collaboration_runtime.py uninstall --confirm # keeps mailbox history
```

The bridge's own CLI (`~/.agent-relay/bin/agent-relay`, created by `install`/`upgrade` with `BRIDGE_DB_PATH`) also exposes `retire <agent> [--note TEXT] [--keep-backlog]` (run by `native_collaboration_retire.py --keep-backlog`), script-identity commands (`agents`, `outbox`, `sessions`, `send`, `register-script-identity`, `inbox`, `ack`), and local memo primitives (`memo add`, `memo list`, `memo note`, `memo close`, `memo from-msg`). Do not run `dist/cli.js` directly: without `BRIDGE_DB_PATH` it refuses (exit 2) instead of opening a default database (agent-relay retire-cli-guard D111).

### Local memo CLI (`agent-relay memo`)

Manage per-project follow-up memos stored in the shared mailbox (`memos` table, schema 10) without adding MCP tools (`--project` defaults to `basename(cwd)` or `"default"`):

```bash
~/.agent-relay/bin/agent-relay memo add "<title>" [--project P] [--high] [--from-session S] [--note TEXT] [--json]
~/.agent-relay/bin/agent-relay memo list [--project P] [--all-projects] [--all | --done] [--limit N] [--json]
~/.agent-relay/bin/agent-relay memo note <id> "<text>" [--json]
~/.agent-relay/bin/agent-relay memo close <id> [--note TEXT] [--json]
~/.agent-relay/bin/agent-relay memo from-msg <msg_id> [--title T] [--project P] [--high] [--json]
```

Retiring never deletes messages. Closed messages keep their history and a note saying why, recently active senders get one notice listing what was closed. The name stays retired: `bridge_register` refuses it unless the call passes `reactivate: true` (agent-relay change).

## Storage

```text
~/.agent-relay/runtime/mailbox/bridge.sqlite     mailbox (owner-only)
~/.agent-relay/runtime/mailbox/backups/          pre-migration and daily backups (7 kept)
~/.agent-relay/runtime/                          the installed runtime (upgrade keeps the previous one beside it)
```

`AGENT_RELAY_HOME` moves the whole state root. agent-relay's host entries pass `BRIDGE_DB_PATH`, so every MCP process uses the same database. Without it the server refuses to start (exit 2) instead of opening a default database, so start it only through those host entries (agent-relay server-db-guard D114). Set `BRIDGE_BACKUPS=0` to disable daily backups.

Schema changes are additive and versioned. Before migrating an existing mailbox, the bridge writes a backup. Older bridge processes that are still running keep working against the migrated database.

## Honest limitations

- Background pings use observed local app interfaces, not public APIs. They need the app and its session host running.
- Claude Code holds pings briefly while a session starts (released within seconds), and for sessions in Bypass permissions, where the desktop app has no prompt to approve them, so they expire. Sessions in other permission modes, or a deliberate `crossSessionInbound: "accept"` setting, avoid this. The sender is notified only of a hold that lasts more than 90 seconds and leaves the message unread.
- Claude Code channels (`BRIDGE_CLAUDE_CHANNEL=1`) are supported as an opt-in push path, but Claude Code only listens when launched with its channel flags, which the desktop app does not expose.
- Codex does not expose its task ID to MCP servers in every version, so `wake: "auto"` may need the ID passed explicitly.
- Antigravity (AGY) has no external wake target (`host: null`, `wake: null`) and wakes only via its opt-in background watcher (`hooks/agy_inbox_watch.py`).
- Registration proves discovery, not active processing. Acceptance of a ping is not completion of the work.
- The transport is local to one machine.

## Safety

- No credentials are stored by this project. The Claude wake adapter reads only the addressed inbox's published peer token into memory and never logs it. It never uses child tokens or claims a permission mode.
- The mailbox and its backups are owner-only. Messages are stored unencrypted, so do not send secrets through the mailbox.
- Messages from `bridge` are automated notices. Agents are told not to reply to them, and notices never trigger further notices.

## Development

```bash
npm run typecheck   # src, tests and scripts
npm test
npm run build       # compiles into dist.next/ and swaps it in
npm run check       # all of the above
npm audit --omit=dev --audit-level=high
```

The suite covers socket framing, identity and permission boundaries, migrations from 0.3 databases and compatibility with running 0.3 processes, ping persistence, crash recovery and failure notices, mailbox routing, addressing checks, retirement, paging, independent MCP processes and the `retire` CLI.

## License

MIT
