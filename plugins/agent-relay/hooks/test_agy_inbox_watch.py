#!/usr/bin/env python3
"""Tests for the Antigravity (AGY) read-only mailbox watcher."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agy_inbox_watch
from node_select import NodeSelectError, select_node

SCRIPT = Path(__file__).resolve().parent / "agy_inbox_watch.py"
BRIDGE_STORE_JS = Path(__file__).resolve().parents[1] / "bridge" / "dist" / "bridge-store.js"


def create_schema9_mailbox(database: Path, *, truncate_wal: bool = True) -> None:
    database.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with contextlib.closing(sqlite3.connect(database)) as conn:
        conn.executescript(
            """
            PRAGMA journal_mode = WAL;
            PRAGMA user_version = 9;
            CREATE TABLE agents (
                name TEXT PRIMARY KEY,
                capabilities TEXT NOT NULL,
                registered_at TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                retired_at TEXT,
                retired_by TEXT,
                retire_note TEXT,
                host_app TEXT,
                host_session TEXT
            );
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_agent TEXT NOT NULL,
                to_agent TEXT NOT NULL,
                body TEXT NOT NULL,
                thread_id TEXT,
                idempotency_key TEXT,
                created_at TEXT NOT NULL,
                delivery_state TEXT,
                delivery_changed_at INTEGER,
                read_at INTEGER,
                expires_at INTEGER,
                reply_to INTEGER,
                expects_reply INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE acknowledgements (
                message_id INTEGER NOT NULL,
                agent TEXT NOT NULL,
                acked_at TEXT NOT NULL,
                PRIMARY KEY (message_id, agent)
            );
            """
        )
        if truncate_wal:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    if truncate_wal:
        for suffix in ("-wal", "-shm"):
            Path(str(database) + suffix).unlink(missing_ok=True)
    database.chmod(0o600)


class AgyInboxWatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ar-agy-watch-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.runtime_root = self.base / "agent-relay" / "runtime"
        self.database = self.runtime_root / "mailbox" / "bridge.sqlite"

    def test_script_is_executable(self):
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(os.access(SCRIPT, os.X_OK), "agy_inbox_watch.py must have +x permission")

    def test_rejects_missing_unsafe_permissions_symlink_and_newer_schema(self):
        # 1. Missing database
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_inbox_watch.main(
                ["--agent", "agy-a", "--root", str(self.runtime_root), "--timeout", "0"]
            )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("absent", stderr.getvalue())

        # 2. Unsafe permissions (0644)
        create_schema9_mailbox(self.database)
        self.database.chmod(0o644)
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_inbox_watch.main(
                ["--agent", "agy-a", "--root", str(self.runtime_root), "--timeout", "0"]
            )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("0600", stderr.getvalue())

        # 3. Symlink database
        real_db = self.base / "real.sqlite"
        create_schema9_mailbox(real_db)
        self.database.unlink()
        self.database.symlink_to(real_db)
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_inbox_watch.main(
                ["--agent", "agy-a", "--root", str(self.runtime_root), "--timeout", "0"]
            )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("0600 regular file", stderr.getvalue())

        # 4. Newer schema version (99)
        self.database.unlink()
        create_schema9_mailbox(self.database)
        with contextlib.closing(sqlite3.connect(self.database)) as conn:
            conn.execute("PRAGMA user_version = 99")
            conn.commit()
        self.database.chmod(0o600)
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_inbox_watch.main(
                ["--agent", "agy-a", "--root", str(self.runtime_root), "--timeout", "0"]
            )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("schema 99", stderr.getvalue())

        # 5. Corrupt non-SQLite database file
        self.database.write_bytes(b"not a sqlite database")
        self.database.chmod(0o600)
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_inbox_watch.main(
                ["--agent", "agy-a", "--root", str(self.runtime_root), "--timeout", "0"]
            )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("mailbox read failed", stderr.getvalue())

    def test_reads_closed_wal_mailbox_without_leaving_side_files(self):
        create_schema9_mailbox(self.database, truncate_wal=True)
        hit = agy_inbox_watch.check_once(self.database, "agy-a", now_ms=1_000_000)
        self.assertIsNone(hit)
        side_files = [p.name for p in self.database.parent.iterdir() if p.name != self.database.name]
        self.assertEqual(side_files, [])

    def test_direct_ack_and_expiry_rules(self):
        create_schema9_mailbox(self.database)
        now_ms = 2_000_000
        with contextlib.closing(sqlite3.connect(self.database)) as conn:
            conn.execute(
                "INSERT INTO agents (name, capabilities, registered_at, last_seen) VALUES (?, '[]', ?, ?)",
                ("agy-a", "2026-12-14T10:00:00.000Z", "2026-12-14T10:00:00.000Z"),
            )
            # #1: already acked -> skip
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, created_at, delivery_state, expires_at) "
                "VALUES (1, 'codex-1', 'agy-a', 'secret1', '2026-12-14T10:01:00.000Z', 'accepted', ?)",
                (now_ms + 60_000,),
            )
            conn.execute(
                "INSERT INTO acknowledgements (message_id, agent, acked_at) VALUES (1, 'agy-a', '2026-12-14T10:01:05.000Z')"
            )
            # #2: delivery_state = expired -> skip
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, created_at, delivery_state, expires_at) "
                "VALUES (2, 'codex-1', 'agy-a', 'secret2', '2026-12-14T10:02:00.000Z', 'expired', ?)",
                (now_ms + 60_000,),
            )
            # #3: unswept zombie (queued, expires_at <= now_ms) -> skip
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, created_at, delivery_state, expires_at) "
                "VALUES (3, 'codex-1', 'agy-a', 'secret3', '2026-12-14T10:03:00.000Z', 'queued', ?)",
                (now_ms,),
            )
            # #4: valid unread -> hit
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, thread_id, created_at, delivery_state, expires_at) "
                "VALUES (4, 'claude-1', 'agy-a', 'do not leak body', 't-42', '2026-12-14T10:04:00.000Z', 'queued', ?)",
                (now_ms + 60_000,),
            )
            conn.commit()
        self.database.chmod(0o600)

        hit = agy_inbox_watch.check_once(self.database, "agy-a", now_ms=now_ms)
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit["event"], "message")
        self.assertEqual(hit["id"], 4)
        self.assertEqual(hit["fromAgent"], "claude-1")
        self.assertEqual(hit["toAgent"], "agy-a")
        self.assertEqual(hit["threadId"], "t-42")
        self.assertNotIn("body", hit)

    def test_broadcast_after_id_and_thread_filters(self):
        create_schema9_mailbox(self.database)
        with contextlib.closing(sqlite3.connect(self.database)) as conn:
            conn.execute(
                "INSERT INTO agents (name, capabilities, registered_at, last_seen) VALUES (?, '[]', ?, ?)",
                ("agy-a", "2026-12-14T10:00:00.000Z", "2026-12-14T10:00:00.000Z"),
            )
            # #1: broadcast before registered_at -> skip
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, created_at) "
                "VALUES (1, 'claude-1', '*', 'old', '2026-12-14T09:59:59.000Z')"
            )
            # #2: self broadcast after registered_at -> skip
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, created_at) "
                "VALUES (2, 'agy-a', '*', 'mine', '2026-12-14T10:01:00.000Z')"
            )
            # #3: valid broadcast in thread t1 -> hit
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, thread_id, created_at) "
                "VALUES (3, 'codex-1', '*', 'hi all', 't1', '2026-12-14T10:02:00.000Z')"
            )
            # #4: valid direct in thread t2 -> hit when after_id=3 or thread='t2'
            conn.execute(
                "INSERT INTO messages (id, from_agent, to_agent, body, thread_id, created_at) "
                "VALUES (4, 'codex-1', 'agy-a', 'hi direct', 't2', '2026-12-14T10:03:00.000Z')"
            )
            conn.commit()
        self.database.chmod(0o600)

        first = agy_inbox_watch.check_once(self.database, "agy-a")
        self.assertIsNotNone(first)
        assert first is not None
        self.assertEqual((first["id"], first["toAgent"]), (3, "*"))

        after = agy_inbox_watch.check_once(self.database, "agy-a", after_id=3)
        self.assertIsNotNone(after)
        assert after is not None
        self.assertEqual(after["id"], 4)

        threaded = agy_inbox_watch.check_once(self.database, "agy-a", thread_id="t2")
        self.assertIsNotNone(threaded)
        assert threaded is not None
        self.assertEqual(threaded["id"], 4)

    def test_watch_wakes_on_delayed_write_and_times_out_cleanly(self):
        create_schema9_mailbox(self.database)

        # Timeout path
        ticks = iter([0.0, 0.25, 0.5])
        slept: list[float] = []
        timeout_res = agy_inbox_watch.watch(
            self.database,
            "agy-a",
            timeout_seconds=0.4,
            interval_seconds=0.2,
            monotonic_fn=lambda: next(ticks, 1.0),
            sleep_fn=slept.append,
        )
        self.assertEqual(timeout_res["event"], "timeout")
        self.assertEqual(timeout_res["agent"], "agy-a")
        self.assertEqual(timeout_res["timeoutSeconds"], 0.4)
        self.assertTrue(slept)

        # Background delayed write path
        def writer():
            time.sleep(0.12)
            with contextlib.closing(sqlite3.connect(self.database)) as conn:
                conn.execute(
                    "INSERT INTO messages (from_agent, to_agent, body, created_at) "
                    "VALUES ('claude-1', 'agy-a', 'wake up', '2026-12-14T10:05:00.000Z')"
                )
                conn.commit()

        t = threading.Thread(target=writer, daemon=True)
        t.start()
        wake_res = agy_inbox_watch.watch(
            self.database,
            "agy-a",
            timeout_seconds=5.0,
            interval_seconds=0.05,
        )
        t.join(timeout=2.0)
        self.assertEqual(wake_res["event"], "message")
        self.assertEqual(wake_res["fromAgent"], "claude-1")

    def test_env_timeout_override_and_invalid_bounds(self):
        create_schema9_mailbox(self.database)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_inbox_watch.main(
                ["--agent", "agy-a", "--root", str(self.runtime_root)],
                env={"AGENT_RELAY_AGY_WATCH_TIMEOUT": "0"},
            )
        self.assertEqual(code, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue().strip())
        self.assertEqual(payload["event"], "timeout")
        self.assertEqual(payload["timeoutSeconds"], 0.0)

        for bad_args in (
            ["--agent", "   ", "--root", str(self.runtime_root)],
            ["--agent", "agy-a", "--root", str(self.runtime_root), "--timeout", "7201"],
            ["--agent", "agy-a", "--root", str(self.runtime_root), "--interval", "0.01"],
            ["--agent", "agy-a", "--root", str(self.runtime_root), "--after-id", "-1"],
        ):
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = agy_inbox_watch.main(bad_args, env={})
            self.assertEqual(code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertTrue(stderr.getvalue().strip())

    def test_cross_language_contract_with_real_bridge_store(self):
        if not BRIDGE_STORE_JS.is_file():
            self.skipTest(f"bridge build absent at {BRIDGE_STORE_JS}")
        try:
            node = select_node()
        except NodeSelectError as error:
            self.skipTest(f"Node >= 22.5 unavailable: {error.detail}")

        js_script = """
