import { readFileSync } from "node:fs";
import { basename } from "node:path";

import { readBodyFile } from "./body-file.js";
import { BridgeStore } from "./bridge-store.js";
import { CLAUDE_AWAITING_RECEIPT, claudeSessions } from "./claude-wake.js";
import { parseCliCommand, type ParsedCliCommand } from "./cli-logic.js";
import { readInbox } from "./inbox-read.js";
import { retireAgent } from "./lifecycle.js";
import { memoAdd, memoClose, memoFromMsg, memoList, memoNote, type MemoRecord } from "./memos.js";
import { sendMessage } from "./send.js";
import { VERSION } from "./version.js";
import { agentsView, hostPresence, outboxView, sessionsView } from "./views.js";
import { WakeDispatcher } from "./wake-dispatcher.js";

// agent-relay legacy-cli-cleanup D95: only `retire` (run by native_collaboration_retire.py) and `help` remain; the
// Python runtime installs, upgrades, checks and uninstalls.
const USAGE = `Usage:
  agent-relay-bridge <command> [options]

Commands:
  retire <agent> [--note TEXT] [--keep-backlog]
                                  Retire a finished agent and close its unhandled messages
                                  (needs BRIDGE_DB_PATH; run by native_collaboration_retire.py)
  agents                          Print bridge_agents' result (read-only)
  outbox <agent>                  Print bridge_outbox's result for <agent> (read-only)
  sessions                        Print bridge_sessions' result (read-only)
  send --from <script identity> --to <agent> [--body-file PATH]
       [--expects-reply] [--reply-to ID] [--thread ID] [--also-answers IDS] [--withdraws IDS]
       [--idempotency-key KEY] [--wake | --no-wake]
                                  Send as a script identity; the body comes from --body-file or stdin
  register-script-identity <name> [--confirm]
                                  Record <name> as a script identity (only with --confirm)
  inbox <script identity> [--from-agent NAME] [--thread ID] [--after-id ID] [--include-acknowledged]
       [--include-expired] [--limit N] [--max-chars N] [--max-body-chars N] [--message-id ID [--body-offset N]]
                                  Print bridge_inbox's result for a script identity; records the read
  ack <script identity> --ids IDS  Acknowledge messages for a script identity (bridge_ack's result)
  memo add <title> [--project P] [--high] [--from-session S] [--note TEXT] [--json]
  memo list [--project P] [--all-projects] [--all | --done] [--limit N] [--json]
  memo note <id> <text> [--json]
  memo close <id> [--note TEXT] [--json]
  memo from-msg <msg_id> [--title T] [--project P] [--high] [--json]
                                  Manage local per-project memos linked optionally to messages
  help                            Show this help
  --version                       Print the agent-relay release this runtime was built from

Script commands read BRIDGE_DB_PATH; run them through ~/.agent-relay/bin/agent-relay.

Install, upgrade, check and uninstall with agent-relay's native_collaboration_runtime.py.
`;

// agent-relay retire-cli-guard D111: retire opens only the mailbox it is given, never the upstream default database.
const NO_MAILBOX = "retire needs BRIDGE_DB_PATH (the agent-relay mailbox); retire an identity with "
  + "native_collaboration_retire.py --name <agent> --confirm-retire";

function retire(parsed: ParsedCliCommand): number {
  const dbPath = process.env.BRIDGE_DB_PATH?.trim();
  if (!dbPath) {
    console.error(NO_MAILBOX);
    return 2;
  }
  const store = new BridgeStore(dbPath);
  try {
    const result = retireAgent(store, parsed.target as string, {
      by: "operator",
      note: parsed.note ?? undefined,
      closeBacklog: !parsed.keepBacklog,
    });
    console.log(`✓ Retired ${result.agent.name}${result.unbound ? " and removed its ping binding" : ""}`);
    console.log(`  Closed ${result.closed} unhandled message(s)${result.notified.length ? `; notified ${result.notified.join(", ")}` : ""}`);
    return 0;
  } catch (error) {
    console.error(`✗ ${error instanceof Error ? error.message : String(error)}`);
    return 1;
  } finally {
    store.close();
  }
}

