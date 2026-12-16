# Collaboration interface

The public contract of the collaboration capability that moves from Spec Guard into the standalone
`agent-relay` plugin. Defined by [spec/collaboration-interface.md](../spec/collaboration-interface.md) under
the accepted [collaboration-split Proposal](../spec/proposals/collaboration-split.md).

How to read it:

- **Current (baseline)** is the behaviour agent-relay started from. Every fact cites its evidence: `[BL §…]` is a section of the
  [pre-split baseline](baselines/collaboration-pre-split.md); `S:path:line` is Spec Guard at `54d0426`;
  `B:path:line` is the pinned upstream bridge `WebisityStudio/claude-codex-mcp-bridge@8f12c880` (MIT), vendored
  unchanged at [`plugins/agent-relay/bridge/`](../plugins/agent-relay/bridge/UPSTREAM.md) (`bridge-vendoring`), so a
  `B:` citation resolves inside this repository until a module changes that file.
- **Hardening target** is where agent-relay must end up. Targets carry no final parameter values; each
  names its owning hardening module, where the values are decided.
- The agent-relay translation must reproduce the current column, apart from the two naming changes
  approved as D1 (section 13). The hardening modules must reach the target column.
- **What ships now** is the Current (baseline) column plus the parts of the Hardening target column marked
  done ("Done in …", "done: …") or "Since interface …".

## 1. Scope and versioning

- **What it is.** A private same-Mac channel between Claude Code, Codex, and Antigravity (AGY) sessions: a durable
  mailbox, best-effort wake of bound sessions (plus opt-in read-only inbox watching for AGY), and a local per-project
  memo CLI (`agent-relay memo`). Messages are data, never authority.
- **What it is not.** Not a network service, not a tracker or job queue, not a cross-machine or
  cross-platform transport, not an authorization channel, not a general orchestrator. Upstream worker and
  orchestration tools were removed in 0.5.0 (§2.2).
