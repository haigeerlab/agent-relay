#!/usr/bin/env python3
"""Read-only mailbox watcher that lets an idle Antigravity (AGY) session wake on new mail."""
from __future__ import annotations

import argparse
from contextlib import closing
import datetime
import json
import math
import os
from pathlib import Path
import sqlite3
import stat
import sys
import time
from typing import Any, Callable, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from native_collaboration_runtime import (
    MAILBOX_SCHEMA_VERSIONS,
    StateHomeError,
    default_root,
    newer_mailbox_schema,
    open_mailbox_read_only,
)

DEFAULT_TIMEOUT_SECONDS = 1800.0
MIN_TIMEOUT_SECONDS = 0.0
MAX_TIMEOUT_SECONDS = 7200.0

DEFAULT_INTERVAL_SECONDS = 0.5
MIN_INTERVAL_SECONDS = 0.05
MAX_INTERVAL_SECONDS = 5.0

TIMEOUT_ENV_VAR = "AGENT_RELAY_AGY_WATCH_TIMEOUT"


class WatchError(ValueError):
    """The mailbox cannot be watched safely or the arguments are invalid."""


def _iso_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _open_read_only(database: Path) -> sqlite3.Connection:
    try:
        metadata = database.lstat()
    except FileNotFoundError as error:
        raise WatchError(f"native mailbox is absent at {database}") from error
    except OSError as error:
        raise WatchError(f"cannot inspect native mailbox {database}: {error}") from error
    if (
        not stat.S_ISREG(metadata.st_mode)
        or metadata.st_uid != os.getuid()
        or stat.S_IMODE(metadata.st_mode) != 0o600
    ):
        raise WatchError("native mailbox must be an owner-owned 0600 regular file")
    return open_mailbox_read_only(database)


def _table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}


def check_once(
    database: Path,
    agent: str,
    *,
    thread_id: str | None = None,
    after_id: int | None = None,
    now_ms: int | None = None,
) -> dict[str, Any] | None:
    """Return the oldest unread non-expired message for `agent`, or None."""
    current_ms = int(time.time() * 1000) if now_ms is None else now_ms
    with closing(_open_read_only(Path(database))) as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        newer = newer_mailbox_schema(version)
        if newer:
            raise WatchError(newer)
        if version not in MAILBOX_SCHEMA_VERSIONS:
            raise WatchError(f"unsupported native mailbox schema {version}")

        cols = _table_columns(connection, "messages")
        if not {"id", "from_agent", "to_agent", "created_at"} <= cols:
            raise WatchError("native mailbox messages table is missing required columns")

        clauses = [
            "(m.to_agent = ? OR (m.to_agent = '*' AND m.from_agent != ? "
            "AND m.created_at >= COALESCE((SELECT r.registered_at FROM agents r WHERE r.name = ?), '')))",
            "NOT EXISTS (SELECT 1 FROM acknowledgements a WHERE a.message_id = m.id AND a.agent = ?)",
        ]
        params: list[Any] = [agent, agent, agent, agent]

        if "delivery_state" in cols:
            clauses.append("COALESCE(m.delivery_state, '') != 'expired'")
        if "expires_at" in cols:
            if "delivery_state" in cols:
                clauses.append(
                    "((m.delivery_state IS NOT NULL AND m.delivery_state != 'queued') "
                    "OR m.to_agent = '*' OR m.expires_at IS NULL OR m.expires_at > ?)"
                )
            else:
                clauses.append("(m.to_agent = '*' OR m.expires_at IS NULL OR m.expires_at > ?)")
            params.append(current_ms)
        if thread_id is not None:
            if "thread_id" not in cols:
                raise WatchError("native mailbox messages table has no thread_id column")
            clauses.append("m.thread_id = ?")
            params.append(thread_id)
        if after_id is not None:
            clauses.append("m.id > ?")
            params.append(after_id)

        thread_select = "m.thread_id" if "thread_id" in cols else "NULL"
        sql = (
            f"SELECT m.id, m.from_agent, m.to_agent, {thread_select}, m.created_at "
            f"FROM messages m WHERE {' AND '.join(clauses)} ORDER BY m.id ASC LIMIT 1"
        )
        row = connection.execute(sql, params).fetchone()
        if row is None:
            return None
        return {
            "event": "message",
            "agent": agent,
            "id": int(row[0]),
            "fromAgent": row[1],
            "toAgent": row[2],
            "threadId": row[3],
            "createdAt": row[4],
            "detectedAt": _iso_now(),
        }