// agent-relay script-access D242: a script gets one sentence on stderr and a non-zero exit, never a stack.
function fail(error: unknown, code = 1): number {
  console.error((error instanceof Error ? error.message : String(error)).split("\n")[0]);
  return code;
}

function mailboxPath(): string | null {
  const dbPath = process.env.BRIDGE_DB_PATH?.trim();
  return dbPath ? dbPath : null;
}

const NO_SCRIPT_MAILBOX = "BRIDGE_DB_PATH is not set; run script commands through ~/.agent-relay/bin/agent-relay.";

async function read(parsed: ParsedCliCommand): Promise<number> {
  const dbPath = mailboxPath();
  if (!dbPath) return fail(NO_SCRIPT_MAILBOX, 2);
  let store: BridgeStore;
  try {
    store = new BridgeStore(dbPath, { readOnly: true });
  } catch (error) {
    return fail(error);
  }
  try {
    let result: unknown;
    if (parsed.command === "agents") result = await agentsView(store, {});
    else if (parsed.command === "outbox") result = await outboxView(store, { agent: parsed.target as string });
    else {
      const scripts = store.agents().filter((agent) => agent.host?.app === "script" && !agent.retiredAt);
      result = sessionsView(await claudeSessions(), {
        mailboxPath: dbPath, thisSession: null, codexSessionId: null, channelMode: "off",
        whoami: { host: null, sessionName: null, project: null,
          identities: scripts.map((agent) => ({ name: agent.name, provenHere: true, recordedHost: agent.host, wake: null })),
          note: "A script is not a session; it acts only as a script identity (send, inbox, ack)." },
      });
    }
    process.stdout.write(JSON.stringify(result) + "\n");
    return 0;
  } catch (error) {
    return fail(error);
  } finally {
    store.close();
  }
}

function registerScript(parsed: ParsedCliCommand): number {
  const dbPath = mailboxPath();
  if (!dbPath) return fail(NO_SCRIPT_MAILBOX, 2);
  const name = parsed.target as string;
  if (!parsed.confirm) {
    console.log(`Would record "${name}" as a script identity: only the agent-relay CLI (send, inbox, ack) acts as it, no session can, and it ` +
      "is never woken. Run again with --confirm once the user agrees.");
    return 0;
  }
  let store: BridgeStore;
  try {
    store = new BridgeStore(dbPath);
  } catch (error) {
    return fail(error);
  }
  try {
    const agent = store.registerScriptIdentity(name);
    process.stdout.write(JSON.stringify({ registered: agent.name, host: agent.host }) + "\n");
    return 0;
  } catch (error) {
    return fail(error);
  } finally {
    store.close();
  }
}

/**
 * agent-relay script-access D244, script-inbox-ack D273: the CLI acts only as a live script identity. A session's name
 * is refused with who may act as it; identity-check D37 stays as it is for sessions.
 */
function requireScriptIdentity(store: BridgeStore, name: string): void {
  const agent = store.getAgent(name);
  if (agent?.retiredAt) throw new Error(`"${name}" was retired at ${agent.retiredAt}; the CLI acts only as a live script identity.`);
  if (agent && agent.host?.app !== "script") {
    throw new Error(`"${name}" is a session identity: only its own session reads its inbox as itself and acknowledges ` +
      "its messages (bridge_inbox, bridge_ack). The agent-relay CLI acts only as a script identity.");
  }
  if (!agent) throw new Error(`"${name}" is not a script identity; register one with register-script-identity <name> --confirm.`);
}

/** script-inbox-ack D271: the rest of a long body, as the CLI reads it. */
const cliContinueLine = (agent: string | null, id: number, offset: number) =>
  `agent-relay inbox ${agent} --message-id ${id} --body-offset ${offset}`;

