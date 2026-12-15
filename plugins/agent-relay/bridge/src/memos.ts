import type { DatabaseSync } from "node:sqlite";

export type MemoStatus = "open" | "done";
export type MemoPriority = "normal" | "high";
export type MemoListStatus = MemoStatus | "all";

export interface MemoRecord {
  id: number;
  project: string;
  title: string;
  status: MemoStatus;
  priority: MemoPriority;
  sourceMsgId: number | null;
  fromSession: string | null;
  notes: string;
  createdAt: string;
  updatedAt: string;
}

export interface MemoAddInput {
  project: string;
  title: string;
  priority?: MemoPriority;
  fromSession?: string | null;
  sourceMsgId?: number | null;
  note?: string | null;
}

export interface MemoListInput {
  project?: string | null;
  status?: MemoListStatus;
  limit?: number;
}

export interface MemoFromMsgInput {
  project: string;
  title?: string | null;
  priority?: MemoPriority;
}

export interface MemoFromMsgResult {
  memo: MemoRecord;
  duplicate: boolean;
}

interface MemoRow {
  id: number | bigint;
  project: string;
  title: string;
  status: string;
  priority: string;
  source_msg_id: number | bigint | null;
  from_session: string | null;
  notes: string;
  created_at: string;
  updated_at: string;
}

const DEFAULT_LIST_LIMIT = 50;
const MAX_LIST_LIMIT = 200;
const MAX_MSG_TITLE_CHARS = 120;

const SELECT_MEMO = `SELECT id, project, title, status, priority, source_msg_id, from_session, notes, created_at, updated_at FROM memos`;

