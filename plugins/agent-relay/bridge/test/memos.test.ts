import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { BridgeStore } from "../src/bridge-store.js";
import { parseCliCommand } from "../src/cli-logic.js";
import { memoAdd, memoClose, memoFromMsg, memoList, memoNote } from "../src/memos.js";
import { SCHEMA_VERSION, schemaVersion } from "../src/schema.js";

const projectRoot = dirname(dirname(fileURLToPath(import.meta.url)));

function cli(args: string[], dbPath: string, cwd = projectRoot) {
  const home = dirname(dbPath);
  return spawnSync(process.execPath, ["--import", "tsx", "src/cli.ts", ...args], {
    cwd,
    env: { PATH: process.env.PATH ?? "", HOME: home, BRIDGE_DB_PATH: dbPath, XDG_DATA_HOME: join(home, "data") },
    encoding: "utf8",
  });
}

test("schema 10 migrates cleanly from v9 with backup and creates memos table", () => {
  const dir = mkdtempSync(join(tmpdir(), "bridge-v9-v10-"));
  const dbPath = join(dir, "bridge.sqlite");
  const backupDir = join(dir, "backups");
  const v9 = new BridgeStore(dbPath, { backupDir });
  v9.register("sender-a");
  v9.register("worker-b");
  const msg = v9.send({ fromAgent: "sender-a", toAgent: "worker-b", body: "Need API field sync" });
  v9.close();

  const raw = new DatabaseSync(dbPath);
  raw.exec("DROP TABLE memos");
  raw.exec("PRAGMA user_version = 9");
  raw.close();

  const migrated = new BridgeStore(dbPath, { backupDir });
  assert.deepEqual(migrated.migration, { from: 9, to: SCHEMA_VERSION, newer: false });
  assert.equal(schemaVersion(migrated.database), 10);
  assert.equal(readdirSync(backupDir).length, 1);
  assert.equal(migrated.inbox("worker-b")[0]?.id, msg.id);

  const created = memoAdd(migrated.database, { project: "agent-relay", title: "Follow up on v10" });
  assert.equal(created.status, "open");
  assert.equal(created.priority, "normal");
  migrated.close();
});

test("memos CRUD, priority ordering, and from-msg idempotency", () => {
  const store = new BridgeStore(":memory:");
  store.register("proj-a");
  store.register("proj-b");
  const msg = store.send({
    fromAgent: "proj-a",
    toAgent: "proj-b",
    body: "   \n  Fix auth header mismatch on v2 endpoint  \nAdditional details below.",
  });

  const low = memoAdd(store.database, { project: "proj-b", title: "Normal item", note: "Initial check" });
  assert.match(low.notes, /\] Initial check$/);

  const fromMsg = memoFromMsg(store.database, msg.id, { project: "proj-b", priority: "high" });
  assert.equal(fromMsg.duplicate, false);
  assert.equal(fromMsg.memo.title, "Fix auth header mismatch on v2 endpoint");
  assert.equal(fromMsg.memo.priority, "high");
  assert.equal(fromMsg.memo.sourceMsgId, msg.id);
  assert.equal(fromMsg.memo.fromSession, "proj-a");

  const dup = memoFromMsg(store.database, msg.id, { project: "proj-b" });
  assert.equal(dup.duplicate, true);
  assert.equal(dup.memo.id, fromMsg.memo.id);

  const openList = memoList(store.database, { project: "proj-b" });
  assert.deepEqual(
    openList.map((m) => [m.id, m.priority]),
    [
      [fromMsg.memo.id, "high"],
      [low.id, "normal"],
    ],
  );

  const noted = memoNote(store.database, fromMsg.memo.id, "Reproduced locally");
  assert.match(noted.notes, /\] Reproduced locally$/);

  const closed = memoClose(store.database, fromMsg.memo.id, "Patched in commit abc");
  assert.equal(closed.status, "done");
  assert.match(closed.notes, /Reproduced locally\n\[.*\] Patched in commit abc$/);

  assert.deepEqual(
    memoList(store.database, { project: "proj-b", status: "open" }).map((m) => m.id),
    [low.id],
  );
  assert.deepEqual(
    memoList(store.database, { project: "proj-b", status: "done" }).map((m) => m.id),
    [fromMsg.memo.id],
  );
  assert.deepEqual(
    memoList(store.database, { project: "proj-b", status: "all" }).map((m) => m.id),
    [fromMsg.memo.id, low.id],
  );
  store.close();
});