/** script-inbox-ack D271, D272: the script identity's own read and acknowledgement, so the mailbox opens writable. */
function inboxOrAck(parsed: ParsedCliCommand): number {
  const dbPath = mailboxPath();
  if (!dbPath) return fail(NO_SCRIPT_MAILBOX, 2);
  let store: BridgeStore;
  try {
    store = new BridgeStore(dbPath);
  } catch (error) {
    return fail(error);
  }
  try {
    const agent = parsed.target as string;
    requireScriptIdentity(store, agent);
    let result: unknown;
    if (parsed.command === "ack") {
      const acknowledged = store.ack(agent, parsed.ackIds as number[]);
      store.touch(agent);
      result = { acknowledged, remainingUnread: store.countUnread(agent) };
    } else {
      const options = parsed.inbox;
      const given = <T>(value: T | null): T | undefined => value ?? undefined;
      result = readInbox(store, {
        agent, fromAgent: given(options.fromAgent), threadId: given(options.threadId), afterId: given(options.afterId),
        includeAcknowledged: options.includeAcknowledged, includeExpired: options.includeExpired,
        limit: given(options.limit), maxChars: given(options.maxChars), maxBodyChars: given(options.maxBodyChars),
        messageId: given(options.messageId), bodyOffset: given(options.bodyOffset),
      }, { recorded: true, continueLine: cliContinueLine });
    }
    process.stdout.write(JSON.stringify(result) + "\n");
    return 0;
  } catch (error) {
    return fail(error);
  } finally {
    store.close();
  }
}

/** A Claude receipt that arrives after the adapter's first wait is still recorded before the CLI exits. */
async function settle(store: BridgeStore, messageId: number, limitMs = 5000): Promise<void> {
  const deadline = Date.now() + limitMs;
  while (Date.now() < deadline) {
    const wake = store.wakes.forMessage(messageId);
    if (!wake || wake.detail !== CLAUDE_AWAITING_RECEIPT) return;
    await new Promise((resolve) => setTimeout(resolve, 200));
  }
}

async function send(parsed: ParsedCliCommand): Promise<number> {
  const dbPath = mailboxPath();
  if (!dbPath) return fail(NO_SCRIPT_MAILBOX, 2);
  const options = parsed.send;
  let body: string;
  try {
    if (options.bodyFile) body = readBodyFile(options.bodyFile);
    else if (process.stdin.isTTY) throw new Error("send reads the body from --body-file or stdin; stdin is a terminal");
    else body = readFileSync(0, "utf8");
    if (!body) throw new Error("The body is empty.");
  } catch (error) {
    return fail(error, 2);
  }
  let store: BridgeStore;
  try {
    store = new BridgeStore(dbPath);
  } catch (error) {
    return fail(error);
  }
  const dispatcher = new WakeDispatcher(store);
  try {
    requireScriptIdentity(store, options.from as string);
    const result = await sendMessage(store, {
      from: options.from as string, to: options.to as string, body,
      threadId: options.threadId ?? undefined, idempotencyKey: options.idempotencyKey ?? undefined,
      replyTo: options.replyTo ?? undefined, expectsReply: options.expectsReply,
      alsoAnswers: options.alsoAnswers ?? undefined, withdraws: options.withdraws ?? undefined, wake: options.wake,
    }, { dbPath, presenceOf: hostPresence, flush: () => dispatcher.flush() });
    // agent-relay delivery-robustness D261: the message is stored; reading its wake again must not turn that into a failure.
    let wake = result.wake;
    try {
      await settle(store, result.id);
      wake = store.wakes.forMessage(result.id);
    } catch { /* keep the wake sendMessage read */ }
    process.stdout.write(JSON.stringify({ ...result, wake }) + "\n");
    return 0;
  } catch (error) {
    return fail(error);
  } finally {
    await dispatcher.close();
    store.close();
  }
}

function defaultMemoProject(): string {
  const name = basename(process.cwd()).trim();
  return name && name !== "/" ? name : "default";
}