function rowToMemo(row: MemoRow): MemoRecord {
  return {
    id: Number(row.id),
    project: row.project,
    title: row.title,
    status: row.status as MemoStatus,
    priority: row.priority as MemoPriority,
    sourceMsgId: row.source_msg_id === null ? null : Number(row.source_msg_id),
    fromSession: row.from_session,
    notes: row.notes,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

function requireNonEmpty(label: string, value: string): string {
  const trimmed = value.trim();
  if (!trimmed) throw new Error(`${label} cannot be empty.`);
  return trimmed;
}

function requirePositiveId(label: string, id: number): number {
  if (!Number.isSafeInteger(id) || id <= 0) {
    throw new Error(`${label} must be a positive whole number.`);
  }
  return id;
}

function normalizePriority(priority?: MemoPriority): MemoPriority {
  if (priority === undefined || priority === "normal" || priority === "high") {
    return priority ?? "normal";
  }
  throw new Error(`Invalid memo priority "${String(priority)}"; expected normal or high.`);
}

function formatNoteLine(nowIso: string, text: string): string {
  return `[${nowIso}] ${text}`;
}

function appendNotes(existing: string, nowIso: string, addition: string): string {
  const line = formatNoteLine(nowIso, addition);
  return existing ? `${existing}\n${line}` : line;
}

function getMemoOrThrow(db: DatabaseSync, id: number): MemoRecord {
  const validId = requirePositiveId("memo id", id);
  const row = db.prepare(`${SELECT_MEMO} WHERE id = ?`).get(validId) as MemoRow | undefined;
  if (!row) throw new Error(`Memo #${validId} does not exist.`);
  return rowToMemo(row);
}

function titleFromBody(body: string, msgId: number): string {
  const firstNonEmpty = body
    .split(/\r?\n/)
    .map((line) => line.trim())
    .find((line) => line.length > 0);
  if (!firstNonEmpty) return `Message #${msgId}`;
  const points = Array.from(firstNonEmpty);
  if (points.length <= MAX_MSG_TITLE_CHARS) return firstNonEmpty;
  return `${points.slice(0, MAX_MSG_TITLE_CHARS - 1).join("")}…`;
}

/** Add a new open memo to the local memos table. */
export function memoAdd(db: DatabaseSync, input: MemoAddInput): MemoRecord {
  const project = requireNonEmpty("project", input.project);
  const title = requireNonEmpty("title", input.title);
  const priority = normalizePriority(input.priority);
  const fromSession = input.fromSession?.trim() ? input.fromSession.trim() : null;
  const sourceMsgId = input.sourceMsgId == null ? null : requirePositiveId("source_msg_id", input.sourceMsgId);
  const now = new Date().toISOString();
  const noteTrimmed = input.note?.trim();
  const notes = noteTrimmed ? formatNoteLine(now, noteTrimmed) : "";

  const result = db
    .prepare(
      `INSERT INTO memos (project, title, status, priority, source_msg_id, from_session, notes, created_at, updated_at)
       VALUES (?, ?, 'open', ?, ?, ?, ?, ?, ?)`,
    )
    .run(project, title, priority, sourceMsgId, fromSession, notes, now, now);

  return getMemoOrThrow(db, Number(result.lastInsertRowid));
}

/** List memos filtered optionally by project and status (`open`, `done`, or `all`). */
export function memoList(db: DatabaseSync, input: MemoListInput = {}): MemoRecord[] {
  const status: MemoListStatus = input.status ?? "open";
  if (status !== "open" && status !== "done" && status !== "all") {
    throw new Error(`Invalid memo status filter "${String(status)}"; expected open, done, or all.`);
  }
  const limit = input.limit ?? DEFAULT_LIST_LIMIT;
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > MAX_LIST_LIMIT) {
    throw new Error(`limit takes a whole number from 1 to ${MAX_LIST_LIMIT}.`);
  }

  const clauses: string[] = [];
  const params: Array<string | number> = [];
  if (input.project != null) {
    const project = requireNonEmpty("project", input.project);
    clauses.push("project = ?");
    params.push(project);
  }
  if (status !== "all") {
    clauses.push("status = ?");
    params.push(status);
  }
  const where = clauses.length ? `WHERE ${clauses.join(" AND ")}` : "";
  params.push(limit);

  const rows = db
    .prepare(
      `${SELECT_MEMO} ${where}
       ORDER BY CASE priority WHEN 'high' THEN 0 ELSE 1 END ASC, id ASC
       LIMIT ?`,
    )
    .all(...params) as unknown as MemoRow[];

  return rows.map(rowToMemo);
}

/** Append a timestamped note to an existing memo. */
export function memoNote(db: DatabaseSync, id: number, text: string): MemoRecord {
  const current = getMemoOrThrow(db, id);
  const trimmed = requireNonEmpty("note text", text);
  const now = new Date().toISOString();
  const updatedNotes = appendNotes(current.notes, now, trimmed);

  db.prepare(`UPDATE memos SET notes = ?, updated_at = ? WHERE id = ?`).run(updatedNotes, now, current.id);
  return getMemoOrThrow(db, current.id);
}

/** Mark a memo done and optionally append a closing note. */
export function memoClose(db: DatabaseSync, id: number, note?: string | null): MemoRecord {
  const current = getMemoOrThrow(db, id);
  const now = new Date().toISOString();
  const trimmed = note?.trim();
  const updatedNotes = trimmed ? appendNotes(current.notes, now, trimmed) : current.notes;

  db.prepare(`UPDATE memos SET status = 'done', notes = ?, updated_at = ? WHERE id = ?`).run(
    updatedNotes,
    now,
    current.id,
  );
  return getMemoOrThrow(db, current.id);
}

/** Create a memo from an existing peer message, returning any existing linked memo idempotently. */
export function memoFromMsg(db: DatabaseSync, msgId: number, input: MemoFromMsgInput): MemoFromMsgResult {
  const validMsgId = requirePositiveId("message id", msgId);
  const project = requireNonEmpty("project", input.project);
  const priority = normalizePriority(input.priority);

  const msg = db
    .prepare(`SELECT id, from_agent, body FROM messages WHERE id = ?`)
    .get(validMsgId) as { id: number | bigint; from_agent: string; body: string } | undefined;
  if (!msg) throw new Error(`Message #${validMsgId} does not exist.`);

  const existing = db
    .prepare(`${SELECT_MEMO} WHERE source_msg_id = ? ORDER BY id ASC LIMIT 1`)
    .get(validMsgId) as MemoRow | undefined;
  if (existing) {
    return { memo: rowToMemo(existing), duplicate: true };
  }

  const title = input.title != null ? requireNonEmpty("title", input.title) : titleFromBody(msg.body, validMsgId);
  const memo = memoAdd(db, {
    project,
    title,
    priority,
    fromSession: msg.from_agent,
    sourceMsgId: validMsgId,
  });
  return { memo, duplicate: false };
}