test("memos rejects invalid inputs cleanly", () => {
  const store = new BridgeStore(":memory:");
  assert.throws(() => memoAdd(store.database, { project: "   ", title: "Valid" }), /project cannot be empty/);
  assert.throws(() => memoAdd(store.database, { project: "p", title: "   " }), /title cannot be empty/);
  assert.throws(() => memoNote(store.database, 999, "hello"), /Memo #999 does not exist/);
  assert.throws(() => memoNote(store.database, 0, "hello"), /positive whole number/);
  assert.throws(() => memoClose(store.database, 999), /Memo #999 does not exist/);
  assert.throws(() => memoFromMsg(store.database, 999, { project: "p" }), /Message #999 does not exist/);
  assert.throws(() => memoList(store.database, { limit: 0 }), /1 to 200/);
  assert.throws(() => memoList(store.database, { limit: 201 }), /1 to 200/);
  store.close();
});

test("parseCliCommand validates memo flags and refuses memo flags on other commands", () => {
  const add = parseCliCommand(["memo", "add", "Sync schema", "--project", "app-a", "--high", "--note", "first", "--json"]);
  assert.equal(add.command, "memo");
  assert.equal(add.memo.action, "add");
  assert.equal(add.memo.text, "Sync schema");
  assert.equal(add.memo.project, "app-a");
  assert.equal(add.memo.high, true);
  assert.equal(add.note, "first");
  assert.equal(add.memo.json, true);

  assert.throws(() => parseCliCommand(["memo"]), /needs an action/);
  assert.throws(() => parseCliCommand(["memo", "bogus"]), /Unknown memo action/);
  assert.throws(() => parseCliCommand(["memo", "add"]), /needs a title/);
  assert.throws(() => parseCliCommand(["memo", "note", "1"]), /needs note text/);
  assert.throws(() => parseCliCommand(["memo", "note", "abc", "x"]), /positive whole number/);
  assert.throws(() => parseCliCommand(["memo", "list", "--all", "--done"]), /Cannot combine --all and --done/);
  assert.throws(() => parseCliCommand(["memo", "list", "--project", "a", "--all-projects"]), /Cannot combine --project and --all-projects/);
  assert.throws(() => parseCliCommand(["retire", "worker", "--json"]), /Unknown option: --json/);
});

test("CLI memo add/list/note/close/from-msg end-to-end with --json and BRIDGE_DB_PATH guard", () => {
  const dir = mkdtempSync(join(tmpdir(), "agent-relay-memo-cli-"));
  const dbPath = join(dir, "bridge.sqlite");

  const missingEnv = spawnSync(process.execPath, ["--import", "tsx", "src/cli.ts", "memo", "list"], {
    cwd: projectRoot,
    env: { PATH: process.env.PATH ?? "", HOME: dir },
    encoding: "utf8",
  });
  assert.equal(missingEnv.status, 2);

  const store = new BridgeStore(dbPath);
  store.register("alpha");
  store.register("beta");
  const msg = store.send({ fromAgent: "alpha", toAgent: "beta", body: "Check breaking DTO rename" });
  store.close();

  const added = cli(["memo", "add", "Review memo CLI", "--project", "demo", "--note", "seeded", "--json"], dbPath);
  assert.equal(added.status, 0, added.stderr);
  const created = JSON.parse(added.stdout) as { id: number; project: string; status: string };
  assert.equal(created.project, "demo");
  assert.equal(created.status, "open");

  const imported = cli(["memo", "from-msg", String(msg.id), "--project", "demo", "--high", "--json"], dbPath);
  assert.equal(imported.status, 0, imported.stderr);
  const fromMsg = JSON.parse(imported.stdout) as { duplicate: boolean; memo: { id: number; priority: string } };
  assert.equal(fromMsg.duplicate, false);
  assert.equal(fromMsg.memo.priority, "high");

  const noted = cli(["memo", "note", String(created.id), "Added tests", "--json"], dbPath);
  assert.equal(noted.status, 0, noted.stderr);
  assert.match(JSON.parse(noted.stdout).notes, /Added tests/);

  const listed = cli(["memo", "list", "--project", "demo", "--json"], dbPath);
  assert.equal(listed.status, 0, listed.stderr);
  const listedRows = JSON.parse(listed.stdout) as { memos: Array<{ id: number }> };
  assert.deepEqual(listedRows.memos.map((m) => m.id), [fromMsg.memo.id, created.id]);

  const closed = cli(["memo", "close", String(fromMsg.memo.id), "--note", "Fixed", "--json"], dbPath);
  assert.equal(closed.status, 0, closed.stderr);
  assert.equal(JSON.parse(closed.stdout).status, "done");

  const plainList = cli(["memo", "list", "--project", "demo"], dbPath);
  assert.equal(plainList.status, 0, plainList.stderr);
  assert.match(plainList.stdout, /^#1 \[open:open\] \(demo\) Review memo CLI\n$/);
});