function formatMemoLine(record: MemoRecord): string {
  const tag = record.priority === "high" ? "high" : record.status;
  const source = record.sourceMsgId !== null ? ` msg#${record.sourceMsgId}` : "";
  return `#${record.id} [${record.status}:${tag}] (${record.project})${source} ${record.title}`;
}

function memo(parsed: ParsedCliCommand): number {
  const dbPath = mailboxPath();
  if (!dbPath) return fail(NO_SCRIPT_MAILBOX, 2);
  const options = parsed.memo;
  const isRead = options.action === "list";
  let store: BridgeStore;
  try {
    store = isRead ? new BridgeStore(dbPath, { readOnly: true }) : new BridgeStore(dbPath);
  } catch (error) {
    return fail(error);
  }
  try {
    const project = options.project ?? defaultMemoProject();
    if (options.action === "list") {
      const status = options.all ? "all" : options.done ? "done" : "open";
      const rows = memoList(store.database, {
        project: options.allProjects ? null : project,
        status,
        limit: options.limit ?? undefined,
      });
      if (options.json) {
        process.stdout.write(JSON.stringify({ memos: rows }) + "\n");
      } else if (rows.length === 0) {
        process.stdout.write(`No ${status} memos.\n`);
      } else {
        process.stdout.write(rows.map(formatMemoLine).join("\n") + "\n");
      }
      return 0;
    }
    if (options.action === "add") {
      const created = memoAdd(store.database, {
        project,
        title: options.text as string,
        priority: options.high ? "high" : "normal",
        fromSession: options.fromSession,
        note: parsed.note,
      });
      process.stdout.write((options.json ? JSON.stringify(created) : formatMemoLine(created)) + "\n");
      return 0;
    }
    if (options.action === "note") {
      const updated = memoNote(store.database, options.id as number, options.text as string);
      process.stdout.write((options.json ? JSON.stringify(updated) : formatMemoLine(updated)) + "\n");
      return 0;
    }
    if (options.action === "close") {
      const closed = memoClose(store.database, options.id as number, parsed.note);
      if (options.json) {
        process.stdout.write(JSON.stringify(closed) + "\n");
      } else {
        const suffix = closed.sourceMsgId !== null ? ` (source message #${closed.sourceMsgId})` : "";
        process.stdout.write(`${formatMemoLine(closed)}${suffix}\n`);
      }
      return 0;
    }
    const result = memoFromMsg(store.database, options.id as number, {
      project,
      title: options.title,
      priority: options.high ? "high" : "normal",
    });
    if (options.json) {
      process.stdout.write(JSON.stringify(result) + "\n");
    } else {
      const suffix = result.duplicate ? " (existing)" : "";
      process.stdout.write(`${formatMemoLine(result.memo)}${suffix}\n`);
    }
    return 0;
  } catch (error) {
    return fail(error);
  } finally {
    store.close();
  }
}

function help(): number {
  console.log(`agent-relay-bridge ${VERSION}\n\n${USAGE}`);
  return 0;
}

function main(): void {
  let parsed: ParsedCliCommand;
  try {
    parsed = parseCliCommand(process.argv.slice(2));
  } catch (error) {
    console.error(`${error instanceof Error ? error.message : String(error)}\n\n${USAGE}`);
    process.exitCode = 2;
    return;
  }
  switch (parsed.command) {
    case "retire": process.exitCode = retire(parsed); return;
    case "version": console.log(VERSION); process.exitCode = 0; return;
    case "agents": case "outbox": case "sessions": void read(parsed).then((code) => { process.exitCode = code; }); return;
    case "send": void send(parsed).then((code) => { process.exitCode = code; }); return;
    case "register-script-identity": process.exitCode = registerScript(parsed); return;
    case "inbox": case "ack": process.exitCode = inboxOrAck(parsed); return;
    case "memo": process.exitCode = memo(parsed); return;
    default: process.exitCode = help();
  }
}

main();