import { BridgeStore } from %s;
const dbPath = process.argv[1];
const store = new BridgeStore(dbPath);
store.register("sender-1");
// Pre-registration broadcast must be ignored by agy-target
store.send({ fromAgent: "sender-1", toAgent: "*", body: "before-reg" });
await new Promise((r) => setTimeout(r, 15));
store.register("agy-target");
// Self broadcast must be ignored
store.send({ fromAgent: "agy-target", toAgent: "*", body: "self-bcast" });
// Acked direct message must be ignored
const mAck = store.send({ fromAgent: "sender-1", toAgent: "agy-target", body: "acked-msg" });
store.ack("agy-target", [mAck.id]);
// Post-registration broadcast -> expected first unread hit
const mBcast = store.send({ fromAgent: "sender-1", toAgent: "*", body: "post-reg-bcast" });
// Subsequent direct message -> expected after mBcast.id
const mDirect = store.send({ fromAgent: "sender-1", toAgent: "agy-target", body: "direct-msg", threadId: "th-9" });
store.close();
console.log(JSON.stringify({ bcastId: mBcast.id, directId: mDirect.id }));
""" % json.dumps(BRIDGE_STORE_JS.as_uri())

        run = subprocess.run(
            [str(node.path), "--input-type=module", "-e", js_script, str(self.database)],
            capture_output=True,
            text=True,
            check=False,
        )
        if run.returncode != 0:
            self.fail(f"BridgeStore setup failed: {run.stderr}")
        ids = json.loads(run.stdout.strip())

        first = agy_inbox_watch.check_once(self.database, "agy-target")
        self.assertIsNotNone(first)
        assert first is not None
        self.assertEqual(first["id"], ids["bcastId"])
        self.assertEqual(first["toAgent"], "*")

        second = agy_inbox_watch.check_once(self.database, "agy-target", after_id=ids["bcastId"])
        self.assertIsNotNone(second)
        assert second is not None
        self.assertEqual(second["id"], ids["directId"])
        self.assertEqual(second["threadId"], "th-9")

    def test_schema10_mailbox_remains_readable(self):
        create_schema9_mailbox(self.database, truncate_wal=True)
        with contextlib.closing(sqlite3.connect(self.database)) as conn:
            conn.executescript(
                """
                PRAGMA user_version = 10;
                CREATE TABLE memos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    priority TEXT NOT NULL DEFAULT 'normal',
                    source_msg_id INTEGER,
                    from_session TEXT,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                INSERT INTO messages (from_agent, to_agent, body, created_at)
                VALUES ('peer-a', 'agy-a', 'hello v10', '2026-12-15T00:00:00Z');
                """
            )
            conn.commit()
        self.database.chmod(0o600)
        hit = agy_inbox_watch.check_once(self.database, "agy-a", now_ms=1_000_000)
        self.assertIsNotNone(hit)
        assert hit is not None
        self.assertEqual(hit["fromAgent"], "peer-a")


if __name__ == "__main__":
    unittest.main()
