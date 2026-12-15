"""Operator retire keeps unread mail and never touches a real mailbox."""
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from native_collaboration_retire import RetireError, identity_state, main, retire_identity
from native_collaboration_runtime import BRIDGE_COMMIT, ROLLBACK_CAVEAT, newer_mailbox_schema


# 代替 node：记录参数与环境，并按真实 CLI 的方式把该身份标记为 retired。
FAKE_NODE = """#!%s
import json, os, sqlite3, sys
if sys.argv[1:] == ["--version"]:
    print("v24.18.0")
    sys.exit(0)
log = os.path.join(os.path.dirname(os.environ["BRIDGE_DB_PATH"]), "calls.jsonl")
with open(log, "a") as handle:
    handle.write(json.dumps({"argv": sys.argv[1:], "db": os.environ["BRIDGE_DB_PATH"],
                             "data": os.environ["XDG_DATA_HOME"]}) + "\\n")
if sys.argv[2] != "retire" or "--keep-backlog" not in sys.argv:
    sys.exit(7)
with sqlite3.connect(os.environ["BRIDGE_DB_PATH"]) as connection:
    connection.execute("UPDATE agents SET retired_at='now' WHERE name=?", (sys.argv[3],))
""" % sys.executable


class NativeRetireTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="sg-native-retire-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "native"
        self.root.mkdir(mode=0o700)
        for name in ("mailbox", "mailbox/backups", "data"):
            (self.root / name).mkdir(mode=0o700)
        (self.root / "dist").mkdir()
        (self.root / "dist" / "server.js").write_text("server\n")
        (self.root / "manifest.json").write_text(json.dumps({"commit": BRIDGE_COMMIT}))
        self.database = self.root / "mailbox" / "bridge.sqlite"
        with sqlite3.connect(self.database) as connection:
            connection.executescript("""
                PRAGMA user_version=2;
                CREATE TABLE agents (name TEXT PRIMARY KEY, registered_at TEXT, retired_at TEXT);
                CREATE TABLE messages (id INTEGER PRIMARY KEY, from_agent TEXT, to_agent TEXT,
                                       created_at TEXT, body TEXT);
                CREATE TABLE acknowledgements (message_id INTEGER, agent TEXT, acked_at TEXT,
                                               PRIMARY KEY (message_id, agent));
                INSERT INTO agents VALUES ('done', '2026-01-02', NULL);
                INSERT INTO agents VALUES ('busy', '2026-01-02', NULL);
                INSERT INTO agents VALUES ('late', '2026-01-05', NULL);
                INSERT INTO agents VALUES ('old', '2026-01-01', '2026-01-03');
                INSERT INTO messages VALUES (1, 'busy', 'done', '2026-01-03', 'handled');
                INSERT INTO acknowledgements VALUES (1, 'done', '2026-01-04');
                INSERT INTO messages VALUES (2, 'done', 'busy', '2026-01-03', 'unread direct');
                INSERT INTO messages VALUES (3, 'busy', '*', '2026-01-04', 'broadcast');
                INSERT INTO acknowledgements VALUES (3, 'done', '2026-01-04');
            """)
        self.database.chmod(0o600)
        self.node = Path(self.tmp.name) / "node"
        self.node.write_text(FAKE_NODE)
        self.node.chmod(0o755)

    def calls(self):
        log = self.root / "mailbox" / "calls.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def test_identity_state_counts_direct_and_broadcast_deliveries(self):
        self.assertEqual(identity_state(self.database, "done"), {"state": "active", "unacknowledged": 0})
        self.assertEqual(identity_state(self.database, "busy")["unacknowledged"], 1)
        # 'late' 注册于广播之后，不应被计入；已退役和不存在的身份分别报告。
        self.assertEqual(identity_state(self.database, "late")["unacknowledged"], 0)
        self.assertEqual(identity_state(self.database, "old")["state"], "retired")
        self.assertEqual(identity_state(self.database, "nobody"), {"state": "absent"})

    def test_mailbox_schemas_v3_to_v10_are_read_and_an_unknown_newer_one_is_refused(self):
        for version, readable in ((3, True), (4, True), (5, True), (6, True), (7, True), (8, True), (9, True), (10, True), (11, False)):
            with self.subTest(version=version):
                with sqlite3.connect(self.database) as connection:
                    connection.execute(f"PRAGMA user_version = {version}")
                if readable:
                    self.assertEqual(identity_state(self.database, "busy")["unacknowledged"], 1)
                else:
                    # awaiting-reply-view D208: say why and what to do, not a bare "unavailable".
                    with self.assertRaisesRegex(Exception, "schema 11 is newer .*update the agent-relay plugin"):
                        identity_state(self.database, "busy")

    def test_schema_11_is_newer_and_rollback_caveat_names_schema_10(self):
        self.assertIn("schema 11 is newer", newer_mailbox_schema(11) or "")
        self.assertIn("upgraded (schema 10)", ROLLBACK_CAVEAT)
        self.assertIn("hooks and read-only CLI commands read only up to schema 9 (0.11.x/0.12.0), 8 (0.10.x), 7 (0.9.x)", ROLLBACK_CAVEAT)

    def test_retires_a_clear_identity_with_the_backlog_kept(self):
        self.assertEqual(retire_identity(self.root, str(self.node), "done", note="session ended"),
                         {"state": "retired", "name": "done"})
        call = self.calls()[0]
        self.assertEqual(call["argv"][1:], ["retire", "done", "--keep-backlog", "--note",
                                             "session ended"])
        self.assertEqual((call["db"], call["data"]), (str(self.database), str(self.root / "data")))
        self.assertEqual(identity_state(self.database, "done")["state"], "retired")

    def test_refuses_an_identity_with_unread_mail_without_calling_the_cli(self):
        for name, pattern in (("busy", "1 unacknowledged"), ("nobody", "no native identity")):
            with self.subTest(name=name):
                with self.assertRaisesRegex(RetireError, pattern):
                    retire_identity(self.root, str(self.node), name)
        self.assertEqual(self.calls(), [])
        self.assertEqual(identity_state(self.database, "busy")["state"], "active")

    def test_already_retired_identity_is_reported_without_a_second_call(self):
        self.assertEqual(retire_identity(self.root, str(self.node), "old"),
                         {"state": "already-retired", "name": "old"})
        self.assertEqual(self.calls(), [])

    def test_cli_success_is_verified_against_the_mailbox(self):
        self.node.write_text("#!/bin/sh\nexit 0\n")
        with self.assertRaisesRegex(RetireError, "did not retire"):
            retire_identity(self.root, str(self.node), "done")

    def test_command_requires_explicit_confirmation(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit):
            main(["--name", "done", "--root", str(self.root), "--node", str(self.node)])
        self.assertEqual(self.calls(), [])
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--name", "busy", "--root", str(self.root),
                                   "--node", str(self.node), "--confirm-retire"]), 1)
        self.assertEqual(json.loads(output.getvalue())["state"], "refused")
        self.assertIn("1 unacknowledged", output.getvalue())