- **Interface version.** This document defined interface `1.0`; agent-relay 0.6.0 implements `2.0` (the
  round-2 batch: `bridge_send` no longer returns the body, same-host delegation and the `host-native` intent are
  removed, woken Codex turns are no longer gated). A change that removes or renames a tool,
  field, state, or command, or narrows an accepted input, is breaking and bumps the major number; additions
  bump the minor number. agent-relay 0.7.0 implements `2.1` (`awaiting-reply-view`: `expectsReply`, `awaitingReply`,
  `owesReplies`; mailbox schema 6). agent-relay 0.7.1 implements `2.2` (`read-own-sent`: `bridge_inbox` `messageId`
  also reads the caller's own sent messages, with `direction`; schema 6 unchanged). agent-relay 0.8.0 implements `2.3`
  (`request-closing`: `bridge_send` `alsoAnswers`, `withdraws` and `closed`, `closedBy`, outcome `withdrawn`, `direction`
  `"answer"`; mailbox schema 7). agent-relay 0.8.1 implements `2.4` (`agents-view-polish`: `bridge_agents` paging and short
  retired entries, message status for any caller, presence `activity`, a 2 s cap on asking the ChatGPT app; schema 7
  unchanged). agent-relay 0.8.2 implements `2.5` (`accepted-unread-notice`: `wake.doubt` in `bridge_outbox` and
  `bridge_wake_status`, `waiting.doubtfulIds` in `bridge_agents`, and the meaning of `bridge_agents`' fields written down;
  schema 7 unchanged). agent-relay 0.8.3 implements `2.6` (`codex-approval-presence`: a Codex task the ChatGPT app has
  loaded may also read `waiting-approval` or `waiting-input`; schema 7 unchanged); 0.8.4 keeps `2.6` (a fix only).
  agent-relay 0.8.5 implements `2.7` (`request-closing` revision: an already closed request in `alsoAnswers` or
  `withdraws` is skipped and listed in `skipped` instead of refusing the send; schema 7 unchanged).
  agent-relay 0.9.0 implements `2.8` (`script-access`: the script commands of §2.4 and script identities; schema 7
  unchanged). agent-relay 0.9.3 implements `2.9` (`post-090-bridge` D253: a duplicate retry of a send with `alsoAnswers`
  or `withdraws` lists in `skipped` the ids that another message has closed, instead of `[]`; schema 7 unchanged).
  agent-relay 0.9.4 implements `2.10` (`delivery-robustness` D259–D265: a `bridge_send` that fails after storing the
  message returns it with a "Saved as #id" warning instead of an error; a Claude hold is announced to the sender only
  after it has lasted 90 seconds, and the hold explanation says a just-started session is the usual cause; schema 7
  unchanged). agent-relay 0.9.6 implements `2.11` (`script-inbox-ack` D271–D275: the script commands `inbox`
  and `ack` of §2.4, acting only as a script identity; schema 7 unchanged). The first release after 0.9.6 implements `2.12`
  (`paused-session-link` D287/D292: Claude desktop links recorded by `bridge_register` and returned by `bridge_agents`; mailbox schema 8).
  agent-relay 0.10.1 implements `2.13` (`outbox-stale-filter` D294–D296: stale outbox entries are left out by default; mailbox schema 8 unchanged).
  The next release implements `2.14` (`idle-wake-batching` D299–D305: batched pings for idle Claude recipients,
  explicit wake overrides, send warnings, a pending reason of `idle`, and mailbox schema 9 (`wake_jobs.explicit_wake`)).
  agent-relay 0.13.0 keeps interface `2.14`, adds Antigravity (AGY) host support, removes `session-routing`,
  `session-delegation`, `collaboration-ops`, and `state_migration.py` (`#224`), and upgrades the mailbox to schema 10
  (`local-memo-cli`: adds the `memos` table for `agent-relay memo` with zero new MCP tools).
- **Plugin version.** agent-relay follows its own semver, independent of Spec Guard. Its release notes state
  the interface version it implements.
- **Spec Guard requirement.** Spec Guard requires interface `>= 1.0, < 3.0` (since Spec Guard 0.56.0; before it,
  `< 2.0`) and checks `interface.json` at run time; no host manifest dependency is relied on, because Codex 0.160 has
  none [BL §Prerequisites].

## 2. Tool list

### 2.1 MCP mailbox tools

The MCP server exposes exactly these ten tools to hosts. Server name `agent-relay` (Claude) / `agent_relay` (Codex),
`plugins/agent-relay/hooks/native_collaboration_adapters.py:26-27`; before the split it was
`spec-guard-native-collaboration` / `spec_guard_native_collaboration`, S:plugins/spec-guard/hooks/native_collaboration_adapters.py:23-24.

| Item | Current (baseline) | Hardening target |
|---|---|---|
| `bridge_register` | In: `agent` (unique readable name), `capabilities?` string[], `wake?` `"auto"` \| `{app: codex\|claude, sessionId}` \| `null` (omitted keeps the binding). Out: the agent row with wake binding. Registering again reactivates a retired agent (until cleanup-gaps D61: since interface 1.1 a retired name is refused unless `reactivate: true`, and the result adds `reactivated: true`). B:src/server.ts:104-158 | Since interface 1.2 (`codex-gated-wake` D65/D66) a Codex binding is accepted under auto-approval: every woken Codex turn carries `approvalsReviewer: "user"`, `approvalPolicy: "on-request"`, read-only sandbox; before that: reject a `wake` binding when the host session is auto-approved, including Codex `approvals_reviewer = "guardian_subagent"` (finding 1) — `identity-check` (done for Codex: `approvals_reviewer = "guardian_subagent"` or `approval_policy = "never"`, unreadable config fails closed; Claude's mode is not visible to the bridge; `takeover` added); since interface 1.3 (`acceptance-030-gaps` D75/D75a) an optional `host: {app: "codex", sessionId}` lets a Codex task name its own thread without binding wake: it is recorded for notices and the waiting list only, binds nothing, proves nothing and never satisfies `takeover`; refused from a verified (Claude) caller or beside a differing wake target. Since interface 2.12, a verified Claude host may record optional `desktop: {link, title?}`: `link` has the Claude desktop format, `title` is cleaned and cut to 120 characters; omitted keeps it, `null` clears it, and moving the name clears it unless supplied. It is recorded, not proof. |
| `bridge_send` | In: `from`, `to` (name or `*`), `body`, `threadId?`, `idempotencyKey?`, `wake?`, `allowUnregistered?`. Out: the stored message plus `warnings`. B:src/server.ts:159-200 | `from` verified against the host identity; body may come from a file path; returns a delivery state (section 5) — `identity-check`, `ops-commands` (done: `bodyFile`), `delivery-state-machine` (delivery state done in `delivery-state-machine`: `deliveryState`, `expiresAt`, `expiresInSeconds`; done in `idempotency`: `replyTo`, `duplicate`, a reused key with different content refused; done in `identity-check`: `from` must be an identity this session registered, else refused with guidance); since `acceptance-030-gaps`: a recipient with no wake binding and no known host adds a warning (D72); since `post-090-bridge` D251 a script identity recipient adds a warning that nothing wakes it (instead of the stale-binding one; since `script-inbox-ack` D274 it adds that the script reads it with `agent-relay inbox` and that until then it stays queued and may expire), and Codex notices are reported as attempted, not seen (D76); since interface 2.1 (`awaiting-reply-view` D201): `expectsReply?` (boolean, default false) marks a direct message as a request expecting an answer linked by `replyTo`; refused on a broadcast; may be combined with `replyTo`; part of the idempotency comparison; every message returned carries `expectsReply` Since interface 2.3 (`request-closing` D217, D219, D222): `alsoAnswers?` (up to 20 ids of further open requests addressed to `from` that this message also answers) and `withdraws?` (up to 20 ids of `from`'s own open requests to `to` that it no longer needs); each closes once, as `answered` or `withdrawn`; if any id cannot be closed nothing is stored and the refusal names it; with either list the result carries `closed: [{id, kind}]` (a bridge older than 0.8.0 ignores both lists and returns no `closed`). When `alsoAnswers` closes another sender's request, that sender gets one `bridge` notice (D218). Since interface 2.7 (`request-closing` revision D237, D238): a request already closed (withdrawn, answered, `failed` or `expired`) is skipped and the message is sent; with either list the result also carries `skipped: [{id, reason, by?}]` (`reason` `withdrawn`, `answered`, `failed` or `expired`; `by` the closing message, absent for `failed` and `expired`; since interface 2.9 (`post-090-bridge` D253) a duplicate retry lists the ids of its lists that the stored message did not close and that are closed now, `[]` when there are none; before 2.9 a duplicate retry returned `[]`); still refused, with nothing stored: no such message, a message not addressed to `from` (`alsoAnswers`) or not sent by `from` to `to` (`withdraws`), a message that is not a request, and the list-shape checks. A bridge older than 0.8.5 returns no `skipped` and refuses instead; D218's notice goes only to requests this message closed. Since interface 2.10 (`delivery-robustness` D261, D263): an error means nothing was stored; when a step after storing fails (the database busy), the result is the stored message with a warning "Saved as #id; … Do not send it again." (`wake` may be null), and a send that reports an error is retried with the same `idempotencyKey`. Since interface 2.14 (`idle-wake-batching` D299–D305): If `wake` is omitted, its ping may be held for an idle Claude recipient when the message needs no reply. For a bound direct recipient, `wake: true` always pings without applying the idle threshold, and `wake: false` stores the message silently. When the send-time check predicts a hold, the result includes the D305 warning `"<agent>" has been idle for N min; this message needs no reply, so its ping is held and goes out with its next wake (see bridge_outbox).` The dispatcher decides whether to hold the ping. |
| `bridge_inbox` | In: `agent`, `includeAcknowledged?`, `fromAgent?`, `threadId?`, `afterId?`, `limit?` (1–200, default 25), `maxChars?`, `maxBodyChars?`. Out: oldest-first page, `hasMore`. B:src/server.ts:226-248 | Done in `delivery-state-machine`: expired messages hidden by default; `bridge_inbox` lists them with `includeExpired` (history); `bridge_wait` never returns them. Since interface 1.4 (`inbox-read-receipt` D99, D100): anyone may list, but only the identity itself (identity-check D37) records the read; the result carries `readRecorded` (boolean, always) and, when false, `readNote` (string: the read changed no delivery state, the recipient will still be pinged, register again if it is this session's own name). Since interface 2.2 (`read-own-sent` D212, D213): `messageId` also reads a message `agent` sent (direct or broadcast), in the same parts; the message carries `direction` (`"received"` or `"sent"`); reading a sent message records nothing (`readRecorded: false` with a `readNote` saying so); a refused id says whether it does not exist or was neither sent to nor by `agent`, naming its sender and recipient. Since interface 2.3 (`request-closing` D218): `messageId` also reads an answer that closed one of `agent`'s requests through `alsoAnswers`, with `direction: "answer"`; a consumer treats a `direction` it does not know as `"received"` |
| `bridge_ack` | In: `agent`, `ids` (≥1). Marks handled; history kept. B:src/server.ts:292-308 | Done in `delivery-state-machine`: acknowledgement moves the wake job to the final state `acknowledged` (finding 5) |
| `bridge_outbox` | In: `agent`, `includeAcknowledged?`, `includeStale?`, `limit?` (1–200, default 30). Out: unacknowledged direct sends, newest first, with ping outcome and recipient status. B:src/server.ts:348-364 | Done in `delivery-state-machine`: each entry carries `deliveryState` and `expiresAt`. Since interface 2.1 (`awaiting-reply-view` D202, D203): every entry carries `expectsReply`, the result carries `totalAwaitingReply`; `awaitingReply?` lists only open requests (marked, no message with `replyTo` = its id, not `failed` or `expired`, recipient not retired; an acknowledgement does not close one), oldest first, ignoring `includeAcknowledged`, each with `waitingSeconds` and `recipientPresence` (read only for that page's recipients; a Codex lookup waits at most 2 s and a silence reads `unknown`). **Stability:** within 2.x these fields are only added to. Since interface 2.3 (`request-closing` D220): an entry closed through `alsoAnswers` or `withdraws` carries `closedBy: {messageId, kind}` (`answered` or `withdrawn`); an `alsoAnswers` answer is listed in `replies`; `awaitingReply`, `totalAwaitingReply` and `owesReplies` no longer count closed requests. Since interface 2.5 (`accepted-unread-notice` D230): while a Codex ping the ChatGPT app accepted at least five minutes (and at most a day) ago leaves its direct message unread and unacknowledged, the message's `wake` carries `doubt: {reason: "accepted-unread", since}` (`since` the ISO accepted time) and its `detail` gains a sentence; both disappear once the recipient reads or acknowledges it. The task's mailbox connection may be closed ("Transport closed"), or the task read before registering its name again in a new bridge process, so the read was not recorded. A consumer treats a `doubt.reason` it does not know as a doubt without detail. Since interface 2.13 (`outbox-stale-filter` D294–D296), stale entries are left out by default: those whose `deliveryState` is `expired` or whose recipient is retired; a reactivated name and an unknown recipient are listed. `includeStale?` lists them as before. When at least one is hidden, `hiddenStale` counts the whole matching result, not just this page; it is absent with `includeStale` or `awaitingReply`. `totalUnacknowledged` is unchanged. A 2.12 caller therefore sees fewer old entries. Since interface 2.14 (`idle-wake-batching` D299–D305): A pending wake has `pendingReason: "idle"` when its ping is held for an idle Claude recipient. Consumers must treat an unknown `pendingReason` as pending. |
| `bridge_agents` | In: `includeRetired?`. Out: agents with unread count, last activity, wake binding, recent ping health. B:src/server.ts:326-347 | Since interface 1.3 (`acceptance-030-gaps`): `host` carries `verified` (true only for a Claude host, D75a), and an agent whose recorded host is Codex with messages waiting carries `waiting: {count, from, ids}` (unacknowledged, not failed or expired, at most 20 ids, no bodies; D77). Since interface 2.12, a non-retired entry with a recorded Claude desktop link carries `desktop: {link, title}`. Since 0.6.10 (`waiting-list-all-hosts`, D198): every non-retired agent with unhandled direct messages carries `waiting`, whatever its host, plus `oldestAt` (ISO time of the oldest one); with `presence` and `wake` it answers "stopped while messages wait". `presence.state` is one of `running`, `waiting-approval`, `waiting-input`, `stopped`, `not-loaded` (since 0.6.11, `codex-not-loaded` D200: the ChatGPT app did not answer for that Codex task, usually not opened since the app started) or `unknown`; it may gain values within 2.x, and a consumer treats a value it does not know as `unknown`. **Stability:** within interface 2.x the fields `name`, `presence.state`, `wake`, `unread` and `waiting.{count, from, ids, oldestAt}` are only added to, never renamed, removed or given a different meaning. Since interface 2.1 (`awaiting-reply-view` D204): an agent others wait on carries `owesReplies: {count, ids (oldest 20), oldestAt}`, the open requests addressed to it; absent when there are none. **Stability:** within 2.x `owesReplies.{count, ids, oldestAt}` are only added to, never renamed, removed or given a different meaning. Since interface 2.4 (`agents-view-polish` D223, D225, D226): `includeRetired`, `maxChars?` (1 000–400 000, default 48 000) or `afterName?` make the result paged — `count` is then the entries on the page, `hasMore` and, when true, `nextAfterName` continue it; a call with none of them is not paged (every active agent, `count` the total, `hasMore: false`). A retired agent's entry carries only `name`, `retiredAt`, `retiredBy`, `retireNote`, `unread`, `lastActivity`, `wake` and `waiting` when present. A running Claude presence carries `activity` (`busy` or `idle`) when Claude Code says which; consumers treat it as optional. The ChatGPT app is asked for at most 2 s, so `not-loaded` may also mean the app did not answer within 2 s. Since interface 2.5 (`accepted-unread-notice` D230, D231): `waiting` carries `doubtfulIds` (oldest first, at most 20), the waiting messages whose delivery is in doubt (see `bridge_outbox` `wake.doubt`); absent when none. **What the fields mean (D231, wording only):** `lastSeen` changes only when that identity calls a mailbox tool (register, send, inbox, ack, wait …), and `lastActivity` is the latest of `lastSeen`, its last sent message and its last acknowledgement; neither is a heartbeat, and neither says whether the identity's connection works. `presence.state` `running` means, for Claude, that the session's process is alive, idle included, and for Codex, that the ChatGPT app has the task loaded; neither means the mailbox (MCP) connection works, and after "Transport closed" it can still read `running` (`waiting.doubtfulIds` is the signal for that case). `waiting` clears when the recipient acknowledges a message (or it fails or expires); `owesReplies` clears when the recipient answers with `replyTo`, the request is closed through `alsoAnswers`, or its sender withdraws it with `withdraws` (or it fails or expires, or the recipient is retired); an acknowledgement does not clear `owesReplies` (D202). Since interface 2.6 (`codex-approval-presence` D232–D236): a Codex task the ChatGPT app has loaded may also read `waiting-approval` (a command, file change or permission request waits for the user's approval in that task) or `waiting-input` (the task, or a tool it uses, waits for the user's answer), with a fixed English `detail` and `since` (when the request started) when the app gives it — a command or file-change approval carries it, a `waiting-input` for the task's own question (`item/tool/requestUserInput`) does not (its request has no start time); read from the app's own list of pending requests, never answered by the bridge. A Codex `running` now means the app has the task loaded and no pending request was seen, or the list could not be read within the 2 s cap. The same values reach `bridge_outbox` `recipientPresence` and the `bridge_send` warning |
| `bridge_sessions` | In: none. Out: live Claude session ids and `thisSession` when the host exposes it; reads no content. B:src/server.ts:201-213 | Unchanged |
| `bridge_wake_status` | In: `agent?`. Out: up to 100 recent wake jobs with a per-state summary. B:src/server.ts:214-225 | Status by message id — `ops-commands` (done: `messageId`). Since interface 2.3 (`request-closing` D220): with `messageId`, `outcome` may be `withdrawn` (a reply still wins: `replied`), and `closedBy: {messageId, kind}` is present when a request was closed through `alsoAnswers` or `withdraws`; a consumer treats an outcome it does not know as `pending`. Since interface 2.4 (`agents-view-polish` D224): `messageId` is answered for any caller, not only the sender or recipient (as `bridge_inbox` already shows any message); reading it records nothing. Since interface 2.5 (`accepted-unread-notice` D230): while a Codex ping the ChatGPT app accepted at least five minutes (and at most a day) ago leaves its direct message unread and unacknowledged, with `messageId`, `wake` carries `doubt: {reason: "accepted-unread", since}` (`since` the ISO accepted time) and its `detail` gains a sentence; both disappear once the recipient reads or acknowledges it. The task's mailbox connection may be closed ("Transport closed"), or the task read before registering its name again in a new bridge process, so the read was not recorded. A consumer treats a `doubt.reason` it does not know as a doubt without detail. Since interface 2.10 (`delivery-robustness` D259, D260): `explanation` for a Claude hold says Claude held the message by permission-mode parity, usually because the session has just started (released within seconds), possibly because it runs in Bypass permissions, and not to resend; the sender's `bridge` notice for a Claude hold is sent only once the hold has lasted 90 seconds, and not when the message was read or acknowledged (D268). Since interface 2.14 (`idle-wake-batching` D299–D305): A pending job has `pendingReason: "idle"` when its ping is held for an idle Claude recipient. Consumers must treat an unknown `pendingReason` as pending. |
| `bridge_thread` | In: `threadId`, `beforeId?`, `afterId?`, `limit?` (default 30), `maxChars?`, `maxBodyChars?`. B:src/server.ts:309-325 | Unchanged |
| `bridge_wait` | In: `agent`, `fromAgent?`, `threadId?`, `timeoutSeconds?` (1–290, default 285), `acknowledge?` (default true), `limit?`, `maxChars?`. Waits for a new inbox message; cannot wake an ended turn. B:src/server.ts:249-291 | Wait on a specific message id's outcome — `ops-commands` (done: `messageId`; acknowledges nothing). Since interface 1.4: `readRecorded` / `readNote` as in `bridge_inbox`; with `acknowledge: false` another identity's messages may be watched without recording a read |

Since interface 2.14 (`idle-wake-batching` D299–D305), idle holds apply only to Claude recipients.
`BRIDGE_IDLE_HOLD_MS` sets the idle threshold in milliseconds (default 60 min, `0` disables holding). A held ping
leaves the message queued. The bridge releases the held ping when the recipient's session is active again, before
sending another ping to that recipient, or once the message is within an hour of expiry. If the session stops, the
bridge releases the ping to the normal offline handling. A bridge starting with holding disabled releases all held pings.

### 2.2 Upstream tools (removed in 0.5.0)

| Item | Current (baseline) | Hardening target |
|---|---|---|
| `bridge_retire`, `ask_codex`, `review_with_codex`, `bridge_orchestrate_codex`, `bridge_continue_codex`, `bridge_orchestration_wait`, `bridge_orchestration_status` | Listed as denied, S:plugins/spec-guard/hooks/native_collaboration_runtime.py:149-152. Claude gets exact deny rules, Codex an `enabled_tools` allowlist of the ten mailbox tools, S:plugins/spec-guard/hooks/native_collaboration_adapters.py:38-63. The probe fails if upstream exposes any tool outside the two lists, S:plugins/spec-guard/hooks/native_collaboration_runtime.py:191-197 | Removed from the server in 0.5.0 — `orchestrator-removal` (done: D90–D92). The server registers only the ten mailbox tools and the probe requires exactly them; install writes no deny rules; `uninstall-claude` still removes the seven rules 0.4.0 wrote. Retiring stays the CLI `retire`. Tag `v0.4.0` has the removed code. |

### 2.3 Command-line entries

| Item | Current (baseline) | Hardening target |
|---|---|---|
| Runtime | `native_collaboration_runtime.py status \| probe \| install [--root --node --npm]`; status never creates the runtime; install refuses an existing root. S:plugins/spec-guard/hooks/native_collaboration_runtime.py:200-214 | `doctor` aggregates status, probe, host entries and identity — `ops-commands` (done: `doctor`, read only; identity is `whoami` in the bridge, since only the bridge knows its caller); since interface 1.4 (`upgrade-recovery` D104–D109): `rollback --confirm` (back to the newest `runtime.previous-*`), `recover --confirm` (an interrupted swap back to its starting runtime), and `status` state `interrupted` (a swap journal `runtime-swap.json` exists; other commands refuse) |
| Host adapters | `native_collaboration_adapters.py claude \| codex` (print fragments), `install-claude \| install-codex`, `uninstall-claude \| uninstall-codex --confirm-uninstall`. [references/collaboration-runtime.md, S:plugins/spec-guard/references/collaboration-runtime.md:41-69] | Back up host settings before any write; complete uninstall that keeps history — `safe-uninstall` (done) |
| Identity retire | `native_collaboration_retire.py --name <exact> --confirm-retire`; refuses unacknowledged deliveries (cleanup-gaps D59: expired ones do not count; the refusal lists up to ten blocking ids with their state); keeps backlog. S:plugins/spec-guard/references/collaboration-runtime.md:84-94; 12 retirements [BL §Cleanup] | Unchanged |
| Delegation controller | Removed in `0.13.0` (`#224`; historical `session-delegation` CLI is no longer shipped) | Use the `delegate` plugin for cross-backend review or execution |
| `whoami`, status/wait by message id, body from file | None (gaps h, i) [BL §Gap analysis, items h and i] | Provided — `ops-commands` (done: `bridge_sessions.whoami`, `bridge_wake_status`/`bridge_wait` with `messageId`, `bridge_send.bodyFile`; no new MCP tool, so host entries stay valid) |

### 2.4 Script commands (since interface 2.8, `script-access` D240–D245; `inbox` and `ack` since 2.11, `script-inbox-ack` D271–D275)

For scripts and launchd jobs, which have no PATH entry for node and cannot read `~/Documents`. `interface.json`'s
`script` block lists each command's argv; `~` is `$HOME`, and `<agent>` / `<script identity>` are placeholders.

| Command | Output (one JSON object on stdout) | Notes |
|---|---|---|
| `agents` | `bridge_agents` without parameters, field for field (same code) | read-only |
| `outbox <agent>` | `bridge_outbox {agent}`, field for field; output follows the same default | read-only; records no activity for `<agent>` |
| `sessions` | `bridge_sessions`; `thisSession` and `codexSessionId` are `null`, `whoami.identities` lists the script identities | read-only |
| `send --from <script identity> --to <agent>` | `bridge_send`'s result (`warnings`, `closed`, `skipped`, `wake` after one dispatch) | body from `--body-file <absolute path>` or stdin, never argv; options `--expects-reply`, `--reply-to`, `--thread`, `--also-answers 1,2`, `--withdraws 3`, `--idempotency-key`, `--no-wake`. Since interface 2.14 (`idle-wake-batching` D299–D305): `--wake` requests an explicit wake and bypasses idle holding. The command refuses `--wake` together with `--no-wake` (D307). |
| `register-script-identity <name> [--confirm]` | `{registered, host}` | without `--confirm` it only says what it would do; run by the user (or with the user's explicit agreement) |
| `inbox <script identity>` | `bridge_inbox {agent}`, field for field (same code), with `readRecorded: true` | the script identity's own read: records the read (`read_at`, delivery `accepted`) and activity; options `--from-agent`, `--thread`, `--after-id`, `--include-acknowledged`, `--include-expired`, `--limit` (1–200), `--max-chars` (1000–400000), `--max-body-chars` (0–400000), `--message-id ID [--body-offset N]` for one part of a long body; `continue` lines name `agent-relay inbox <name> --message-id … --body-offset …`; lists broadcasts delivered to it |
| `ack <script identity> --ids 12,15` | `bridge_ack`'s `{acknowledged, remainingUnread}` | acknowledges direct messages and broadcasts delivered to the identity, nothing else; records activity |

- **Launcher.** `install`, `upgrade` and `rollback` write `~/.agent-relay/bin/agent-relay` (0700): `/bin/sh` with the
  runtime path and an absolute node written in; `uninstall` removes it; `doctor`'s `script-launcher` check reports it.
- **Exit codes.** 0 with the object; 2 for a usage error (missing `--from`, a body on argv, no `BRIDGE_DB_PATH`); 1 or 3
  when the runtime is not installed, a swap is in progress, or the mailbox schema is not this runtime's — with one
  sentence on stderr.
- **Read-only.** `agents`, `outbox` and `sessions` open the mailbox with SQLite `readOnly`: no registration, read receipt,
  acknowledgement, expiry sweep or migration. A message past its timeout that no bridge has swept yet may show as not
  expired until a bridge sweeps it (every 2 s while one runs). `inbox` is not read-only: it is the script identity's own
  read and records it, as `bridge_inbox` does for a session's own identity.
- **Script identity.** Recorded with host `{app: "script", sessionId: <name>}` and no wake binding. Only `send`, `inbox`
  and `ack` act as it; no session can (`bridge_ack` and a session's `bridge_inbox` read for it stay refused or unrecorded,
  D37), and these three commands refuse a session identity, saying only its own session reads and acknowledges it
  (D273), and a retired or unknown name; `bridge_register` from a session refuses its name unless the user agrees to
  `takeover`. Its presence is
  `unknown` (detail "script identity"). A 0.8.x bridge shows it as `unknown` or `not-loaded`, cannot act as it, and when sending to it wrongly warns
  that its "Codex task is not open".
- **Wake limits.** `send` dispatches once like `bridge_send`: the next due ping in per-recipient order, which may be
  another message's; a Claude receipt that arrives after the CLI exits is not recorded and that ping stays `unknown`. A Claude session is woken only while its process runs
  (a session the desktop app stopped is not; the message waits and the user is notified after five minutes); a Codex
  task only while the ChatGPT app has it loaded (else `not-loaded`). A script identity is never woken: its script reads what was sent to it,
  replies included, with `inbox` the next time it runs, and acknowledges it with `ack`. Retirement refuses while a
  delivered message is unacknowledged: an expired direct message does not count, a broadcast never expires and must be
  acknowledged.

### 2.5 Local memo CLI (since 0.13.0, `local-memo-cli`, mailbox schema 10)

Local per-project memo primitives run through `~/.agent-relay/bin/agent-relay memo <action>` (requires `BRIDGE_DB_PATH`; adds zero MCP tools). Unless `--project P` is passed, `project` defaults to `basename(cwd)` (or `"default"` when empty/`"/"`).

| Command | Arguments & options | Behavior & output (`--json` or one-line summary) |
|---|---|---|
| `memo add` | `<title> [--project P] [--high] [--from-session S] [--note TEXT] [--json]` | Inserts an `open` row in `memos` (`priority` `"normal"` or `"high"`). If `--note` is non-empty, initializes `notes` with `[<ISO>] <text>`. |
| `memo list` | `[--project P] [--all-projects] [--all \| --done] [--limit N] [--json]` | Opens SQLite `readOnly`. Default filter is current project and `status = 'open'`; `--limit` accepts `1..200` (default `50`). Orders `priority = 'high'` first, then `id ASC`. `--json` returns `{"memos": [...]}`. Refuses `--project` + `--all-projects` and `--all` + `--done`. |
| `memo note` | `<id> <text> [--json]` | Appends `[<ISO>] <text>` to `notes` and updates `updated_at` for memo `<id>` (positive integer). |
| `memo close` | `<id> [--note TEXT] [--json]` | Sets `status = 'done'`, optionally appends `[<ISO>] <text>` to `notes`, and updates `updated_at`. |
| `memo from-msg` | `<msg_id> [--title T] [--project P] [--high] [--json]` | Links a new memo to `messages.id = <msg_id>` (`sourceMsgId`, `fromSession = msg.from_agent`; default title is first non-empty line of `msg.body` up to 120 code points, or `Message #<msg_id>`). Idempotent on `source_msg_id`: returns `{"memo": ..., "duplicate": true}` (or ` (existing)` suffix) if already linked. |

- **Exit codes.** `0` on success; `2` on CLI argument error or missing `BRIDGE_DB_PATH`; `1` on validation or database error (single-line message on stderr).

## 3. Message structure

| Item | Current (baseline) | Hardening target |
|---|---|---|
| Stored message | `id` (integer, increasing), `from_agent`, `to_agent`, `body`, `thread_id?`, `idempotency_key?`, `created_at`. Unique `(from_agent, idempotency_key)`. B:src/schema.ts:27-40 | Adds a delivery state and its timestamps (section 5); idempotency key requires identical content (gap f) — `delivery-state-machine`, `idempotency` (delivery columns done in `delivery-state-machine`: schema 3; done in `idempotency`: key compared on recipient, body, thread and reply link, schema 4 `reply_to`); schema 6 (`awaiting-reply-view` D201) `expects_reply` (`INTEGER NOT NULL DEFAULT 0`) |
| Acknowledgement | `(message_id, agent)` primary key, `acked_at`, `note?`. B:src/schema.ts:42-47, 103 | Unchanged |
| Agent | `name`, `capabilities`, `registered_at`, `last_seen`, `retired_at?`, `retired_by?`, `retire_note?`; wake binding in `wake_targets(agent, target)`. B:src/schema.ts:49-54, 82-84, 100-102 | Records the host identity it was bound from — `identity-check` (done: schema 5 `host_app`, `host_session`; Claude verified from the bridge environment, Codex as claimed) |
| Wake job | `message_id`, `agent`, `target`, `state`, `attempt_id`, `attempts`, `retry_at`, `created_at`, `detail`, `pending_reason?`, `notified_at?`; unique `(message_id, agent)`. B:src/schema.ts:85-94, 104-105 | Unchanged shape; state rules in section 5 |
| Reply | No reply-to field; a reply is an ordinary send on the same `threadId`. B:src/server.ts:159-200 | Replies carry the original message id; only its recipient may reply; same original + same text is de-duplicated (gaps f, g) — `idempotency`, `identity-check` (done in `idempotency`: `replyTo`, thread follows the original, same reply stored once unless it failed or expired; who may reply left to `identity-check`; done in `identity-check`: only the recipient, broadcasts by anyone but the sender, notices by nobody) |
| Memo (schema 10) | Not present before `0.13.0` | `memos`: `id`, `project`, `title`, `status` (`open` \| `done`), `priority` (`normal` \| `high`), `source_msg_id?` (`REFERENCES messages(id)`), `from_session?`, `notes`, `created_at`, `updated_at`; indexes `(project, status, priority, id)` and partial `(source_msg_id) WHERE source_msg_id IS NOT NULL` (`bridge/src/schema.ts:197-210`) |

## 4. Session states

*Registered is not online.* A registered row says only that a name exists.

| Item | Current (baseline) | Hardening target |
|---|---|---|
| registered | A non-retired row in `agents`; says nothing about liveness. [BL §Results item 1] | Unchanged |
| wake-bound | Row has a `wake_targets` entry (`claude` session id or `codex` thread id). [BL §Results item 1] | Binding refused for auto-approved sessions (finding 1) — `identity-check` (done for Codex); since 1.2 Codex binds and each woken turn is gated instead (`codex-gated-wake`) |
| wake-held | Host accepted no ping because of permission, trust, or busy state; reported in `bridge_wake_status`. B:src/wake-queue.ts:9 | Unchanged |
| retired | `retired_at` set; hidden from `bridge_agents` unless requested; history kept. [BL §Cleanup] | Unchanged |
| live (Claude) | Seen in `bridge_sessions` / `ListAgents`; Claude background sessions can hang indefinitely on a permission prompt in `default` mode (finding 6). [BL §Findings 6] | `doctor` reports a session that is live but blocked — `ops-commands` (done: wake-bound Claude session in registry status `waiting`) |
| live (Codex) | A Codex App thread; under manual approval a woken turn waits for a human at every mailbox call (finding 7). [BL §Findings 7] | Documented operating mode; no automatic approval — unchanged |

## 5. Delivery states

*Enqueued is not read is not done.*

| Item | Current (baseline) | Hardening target |
|---|---|---|
| Message enqueued | Row written by `bridge_send`; durable before any wake. B:src/bridge-store.ts:371-385 | Done in `delivery-state-machine`: a direct message starts `queued` with `expires_at` (schema 3) |
| Message read | Not recorded on the message; a wake job moves to `read` when the recipient fetches it. B:src/wake-queue.ts:105-109 | Done in `delivery-state-machine`: `messages.read_at`; a fetch moves the message to `accepted`. Since interface 1.4 (`inbox-read-receipt` D99) only a fetch by the recipient's own identity counts; another session's read changes nothing |
| Message acknowledged | Acknowledgement row; shown as `acknowledgedAt` in outbox and wake status. [BL §Results item 6] | Unchanged |
| Message replied | Not tracked; inferred from a later message on the thread. | Reply linked to its original (section 3) — `idempotency` (done: `bridge_outbox` lists `replies` per sent message); since interface 2.1 (`awaiting-reply-view` D202) a request marked `expectsReply` is open until a message links to it with `replyTo` |
| Wake job states | `pending`, `sending`, `accepted`, `read`, `held`, `refused`, `unknown`, `cancelled`, `expired`. B:src/wake-queue.ts:9 | Unchanged as wake facts |
| Ambiguous submission | A job left `sending` past its retry time becomes `unknown` and is never replayed. B:src/wake-queue.ts:112-114 | Done in `delivery-state-machine`: a lapsed or unconfirmed submission makes the message `unknown`; it is never re-claimed or re-sent; only evidence (late receipt, recipient fetch) moves it to `accepted` |
| Expiry | Wake job `expired` after 1 h offline or 24 h busy; **the message stays readable and can still be acted on later** (gap c). B:src/wake-queue.ts:37-39, 119-124 | Done in `delivery-state-machine`: message `expired` after its queue timeout (default 24 h, `BRIDGE_QUEUE_TIMEOUT_MS`, per-send `expiresInSeconds` 1 min…7 d); its ping is marked `expired` so the sender is notified; hidden from inbox/wait, kept in history |
| Wake after acknowledgement | Job stays `read` with detail "work is not yet acknowledged" after `acknowledgedAt` is set (finding 5). [BL §Findings 5] | Done in `delivery-state-machine`: wake state `acknowledged` |
| Target state machine | None as a message state (gap a). | Done in `delivery-state-machine` (`bridge/src/delivery.ts`, one table): `queued → sending → queued \| accepted \| failed \| unknown`, `queued → accepted` (fetch), `queued → expired`, `unknown → accepted` by evidence only (user decision); `accepted`, `failed`, `expired` final |

## 6. Delivery semantics

| Item | Current (baseline) | Hardening target |
|---|---|---|
| Exactly-once | Not promised. The mailbox and a host inbox share no transaction; a host "accepted" ping is not "processed by the peer". S:plugins/spec-guard/references/collaboration-runtime.md:80-82 | Done in `delivery-state-machine`: README and the `bridge_send` / `bridge_outbox` descriptions |
| Unknown is never replayed | Wake jobs: yes, B:src/wake-queue.ts:112-114. Routing: `nativeDispatch=unknown` only reconciles, never re-sends or falls back, S:plugins/spec-guard/skills/session-routing/SKILL.md:36-39, 61-62, 114-116 | Done in `delivery-state-machine` (gap b) |
| Persist before submit | Present: message row before wake, job `sending` before the host call [BL §Gap analysis, item d] | Done in `durable-ordering`: each wake step (claim, finish, read, acknowledge, expiry) writes job and message in one transaction; crash-injection tests (SQLite triggers aborting the second write, a bridge dying between submit and finish) |
| Ordering, independence, cap | Partial [BL §Gap analysis, item e] | Done in `durable-ordering`: one ping in flight per recipient, oldest first, across processes (an `unknown`/`held` head does not block; order is dispatch order — the inbox stays oldest-first); recipients independent; no ping for an already fetched message; pending cap `BRIDGE_MAX_PENDING_PER_RECIPIENT` default 100 counting undelivered (`queued`/`sending`/`unknown`, unacknowledged) messages, refused at the cap, warned at 80 % |
| Retry key and reply de-duplication | Partial: a reused key with different content returns the old message silently [BL §Gap analysis, item f] | Same key with different content is rejected; same original + same reply text is de-duplicated — `idempotency` (done; the refusal names the stored message and says no resend is needed) |
| Evidence words | `delivered`, wake, ack, and reply are separate facts; fields without proof are `unknown`/`unavailable`, never inferred from exit status or activity. S:plugins/spec-guard/skills/session-routing/SKILL.md:75-79 | Unchanged |

## 7. Identity rules

| Item | Current (baseline) | Hardening target |
|---|---|---|
| Naming | Readable prefix (user alias or host + project) plus a short random suffix; lazily registered on first join/send/read intent. S:plugins/spec-guard/skills/collab/SKILL.md:24-30 | Unchanged |
| Reuse and takeover | A session reuses its first successful identity; it must not register, bind wake for, or take over another session's name. S:plugins/spec-guard/skills/collab/SKILL.md:32-34 — enforced by instruction only; `bridge_register` itself accepts any name, B:src/server.ts:104-158 | Server refuses re-binding a name to a different host session without explicit confirmation — `identity-check` (done: `takeover: true`; the silent move from a dead Claude session removed) |
| Sender | `from` is free text; an unregistered sender gets a warning only [BL §Gap analysis, item g] | `from` must match the calling host's identity; mismatch rejected — `identity-check` (done: registered through this bridge process, or recorded for this verified Claude session; Codex bridges carry no session id, so a Codex session re-registers after a restart) |
| Who may reply | Anyone may send on any thread [BL §Gap analysis, item g] | Only the addressed recipient may reply to a message id — `identity-check` (done) |
| Missing identity | Wake binding stops when the session id cannot be confirmed; titles, processes, and recent activity are never guessed. S:plugins/spec-guard/skills/collab/SKILL.md:32-34 | Explicit guidance text returned to the agent — `identity-check` (done) |

## 8. Authorization and wake rules

| Item | Current (baseline) | Hardening target |
|---|---|---|
| Default | Registration sets `wake: null`; binding only on the user's explicit request in the current session. S:plugins/spec-guard/references/collaboration-runtime.md:76-79 | Unchanged |
| Auto-approved sessions | Full-auto or bypass sessions must not bind wake (rule in skill and docs). Codex `approvals_reviewer = "guardian_subagent"` is **not** detected; two threads bound under it [BL §Findings 1] | Binding refused when the host session is auto-approved, guardian included — `identity-check` (done for Codex, at bind and at each ping; Claude stays a skill rule). Replaced for Codex by `codex-gated-wake`: the woken turn is gated (D65); a gated wake is sent only for ChatGPT app ≥ 26.930 and its turn record is checked afterwards, else held / `codex-gate.off` (D66); undeliverable Codex pings notify the user once (D67); since `notify-channel` the notice names the sender, message, recipient and reason and shows a 60-character one-line preview (D89/D89a, reversing D67's "never the body"; `notify-preview.off` restores it), through terminal-notifier from Homebrew's fixed paths with the preview on stdin when present, else `osascript` (D83–D86) |
| Confirmations | Runtime install, host attachment, uninstall, identity retirement, and new wake bindings each need separate explicit approval. S:plugins/spec-guard/references/collaboration-runtime.md:29-94 | Unchanged |
| Permission files | Never written automatically; missing allow rules are diagnosed with a minimal suggestion. S:plugins/spec-guard/references/collaboration-runtime.md:96-102 | Unchanged |
| Messages are data | Mailbox text never authorizes code, Git, ticket, configuration changes, or new sessions. S:plugins/spec-guard/skills/collab/SKILL.md:18-20 | Unchanged |
| Codex manual approval | Under 请求批准 every mailbox tool call and controller run in a woken turn waits for a human; the App's "reduce prompts" dialog defaults Enter to 帮我批准 [BL §Findings 7] | `codex-gated-wake` D70: `install-codex` pre-approves the ten mailbox tools (`approval_mode = "approve"`), so a gated turn reads and replies without a card; execution still asks |

## 9. Routing (Removed in 0.13.0)

`session-routing` (`session_routing.py` and its skill) was removed in `v0.13.0` (`#224`). Cross-session communication between Claude Code, Codex, and Antigravity (AGY) now routes directly through `agent-relay:collab` and the local `agent-relay` mailbox.

## 10. Delegation (Removed in 0.13.0)

`session-delegation` (`session_delegation_control.py`, `delegation_scope_hook.py`, `delegation.sqlite`, and its skill) was removed in `v0.13.0` (`#224`). Cross-backend review and execution delegation belongs to the `delegate` plugin.

## 11. Spec Guard integration (Updated in 0.13.0)

Spec Guard detects `agent-relay` at run time by reading `plugins/agent-relay/interface.json` (`interface` currently `"2.14"`, compatible range `>=1.0,<3.0`) and invoking its `status` command (`python3 -B hooks/relay_status.py`), which returns `{"ready": true | false, "setup": "<command>"}`. When ready, workflow docs invoke collaboration solely via the unified `agent-relay:collab` skill name. The historical pre-split coupling table (`W1–W8`, `C1–C2`) and retired helpers (`collaboration-ops` / `session-routing` / `session-delegation` / `agent-relay`'s `defect_guard.py` copy) are no longer active as of `v0.13.0`.

## 12. Detection and degradation

| `interface.json` / `status` state | Meaning | Consumer behavior |
|---|---|---|
| `ready` | `agent-relay` installed and enabled, interface within `>=1.0,<3.0`, runtime status ready | Collaboration steps proceed through `agent-relay:collab` |
| `not-installed` | No enabled `agent-relay` plugin on this host | Workflow continues unchanged; collaboration step is skipped with install guidance |
| `incompatible` | Interface outside `>=1.0,<3.0` | Same as not-installed, reporting found vs required versions |
| `runtime-not-ready` | Plugin present, mailbox runtime absent or invalid | Points to `/agent-relay:collaboration` (from `relay_status.py` `setup`); consumer never installs it |
| `unknown` | Check itself failed (timeout, unreadable listing) | Reports state could not be checked; never reports "not installed" |

## 13. State data and migration

| Item | Current (v0.13.0) | Notes |
|---|---|---|
| Mailbox, memos, and runtime | `~/.agent-relay/runtime/` (`mailbox/bridge.sqlite` 0600 with schema 10 including `memos`, `mailbox/backups/`, `data/`, `manifest.json`) | Relocated via `AGENT_RELAY_HOME` (absolute path); `install` refuses an existing root |
| Delegation records & state migration | Removed in `0.13.0` | `delegation.sqlite` and one-time `state_migration.py` (from `~/.spec-guard/native-collaboration/`) were removed in `v0.13.0` (`#224`) |
| Host entries | Claude user MCP `agent-relay`, Codex `[mcp_servers.agent_relay]`, AGY `mcp_config.json` (`hooks/agy_mcp_server.py`) | Claude/Codex managed by `native_collaboration_adapters.py`; AGY auto-mounted via plugin root `mcp_config.json` |
| Permission rules | Project/user allow rules for `mcp__agent-relay__bridge_*` | Users manage their own allow rules (`claude-allow-rules` prints exact rules); agent-relay never rewrites permission files |
| Backup before host config writes | `backups/<UTC>/host-config/` (0700/0600) | Created automatically before Claude/Codex host config writes; may hold credentials, never printed |
| Uninstall | `uninstall-claude --confirm-uninstall`, `uninstall-codex --confirm-uninstall`, `native_collaboration_runtime.py uninstall --confirm` | Removes managed host entries and runtime build while preserving `mailbox/` and `data/` history |
| State root override | `AGENT_RELAY_HOME` (absolute; relative exits 2) | Relocates runtime, mailbox, and backups for every entry point; `scripts/validate.sh` seals tests in a throwaway directory |
| Bridge source | Built from `plugins/agent-relay/bridge/` verified file by file against `bridge/UPSTREAM.sha256` | `upgrade --confirm` backs up, builds beside old runtime, swaps `mailbox/` and `data/`, and keeps `runtime.previous-*` |

## 14. Gap and findings index

Gap items are from [BL §Gap analysis]; findings from [BL §Findings for the interface document and hardening].

| Item | Described in | Owner |
|---|---|---|
| a. Delivery state machine | §5 | `delivery-state-machine` (done) |
| b. Unknown never replayed | §5, §6 | `delivery-state-machine` (done) |
| c. Expiry, never delivered later | §5 (D2) | `delivery-state-machine` (done) |
| d. Persist before submit | §6 | `durable-ordering` (done) |
| e. Ordering, independence, cap | §6 | `durable-ordering` (done) |
| f. Retry key, reply de-duplication | §3, §6 | `idempotency` (done) |
| g. Only recipient replies; sender identity | §3, §7 | `identity-check` (done) |
| h. doctor, whoami, status/wait by id | §2.3 | `ops-commands` (done) |
| i. Body from file | §2.1, §2.3 | `ops-commands` (done) |
| j. State root override | §13 | `test-isolation` (done) |
| k. Backup before host writes; complete uninstall | §2.3, §13 | `safe-uninstall` (done) |
| Finding 1. Guardian auto-review not detected | §2.1, §8 | `identity-check` (done) |
| Finding 2. `--expires-at` integer only | §10 | `ops-commands` (done) |
| Finding 3. Held create leaves a named envelope | §10 | `delegation-fixes` (agent-relay; after translation, before hardening) |
| Finding 4. Claude round two `target-busy` while idle | §10 | `delegation-fixes` (agent-relay; after translation, before hardening) |
| Round 1 finding 7. Claude target in a git worktree not found after create | §10 | `delegation-fixes` |
| Finding 5. Wake job stays `read` after acknowledgement | §5 | `delivery-state-machine` (done) |
| Finding 6. Background sessions hang on prompts | §4, §10 | `ops-commands` (done) |
| Finding 7. Codex manual approval prompts every call | §4, §8 | `packaging` (documented in the agent-relay README) |
