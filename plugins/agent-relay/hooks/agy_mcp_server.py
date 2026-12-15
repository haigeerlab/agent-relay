#!/usr/bin/env python3
"""Launch the shared agent-relay native mailbox MCP server for Antigravity (AGY)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shlex
import sys
from typing import Any, Callable, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from native_collaboration_runtime import (
    NativeRuntimeError,
    StateHomeError,
    default_root,
    launcher_path,
    status,
)
from node_select import NodeSelectError, SelectedNode, select_node

FALLBACK_NODE_PATHS = ("/opt/homebrew/bin/node", "/usr/local/bin/node")


def _launcher_node(root: Path) -> str | None:
    """Return the absolute node path recorded in the runtime launcher, if present."""
    try:
        lines = launcher_path(root).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        if line.startswith("NODE="):
            try:
                value = shlex.split(line[len("NODE="):])[0]
            except (ValueError, IndexError):
                return None
            return value if os.path.isabs(value) else None
    return None


def resolve_node(
    root: Path,
    explicit: str | Path | None = None,
    *,
    selector: Callable[..., SelectedNode] = select_node,
    env: dict[str, str] | os._Environ[str] | None = None,
) -> SelectedNode:
    """Select Node >= 22.5.0 from explicit flag, host entries/PATH, launcher, or fixed Mac paths."""
    environ = os.environ if env is None else env
    try:
        return selector(explicit)
    except NodeSelectError as first_error:
        if explicit is not None:
            raise first_error
        candidates: list[str] = []
        recorded = _launcher_node(root)
        if recorded:
            candidates.append(recorded)
        for fixed in FALLBACK_NODE_PATHS:
            if fixed not in candidates:
                candidates.append(fixed)
        agy_node = (environ.get("ANTIGRAVITY_NODE_PATH") or "").strip()
        if agy_node and agy_node not in candidates:
            candidates.append(agy_node)
        for candidate in candidates:
            try:
                return selector(candidate)
            except NodeSelectError:
                continue
        raise first_error


def launch(
    argv: Sequence[str] | None = None,
    *,
    selector: Callable[..., SelectedNode] = select_node,
    exec_fn: Callable[[str, list[str], dict[str, str]], Any] = os.execvpe,
    env: dict[str, str] | None = None,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="override runtime directory (default: default_root())")
    parser.add_argument("--node", type=Path, help="override Node.js >= 22.5.0 executable")
    args = parser.parse_args(argv)

    try:
        root = args.root or default_root()
    except StateHomeError as error:
        print(f"agent-relay: {error}", file=sys.stderr)
        return 2

    try:
        runtime = status(root)
    except NativeRuntimeError as error:
        print(
            f"agent-relay: runtime state unreadable ({error}); inspect via references/collaboration-guide.md",
            file=sys.stderr,
        )
        return 2

    state = runtime.get("state")
    if state != "ready":
        diagnostic = runtime.get("diagnostic")
        detail = f": {diagnostic}" if diagnostic else ""
        hint = (
            "run native_collaboration_runtime.py recover --confirm after closing mailbox sessions"
            if state == "interrupted"
            else "install it via native_collaboration_runtime.py install (see references/collaboration-guide.md)"
        )
        print(f"agent-relay: native runtime is {state}{detail}; {hint}", file=sys.stderr)
        return 2

    base_env = dict(os.environ if env is None else env)
    try:
        selected = resolve_node(root, args.node, selector=selector, env=base_env)
    except NodeSelectError as error:
        print(f"agent-relay: {error.reason}: {error.detail}", file=sys.stderr)
        return 2

    server = str(Path(root) / "dist" / "server.js")
    base_env["BRIDGE_DB_PATH"] = str(Path(root) / "mailbox" / "bridge.sqlite")
    base_env["XDG_DATA_HOME"] = str(Path(root) / "data")
    exec_fn(str(selected.path), [str(selected.path), server], base_env)
    return 0


if __name__ == "__main__":
    raise SystemExit(launch())
