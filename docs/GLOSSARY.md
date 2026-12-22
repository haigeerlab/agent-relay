# agent-relay 术语与字典（GLOSSARY）

> 本文件是 `agent-relay` 术语、10 个 `bridge_*` MCP 工具、CLI 接口、状态枚举与环境变量的单一字典；所有值均以源码为准。
> **最后核对**：2026-12-22（基线提交 `fb0d6fa`）

---

## 1. 10 个 `bridge_*` MCP 工具（`bridge/src/server.ts`）

| 工具名 | 职责 |
|---|---|
| `bridge_register` | 注册唯一会话身份（可选 `wake: "auto"`、`desktop: {link, title}`、`reactivate: true`、`takeover: true`） |
| `bridge_send` | 按名发送消息（支持 `expectsReply`、`replyTo`、`threadId`、`wake`、长正文） |
| `bridge_sessions` | 查询可绑定的会话列表（用于 Claude / Codex 唤醒绑定） |
| `bridge_wake_status` | 查看唤醒任务状态（含 Claude hold 原因说明） |
| `bridge_inbox` | 分页读取收件箱（默认隐藏已 ack 与过期消息，支持 `afterId`、`messageId`/`bodyOffset` 长文续读） |
| `bridge_wait` | 在回合内阻塞等待新来信或指定 `messageId` 的终态（默认 `285s`，上限 `290s`） |
| `bridge_ack` | 确认消息已处理（仅本人身份可调用，历史记录保留） |
| `bridge_thread` | 分页读取会话线（支持 `beforeId` / `afterId`） |
| `bridge_agents` | 列出在线会话（含 `waiting`、`owesReplies`、`desktop`；可选 `includeRetired`） |
| `bridge_outbox` | 查看已发送未 ack 的消息、投递状态、`pendingReason` 与 `awaitingReply`（默认隐藏过期与已退役收件人，可通过 `includeStale` 查看与 `hiddenStale` 计数） |

---

## 2. 对外 CLI 与状态入口（`interface.json` `2.14`）

| 入口 | 用途 |
|---|---|
| `python3 -B hooks/relay_status.py` | 只读 JSON 状态检查：`{"ready": true\|false, "setup": "..."}` |
| `~/.agent-relay/bin/agent-relay agents` | 列出已注册会话 |
| `~/.agent-relay/bin/agent-relay outbox <agent>` | 查看发件箱（与 `bridge_outbox` 默认过滤一致） |
| `~/.agent-relay/bin/agent-relay sessions` | 列出可用会话 |
| `~/.agent-relay/bin/agent-relay send --from <id> --to <agent>` | 以脚本身份发送消息 |
| `~/.agent-relay/bin/agent-relay inbox <id>` | 以脚本身份读取收件箱 |
| `~/.agent-relay/bin/agent-relay ack <id> --ids <ids>` | 以脚本身份确认已读 |

---

## 3. 状态枚举（`bridge-store.ts` / `server.ts` / `native_collaboration_runtime.py`）

### 3.1 投递状态（`delivery state`）

`queued`（已入队）｜`sending`（投递中）｜`accepted`（已接收）｜`failed`（失败）｜`unknown`（未知；发往 Claude 时常停在此态直至对方读到）｜`expired`（已过期）

### 3.2 待投递原因（`pendingReason`）

`offline`（离线）｜`unreachable`（不可达）｜`busy`（忙碌）｜`idle`（空闲合并扣留，随下次唤醒合并发送）

### 3.3 消息终态（`MessageOutcome`）

`pending`｜`acknowledged`｜`replied`｜`withdrawn`｜`failed`｜`expired`

### 3.4 闭合与跳过原因（`ClosureKind` / `SkipReason`）

- `ClosureKind`：`answered`｜`withdrawn`
- `SkipReason`：`withdrawn`｜`answered`｜`failed`｜`expired`

### 3.5 运行时状态（`native_collaboration_runtime.py` `status()`）

`ready`｜`absent`｜`uninstalled`｜`interrupted`（升级/回滚中途停止，须先 `recover --confirm`）｜`invalid`（`hooks/relay_status.py` 对外收敛为 `{"ready": true|false, "setup": "..."}`）

---

## 4. 关键环境变量与常数

| 名称 | 出处 | 说明 |
|---|---|---|
| `AGENT_RELAY_HOME` | `native_collaboration_runtime.py` | 覆盖私有运行时与信箱根目录（默认 `~/.agent-relay`） |
| `AGENT_RELAY_NOTIFY` | `bridge/src/notify.ts` / `native_collaboration_doctor.py` | 设为 `off` 时关闭桌面通知（同 `notify.off` 文件；doctor 仅作只读诊断） |
| `AGENT_RELAY_AGY_WATCH_TIMEOUT` | `agy_inbox_watch.py` | AGY 后台只读接听超时秒数（默认 `1800`，范围 `0..7200`） |
| `AGENT_RELAY_TEST_SEAL` | `scripts/validate.sh` | 校验隔离封箱临时目录路径 |
| `BRIDGE_IDLE_HOLD_MS` | `bridge/src/wake-dispatcher.ts` | 空闲免回复提醒合并窗口（默认 60 分钟；设 `0` 关闭） |
| `BRIDGE_QUEUE_TIMEOUT_MS` | `bridge/src/delivery.ts` | 入队消息默认超时毫秒数（默认 `24h`，有效范围 `60_000..604_800_000` 毫秒；单次参数 `expiresInSeconds` 范围 `60..604800` 秒） |
| `BRIDGE_BACKUPS` | `bridge/src/housekeeping.ts` | 设为 `0` 时禁用自动备份 |
| `BRIDGE_CLAUDE_CHANNEL` | `bridge/src/claude-channel.ts` | 设为 `1` 启用可选 channel 适配器 |
| `BRIDGE_DB_PATH` | `bridge/src/cli-main.ts` | CLI 操作（如退役）显式指定的信箱数据库路径 |
| `SCHEMA_VERSION` / `MIN_NODE_VERSION` | `schema.ts` / `native_collaboration_runtime.py` | SQLite Schema `10`；最低 Node.js `22.5.0`（否则报 `node-too-old`） |
