# agent-relay Troubleshooting and Known Issues

English | [简体中文](troubleshooting.md)

Run `python3 -B <plugin dir>/hooks/native_collaboration_runtime.py doctor` first whenever something looks wrong; every check prints its next step. Full diagnostics order lives in [runtime notes](../plugins/agent-relay/references/collaboration-runtime.md) ("Troubleshooting order"), and full ops/uninstall steps live in [operations reference](operations.en.md).

## Troubleshooting

**Mailbox tools fail with `Transport closed`**
This session's connection to the mailbox is gone, usually because the runtime was just upgraded or the bridge process was ended; retrying will not help. Codex: quit the ChatGPT app completely with ⌘Q and reopen it. Claude Code: open a new session. Once connected, register the original name again before carrying on.

**A message stays `unknown`**
When a wake's outcome is unclear it is marked `unknown`; the bridge **never resends automatically**, and neither should you. For a Claude recipient that does not hold the ping, Claude Code usually sends no receipt, so the message stays `unknown` until the recipient reads it and it becomes `accepted`; that is normal. To follow it, ask "what happened to that message" or "wait for its reply".

**A send reports an error**
An error from `bridge_send` means the message was not saved. When a step after saving fails (a busy database, for example), it does not report an error: it returns the stored id with a warning "Saved as #id; … Do not send it again." and the wake is retried in the background.

**Pings to a Claude session are held and then expire**
The recipient is in Bypass permissions: Claude Code holds pings for your approval and the desktop app has no place to approve them. See [Authorization and safety](../README.en.md#authorization-and-safety). A session that has just started also holds pings for a few seconds and then releases them; that is not Bypass. The bridge tells the sender only after a hold has lasted 90 seconds; do not resend while a message is held.

**A Codex session shows `not-loaded`**
The ChatGPT app has not opened that task since it started. Open it in ChatGPT and the message arrives; it is not a connection or identity fault. Right after the app starts, while it loads many tasks, a reply slower than 2 seconds also shows `not-loaded` for a moment; the next call corrects it.

**A send or ack is refused because the name is not registered by this session, or is recorded for a Codex task**
After a bridge restart (for Codex also after the ChatGPT app restarts or a long-idle task is reopened), the session registers its original name once again and repeats the step. No takeover is needed.

**A Claude session is not running and messages do not go in**
The Claude desktop app stops the process of an idle session. Messages stay queued and you are notified after five minutes; opening the session delivers them. The sender sees `pendingReason: offline` in `bridge_outbox`.
Two ways out: open that session; or, in another Claude session in the desktop app, say "send `<that session's title>`: show collaboration messages, acknowledge them when handled". The desktop app's cross-session message (`SendMessage`) starts the stopped session again, and it handles its mailbox once it reads it. When the two sessions run in different permission modes, that message may be held for your approval. A mailbox message alone does not wake it, and a Codex session has no such route: open the session.

**A session waits for your approval**
The directory says so. When a Claude session sits on an approval prompt, this Mac shows a notice; when a Codex task (one the ChatGPT app has loaded) sits on an approval card or waits for your answer, the directory reports `waiting-approval` or `waiting-input`, but no notice is shown: handle it in the ChatGPT app.

**A new parameter is refused after an upgrade (`expected boolean`)**
An open session keeps the old tool definitions. Open a new Claude Code session or a new Codex task.

**No notices appear**
On most Macs `osascript` notices are silently dropped. Install `terminal-notifier` and allow it on its first notice; `doctor --test-notification` shows a test notice. See [Notices and delivery details](notifications.en.md).

**Anything else**
Run `doctor` first; it gives a next step for every item. The full troubleshooting order is in [runtime notes](../plugins/agent-relay/references/collaboration-runtime.md), "Troubleshooting order".

## Known issues

Only the ones that still apply; what each release said at the time is in [CHANGELOG.md](../CHANGELOG.md).

- **Messages to a Claude session often stay `unknown`** (0.9.4 acceptance): when the recipient does not hold the ping, Claude Code usually sends no receipt, so it becomes `accepted` only once the recipient reads it. Do not resend.
- **A mailbox message cannot wake a stopped Claude session** (0.9.0): a session the Claude desktop app stopped is not woken by mailbox messages; they stay queued and you are notified after five minutes. Open it, or wake it with a cross-session message from another Claude desktop session (see Troubleshooting above).
- **A Codex task's first mailbox call after the ChatGPT app restarts is refused once** (0.7.1): the bridge cannot tell which Codex task calls it; the session registers its original name again as the refusal says and repeats the call.
- **A task the ChatGPT app has not opened since it restarted reports `not-loaded`** (0.8.3), not a waiting state.
- **Codex waiting states were checked on the real host only for command approvals and questions** (0.8.4): file changes, permission requests and MCP tool questions are covered by unit tests only.
- **Open requests are not closed automatically** (0.8.0): the recipient closes them with `alsoAnswers`, or the sender with `withdraws`; trust `closed` in the result.
- **Antigravity (AGY) supports real-time wake only via opt-in background watching**: other sessions still see `host: null`, `presence.state: "unknown"`, and `wake: null` for an AGY identity in `bridge_agents`, and `bridge_send` still warns that the recipient is not bound for wake (normal when AGY is actively watching — **do not resend**). An AGY session that has not started watching, timed out, or gone idle cannot be cold-woken externally; switch to it and say "resume listening" or "show collaboration messages". See [Host differences](host-differences.md) `H28` (in Chinese).
- **launchd has not been tried on the real host yet** (0.9.0).
