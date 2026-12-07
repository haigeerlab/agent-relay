#!/usr/bin/env python3
"""Tests for the Antigravity (AGY) MCP server launcher."""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agy_mcp_server  # noqa: E402
from native_collaboration_runtime import BRIDGE_COMMIT  # noqa: E402
from node_select import NodeSelectError, SelectedNode  # noqa: E402


class AgyMcpServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ar-agy-mcp-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "agent-relay" / "runtime"
        self.node = self.tmp / "node"
        self.node.write_text("#!/bin/sh\necho v24.18.0\n", encoding="utf-8")
        self.node.chmod(0o755)

    def make_ready_runtime(self):
        for directory in (
            self.root,
            self.root / "mailbox",
            self.root / "mailbox" / "backups",
            self.root / "data",
        ):
            directory.mkdir(parents=True, mode=0o700)
            directory.chmod(0o700)
        (self.root / "dist").mkdir()
        (self.root / "dist" / "server.js").write_text("server\n", encoding="utf-8")
        (self.root / "manifest.json").write_text(
            json.dumps({"commit": BRIDGE_COMMIT}), encoding="utf-8"
        )

    def test_absent_runtime_exits_nonzero_with_stderr_only(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_mcp_server.launch(
                ["--root", str(self.root), "--node", str(self.node)],
                exec_fn=lambda *_args: self.fail("must not exec when runtime is absent"),
            )
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("native runtime is absent", stderr.getvalue())

    def test_ready_runtime_execs_bridge_with_shared_db_and_data_home(self):
        self.make_ready_runtime()
        captured: dict[str, object] = {}

        def fake_exec(cmd, argv, env):
            captured["cmd"] = cmd
            captured["argv"] = argv
            captured["env"] = env

        def fake_selector(explicit=None):
            self.assertEqual(Path(explicit), self.node)
            return SelectedNode(self.node, "--node", "v24.18.0")

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = agy_mcp_server.launch(
                ["--root", str(self.root), "--node", str(self.node)],
                selector=fake_selector,
                exec_fn=fake_exec,
                env={"PATH": "/usr/bin:/bin", "HOME": str(self.tmp)},
            )
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(captured["cmd"], str(self.node))
        self.assertEqual(
            captured["argv"],
            [str(self.node), str(self.root / "dist" / "server.js")],
        )
        env = captured["env"]
        assert isinstance(env, dict)
        self.assertEqual(env["BRIDGE_DB_PATH"], str(self.root / "mailbox" / "bridge.sqlite"))
        self.assertEqual(env["XDG_DATA_HOME"], str(self.root / "data"))

    def test_resolve_node_falls_back_to_recorded_launcher_node(self):
        self.make_ready_runtime()
        bin_dir = self.root.parent / "bin"
        bin_dir.mkdir(mode=0o700)
        (bin_dir / "agent-relay").write_text(
            f"#!/bin/sh\nNODE={self.node}\n", encoding="utf-8"
        )
        seen: list[object] = []

        def fake_selector(explicit=None):
            seen.append(explicit)
            if explicit is None:
                raise NodeSelectError("node-unavailable", "missing from PATH")
            if str(explicit) == str(self.node):
                return SelectedNode(self.node, "--node", "v24.18.0")
            raise NodeSelectError("node-unavailable", "not found")

        selected = agy_mcp_server.resolve_node(
            self.root, selector=fake_selector, env={"PATH": "/usr/bin:/bin"}
        )
        self.assertEqual(selected.path, self.node)
        self.assertEqual(seen[:2], [None, str(self.node)])

    def test_resolve_node_falls_back_to_antigravity_node_path(self):
        self.make_ready_runtime()
        agy_node = self.tmp / "agy-node"
        agy_node.write_text("#!/bin/sh\necho v24.18.0\n", encoding="utf-8")
        agy_node.chmod(0o755)

        def fake_selector(explicit=None):
            if explicit is None:
                raise NodeSelectError("node-unavailable", "missing from PATH")
            if str(explicit) == str(agy_node):
                return SelectedNode(agy_node, "--node", "v24.18.0")
            raise NodeSelectError("node-unavailable", "not found")

        selected = agy_mcp_server.resolve_node(
            self.root,
            selector=fake_selector,
            env={"PATH": "/usr/bin:/bin", "ANTIGRAVITY_NODE_PATH": str(agy_node)},
        )
        self.assertEqual(selected.path, agy_node)


if __name__ == "__main__":
    unittest.main()
