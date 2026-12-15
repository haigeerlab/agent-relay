import type { DatabaseSync } from "node:sqlite";

/**
 * Current schema version, stored in SQLite's `PRAGMA user_version`.
 *
 * Every migration is additive: new tables, new nullable columns or columns
 * with defaults. Older bridge processes that are still running against the
 * same database must keep working after a newer process migrates it.
 */
export const SCHEMA_VERSION = 10;

function columns(db: DatabaseSync, table: string): Set<string> {
  const rows = db.prepare(`PRAGMA table_info(${table})`).all() as Array<{ name: string }>;
  return new Set(rows.map((row) => row.name));
}

function addColumn(db: DatabaseSync, table: string, column: string, definition: string): void {
  if (!columns(db, table).has(column)) {
    db.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${definition}`);
  }
}

const MIGRATIONS: Array<(db: DatabaseSync) => void> = [
  // v1: the 0.3.0 baseline. Idempotent so unversioned 0.3.0 databases adopt it.
  (db) => {
    db.exec(`
      CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        from_agent TEXT NOT NULL,
        to_agent TEXT NOT NULL,
        body TEXT NOT NULL,
        thread_id TEXT,
        idempotency_key TEXT,
        created_at TEXT NOT NULL
      );
      CREATE UNIQUE INDEX IF NOT EXISTS idx_messages_idempotency
        ON messages (from_agent, idempotency_key)
        WHERE idempotency_key IS NOT NULL;
      CREATE INDEX IF NOT EXISTS idx_messages_to ON messages (to_agent);
      CREATE INDEX IF NOT EXISTS idx_messages_thread ON messages (thread_id);

      CREATE TABLE IF NOT EXISTS acknowledgements (
        message_id INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
        agent TEXT NOT NULL,
        acked_at TEXT NOT NULL,
        PRIMARY KEY (message_id, agent)
      );

      CREATE TABLE IF NOT EXISTS agents (
        name TEXT PRIMARY KEY,
        capabilities TEXT NOT NULL,
        registered_at TEXT NOT NULL,
        last_seen TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS orchestration_runs (
        id TEXT PRIMARY KEY,
        coordinator_agent TEXT NOT NULL,
        project_path TEXT NOT NULL,
        worktree_path TEXT NOT NULL,
        thread_id TEXT NOT NULL,
        task TEXT NOT NULL,
        status TEXT NOT NULL,
        round INTEGER NOT NULL DEFAULT 0,
        max_rounds INTEGER NOT NULL,
        codex_session_id TEXT,
        latest_response TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS orchestration_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT NOT NULL REFERENCES orchestration_runs(id) ON DELETE CASCADE,
        event_type TEXT NOT NULL,
        payload TEXT NOT NULL,
        created_at TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_orchestration_events_run
        ON orchestration_events (run_id, id);

      CREATE TABLE IF NOT EXISTS wake_targets (
        agent TEXT PRIMARY KEY, target TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS wake_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_id INTEGER NOT NULL REFERENCES messages(id),
        agent TEXT NOT NULL, target TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'pending', attempt_id TEXT,
        attempts INTEGER NOT NULL DEFAULT 0, retry_at INTEGER NOT NULL,
        created_at INTEGER NOT NULL, detail TEXT NOT NULL DEFAULT '',
        UNIQUE(message_id, agent)
      );
      CREATE INDEX IF NOT EXISTS wake_jobs_due ON wake_jobs(state, retry_at);
    `);
  },

  // v2: agent lifecycle, delivery follow-up, durable background runs and housekeeping.
  (db) => {
    addColumn(db, "agents", "retired_at", "TEXT");
    addColumn(db, "agents", "retired_by", "TEXT");
    addColumn(db, "agents", "retire_note", "TEXT");
    addColumn(db, "acknowledgements", "note", "TEXT");
    addColumn(db, "wake_jobs", "pending_reason", "TEXT");
    addColumn(db, "wake_jobs", "notified_at", "INTEGER");
    for (const [column, definition] of [
      ["sandbox_mode", "TEXT"],
      ["base_commit", "TEXT"],
      ["branch", "TEXT"],
      ["owner_pid", "INTEGER"],
      ["owner_started", "TEXT"],
      ["child_pid", "INTEGER"],
      ["child_started", "TEXT"],
      ["turn_files", "TEXT"],
      ["turn_started_at", "TEXT"],
      ["delivered_round", "INTEGER NOT NULL DEFAULT 0"],
    ] as const) {
      addColumn(db, "orchestration_runs", column, definition);
    }
    db.exec(`
      CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS channel_hosts (
        session_id TEXT PRIMARY KEY, pid INTEGER NOT NULL, heartbeat INTEGER NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_messages_from ON messages (from_agent, id);
      CREATE INDEX IF NOT EXISTS idx_orchestration_runs_status ON orchestration_runs (status);
      CREATE INDEX IF NOT EXISTS wake_jobs_unnotified ON wake_jobs (state) WHERE notified_at IS NULL;
    `);
    // Earlier deliveries finished before sender notices existed. Never replay
    // them as a burst of new notices.
    db.prepare(
      `UPDATE wake_jobs SET notified_at = ?
       WHERE notified_at IS NULL AND state IN ('refused', 'expired', 'held')`,
    ).run(Date.now());
    // Runs created before v2 were already returned to their coordinator.
    db.exec("UPDATE orchestration_runs SET delivered_round = round WHERE delivered_round < round");
  },

  // v3 (agent-relay delivery-state-machine): an explicit delivery state per direct message.
  // All nullable: rows written by older processes keep NULL, which reads as `queued`.
  (db) => {
    addColumn(db, "messages", "delivery_state", "TEXT");
    addColumn(db, "messages", "delivery_changed_at", "INTEGER");
    addColumn(db, "messages", "read_at", "INTEGER");
    addColumn(db, "messages", "expires_at", "INTEGER");
    db.exec("CREATE INDEX IF NOT EXISTS idx_messages_delivery ON messages (delivery_state, expires_at)");
  },

  // v4 (agent-relay idempotency): the message a reply answers. Nullable: older processes leave it NULL (no link).
  (db) => {
    addColumn(db, "messages", "reply_to", "INTEGER");
    db.exec("CREATE INDEX IF NOT EXISTS idx_messages_reply ON messages (reply_to) WHERE reply_to IS NOT NULL");
  },

  // v5 (agent-relay identity-check): the host session an agent was registered from. Claude's is verified from the
  // bridge's environment, Codex's is what the session claimed. Nullable: older rows and processes have no owner.
  (db) => {
    addColumn(db, "agents", "host_app", "TEXT");
    addColumn(db, "agents", "host_session", "TEXT");
  },

  // v6 (agent-relay awaiting-reply-view D201): the sender marked this message as expecting an answer. Defaults to 0, so
  // rows and processes from before schema 6 write unmarked messages.
  (db) => {
    addColumn(db, "messages", "expects_reply", "INTEGER NOT NULL DEFAULT 0");
  },

  // v7 (agent-relay request-closing D216): a request closed by a message other than a `replyTo` link — answered
  // through `alsoAnswers` or withdrawn by its sender. At most one closure per request; older processes ignore it.
  (db) => {
    db.exec(`
      CREATE TABLE IF NOT EXISTS request_closures (
        request_id INTEGER PRIMARY KEY,
        message_id INTEGER NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('answered', 'withdrawn')),
        closed_at TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_request_closures_message ON request_closures (message_id);
    `);
  },

  // v8 (paused-session-link D288): an optional Claude desktop session link and its display title.
  (db) => {
    addColumn(db, "agents", "desktop_link", "TEXT");
    addColumn(db, "agents", "desktop_title", "TEXT");
  },

  // v9 (idle-wake-batching D300/D303): 0 may hold (written only by this bridge for an omitted wake), 1 is an explicit
  // wake or a row this bridge did not classify (older rows, older bridges), 2 has been released; only 0 can hold.
  (db) => {
    addColumn(db, "wake_jobs", "explicit_wake", "INTEGER NOT NULL DEFAULT 1");
  },

  // v10 (T03 local-memo-cli): minimal per-project memo notebook linked optionally to peer messages.
  (db) => {
    db.exec(`
      CREATE TABLE IF NOT EXISTS memos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project TEXT NOT NULL,
        title TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')),
        priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('normal', 'high')),
        source_msg_id INTEGER REFERENCES messages(id),
        from_session TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_memos_project_status ON memos (project, status, priority, id);
      CREATE INDEX IF NOT EXISTS idx_memos_source_msg ON memos (source_msg_id) WHERE source_msg_id IS NOT NULL;
    `);
  },
];

export function schemaVersion(db: DatabaseSync): number {
  const row = db.prepare("PRAGMA user_version").get() as { user_version: number | bigint };
  return Number(row.user_version);
}

function hasExistingData(db: DatabaseSync): boolean {
  const row = db
    .prepare("SELECT COUNT(*) AS n FROM sqlite_master WHERE type = 'table' AND name = 'messages'")
    .get() as { n: number | bigint };
  return Number(row.n) > 0;
}

export interface MigrationResult {
  from: number;
  to: number;
  /** A newer bridge already migrated this database further than this build knows. */
  newer: boolean;
}

/**
 * Bring the database to SCHEMA_VERSION. `beforeUpgrade` runs outside any
 * transaction when an existing database is about to change, so callers can
 * take a backup first.
 */
export function migrate(
  db: DatabaseSync,
  beforeUpgrade?: (fromVersion: number) => void,
): MigrationResult {
  const initial = schemaVersion(db);
  if (initial >= SCHEMA_VERSION) {
    return { from: initial, to: initial, newer: initial > SCHEMA_VERSION };
  }
  if (hasExistingData(db)) beforeUpgrade?.(initial);

  db.exec("BEGIN IMMEDIATE");
  try {
    // Re-read under the write lock: another process may have migrated already.
    const locked = schemaVersion(db);
    for (let version = locked; version < SCHEMA_VERSION; version += 1) {
      MIGRATIONS[version](db);
    }
    if (locked < SCHEMA_VERSION) db.exec(`PRAGMA user_version = ${SCHEMA_VERSION}`);
    db.exec("COMMIT");
  } catch (error) {
    db.exec("ROLLBACK");
    throw error;
  }
  return { from: initial, to: SCHEMA_VERSION, newer: false };
}