def watch(
    database: Path,
    agent: str,
    *,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    interval_seconds: float = DEFAULT_INTERVAL_SECONDS,
    thread_id: str | None = None,
    after_id: int | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
    now_ms_fn: Callable[[], int] | None = None,
) -> dict[str, Any]:
    """Poll `database` read-only until an unread message arrives or `timeout_seconds` elapses."""
    deadline = monotonic_fn() + timeout_seconds
    while True:
        try:
            current_ms = now_ms_fn() if now_ms_fn is not None else None
            hit = check_once(
                database,
                agent,
                thread_id=thread_id,
                after_id=after_id,
                now_ms=current_ms,
            )
            if hit is not None:
                return hit
        except sqlite3.OperationalError as error:
            lowered = str(error).lower()
            if "locked" not in lowered and "busy" not in lowered:
                raise WatchError(f"mailbox read failed: {error}") from error
        except sqlite3.DatabaseError as error:
            raise WatchError(f"mailbox read failed: {error}") from error

        remaining = deadline - monotonic_fn()
        if remaining <= 0:
            return {
                "event": "timeout",
                "agent": agent,
                "timeoutSeconds": timeout_seconds,
                "detectedAt": _iso_now(),
            }
        sleep_fn(min(interval_seconds, remaining))


def _parse_bounded_float(raw: str, *, label: str, minimum: float, maximum: float) -> float:
    try:
        value = float(raw)
    except ValueError as error:
        raise WatchError(f"{label} must be a number, got {raw!r}") from error
    if not math.isfinite(value) or value < minimum or value > maximum:
        raise WatchError(f"{label} must be between {minimum} and {maximum}, got {value}")
    return value


def _resolve_timeout(explicit: str | None, env: Mapping[str, str]) -> float:
    if explicit is not None:
        return _parse_bounded_float(
            explicit, label="--timeout", minimum=MIN_TIMEOUT_SECONDS, maximum=MAX_TIMEOUT_SECONDS
        )
    raw_env = (env.get(TIMEOUT_ENV_VAR) or "").strip()
    if not raw_env:
        return DEFAULT_TIMEOUT_SECONDS
    return _parse_bounded_float(
        raw_env,
        label=TIMEOUT_ENV_VAR,
        minimum=MIN_TIMEOUT_SECONDS,
        maximum=MAX_TIMEOUT_SECONDS,
    )


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", required=True, help="agent identity name to watch")
    parser.add_argument(
        "--timeout",
        default=None,
        help=f"watch timeout in seconds (0..7200; default {TIMEOUT_ENV_VAR} or {int(DEFAULT_TIMEOUT_SECONDS)})",
    )
    parser.add_argument(
        "--interval",
        default=str(DEFAULT_INTERVAL_SECONDS),
        help=f"poll interval in seconds (0.05..5.0; default {DEFAULT_INTERVAL_SECONDS})",
    )
    parser.add_argument("--thread", default=None, help="optional thread_id filter")
    parser.add_argument("--after-id", type=int, default=None, help="ignore message IDs <= this value")
    parser.add_argument("--root", type=Path, default=None, help="override agent-relay runtime root")
    args = parser.parse_args(argv)

    environ = os.environ if env is None else env
    try:
        agent = args.agent.strip()
        if not agent:
            raise WatchError("--agent must not be empty")
        timeout_seconds = _resolve_timeout(args.timeout, environ)
        interval_seconds = _parse_bounded_float(
            args.interval,
            label="--interval",
            minimum=MIN_INTERVAL_SECONDS,
            maximum=MAX_INTERVAL_SECONDS,
        )
        thread_id = args.thread
        if thread_id is not None:
            thread_id = thread_id.strip()
            if not thread_id:
                raise WatchError("--thread must not be empty")
        if args.after_id is not None and args.after_id < 0:
            raise WatchError("--after-id must be >= 0")

        root = args.root if args.root is not None else default_root()
        database = Path(root) / "mailbox" / "bridge.sqlite"
        result = watch(
            database,
            agent,
            timeout_seconds=timeout_seconds,
            interval_seconds=interval_seconds,
            thread_id=thread_id,
            after_id=args.after_id,
        )
    except (WatchError, StateHomeError) as error:
        print(f"agent-relay: {error}", file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