class DeliveryStateRetireTests(NativeRetireTests):
    """cleanup-gaps D59: retire follows the bridge's unread rule (expired never blocks) and names what blocks."""

    def setUp(self):
        super().setUp()
        with sqlite3.connect(self.database) as connection:
            connection.executescript("""
                PRAGMA user_version=5;
                ALTER TABLE messages ADD COLUMN delivery_state TEXT;
                INSERT INTO agents VALUES ('stale', '2026-01-05', NULL);  -- after broadcast 3
                INSERT INTO messages VALUES (10, 'busy', 'stale', '2026-01-03', 'secret expired body', 'expired');
            """)

    def send(self, to, ids, state):
        with sqlite3.connect(self.database) as connection:
            connection.executemany("INSERT INTO messages VALUES (?, 'busy', ?, '2026-01-03', 'secret body', ?)",
                                   [(i, to, state) for i in ids])

    def test_an_expired_message_does_not_block(self):
        self.assertEqual(identity_state(self.database, "stale")["unacknowledged"], 0)
        self.assertEqual(retire_identity(self.root, str(self.node), "stale"), {"state": "retired", "name": "stale"})

    def test_the_refusal_names_the_blocking_message_and_its_state(self):
        self.send("stale", [11], "accepted")
        with self.assertRaises(RetireError) as caught:
            retire_identity(self.root, str(self.node), "stale")
        self.assertIn("1 unacknowledged", str(caught.exception))
        self.assertIn("11 accepted", str(caught.exception))
        self.assertNotIn("10 ", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))
        self.assertEqual(self.calls(), [])

    def test_at_most_ten_ids_are_listed(self):
        self.send("stale", range(20, 32), "unknown")
        with self.assertRaises(RetireError) as caught:
            retire_identity(self.root, str(self.node), "stale")
        message = str(caught.exception)
        self.assertIn("12 unacknowledged", message)
        self.assertIn("20 unknown", message)
        self.assertIn("29 unknown", message)
        self.assertNotIn("30 unknown", message)
        self.assertIn("and 2 more", message)

    def test_the_command_prints_the_ids_without_bodies(self):
        self.send("stale", [11], "accepted")
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--name", "stale", "--root", str(self.root), "--node", str(self.node),
                                   "--confirm-retire"]), 1)
        self.assertIn("11 accepted", output.getvalue())
        self.assertNotIn("secret", output.getvalue())


if __name__ == "__main__":
    unittest.main()
