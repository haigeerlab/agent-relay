# agy-inbox-watch

> 状态：设计定稿并实施（归属 AGY 适配层；不修改 `plugins/agent-relay/bridge/` 运行时与数据库 schema）。

## 1. 目标与非目标

### 目标
让 Antigravity（AGY）桌面端会话在不碰任何 AGY 官方底层的前提下，通过**收件方按需开启的本地只读后台监听（Pull）**，实现与另一 AGY 会话、Claude Code 会话或 Codex 会话之间的实时跨会话通信与自动唤醒。

### 明确非目标
- **不触碰 AGY 底层**：不修改或注入 AGY 客户端、Language Server、内部 RPC 或私有数据库。
- **不动共享运行时**：不修改 `plugins/agent-relay/bridge/` 源码与 SQLite schema，不要求用户升级 `~/.agent-relay/runtime` 或重启 Claude Code / ChatGPT（Codex）。
- **不做业务逻辑与群组编排**：`agent-relay` 保持纯粹的一对一 / 广播通信定位，不引入协作组、批量拉起会话或任务派发逻辑。
- **不做无人值守无限续挂**：不在监听超时后由模型自动续挂，避免长会话上下文压缩计数漂移与无意义唤醒；同时也不解决“未开监听或已休眠老会话”的外部冷启动。

---

## 2. 技术方案与调用时序

利用 AGY 官方原生机制：**当一个后台任务（`run_command` 转入后台）退出时，AGY 宿主会自动将结果推送并唤醒处于空闲状态的当前会话**。

```mermaid
sequenceDiagram
    participant U as 用户
    participant A as AGY 会话（空闲等待）
    participant W as hooks/agy_inbox_watch.py（只读）
    participant DB as bridge.sqlite
    participant B as 对端（AGY / Claude / Codex）

    U->>A: "加入本机联调，开启接听"
    A->>DB: MCP bridge_register(agent, wake=null)
    A->>W: 后台启动 ./hooks/agy_inbox_watch.py --agent <name>
    Note over A: 结束当前轮次，进入空闲（0 token）
    B->>DB: bridge_send(to=<name> 或 '*')
    W->>DB: 只读查询未读消息（open_mailbox_read_only）
    W-->>A: 检出新消息，输出单行 JSON 并 exit 0
    Note over A: AGY 宿主自动唤醒本会话
    A->>DB: MCP bridge_inbox + 处理 + bridge_ack
    alt 全部未读已 ack（remainingUnread == 0）
        A->>W: 重挂下一轮只读监听
    else 有未 ack 待用户审批的消息
        Note over A: 停下向用户请示，绝不重挂
    end
```

---

## 3. CLI 接口契约（`plugins/agent-relay/hooks/agy_inbox_watch.py`）

- **可执行形态**：`chmod 0755`，首行 `#!/usr/bin/env python3`，Python 3.9+ 标准库零依赖。
- **定位信箱**：默认通过 `native_collaboration_runtime.default_root()`（遵守 `AGENT_RELAY_HOME` 环境变量）定位 `<root>/mailbox/bridge.sqlite`；支持 `--root` 显式覆盖（测试隔离用）。

| 参数 | 默认值 | 允许范围 / 约束 | 说明 |
|---|---|---|---|
| `--agent <name>` | （必填） | 非空字符串 | 监听的目标联调身份名（仅支持单身份 `--agent`） |
| `--timeout <sec>` | `AGENT_RELAY_AGY_WATCH_TIMEOUT` 或 `1800` | `0` ～ `7200`（浮点数） | 单次后台等待最长秒数（默认 30 分钟，支持按需最多 2 小时） |
| `--interval <sec>` | `0.5` | `0.05` ～ `5.0`（浮点数） | 只读轮询 SQLite 间隔 |
| `--thread <id>` | 无 | 非空字符串 | 可选，仅匹配指定 `thread_id` 的消息 |
| `--after-id <id>` | 无 | 整数 `>= 0` | 可选，仅匹配 `id > after_id` 的消息，防已见未 ack 消息重复唤醒 |
| `--root <path>` | `default_root()` | 路径 | 可选，覆盖 `agent-relay` 运行时根目录 |

> 注：参数保持最小集合，只接受单个 `--agent`（单一身份对应单一会话）。

### 输出与退出码
- **退出码 `0`**（成功检出或正常超时，stdout 输出单行 JSON）：
  - 检出消息（**不打印正文**，由模型醒来后通过 `bridge_inbox` 读取并记录已读）：
    ```json
    {"event":"message","agent":"fe-dev","id":23811,"fromAgent":"codex-a","toAgent":"fe-dev","threadId":null,"createdAt":"2026-12-14T14:51:29.733Z","detectedAt":"2026-12-14T14:51:29.825Z"}
    ```
  - 等待超时：
    ```json
    {"event":"timeout","agent":"fe-dev","timeoutSeconds":1800.0,"detectedAt":"2026-12-14T15:21:29.000Z"}
    ```
- **退出码 `2`**（参数错误、信箱缺失、文件属主/权限非 `0600`、schema 过新或损坏等）：仅向 `stderr` 输出单行错误说明，`stdout` 保持为空。

---

## 4. 未读消息查询口径

严格对齐 `bridge/src/bridge-store.ts` 的 `DELIVERED_TO` / `UNREAD_FOR` 规则：
1. 若目标 `agent` 已在 `agents` 表注册，广播阈值取其 `registered_at`；未注册时视同不匹配旧广播基准（空串或仅匹配直发，具体沿用 `COALESCE((SELECT registered_at FROM agents r WHERE r.name = ?), '')` 与 `bridge-store.ts` 保持一致）。
2. 匹配条件：
   - 直发给该 `agent`（`m.to_agent = ?`），或他人发出的广播（`m.to_agent = '*'` 且 `m.from_agent != ?` 且 `m.created_at >= registered_at`）；
   - 若表含 `delivery_state` 列：`COALESCE(m.delivery_state, '') != 'expired'`；
   - 若表含 `expires_at` 列：`(m.expires_at IS NULL OR m.expires_at > ?)`（以当前毫秒时间戳 `now_ms` 过滤未被 bridge 清扫的僵尸过期消息）；
   - 未被该 `agent` 确认：`NOT EXISTS (SELECT 1 FROM acknowledgements a WHERE a.message_id = m.id AND a.agent = ?)`；
   - 若指定 `--thread`：`m.thread_id = ?`；
   - 若指定 `--after-id`：`m.id > ?`。
3. 按 `m.id ASC LIMIT 1` 返回最早一条。每次查询完毕立即关闭连接，避免长占 WAL 快照；遇 `locked` / `busy` 临时错误等待一个 `interval` 重试。

---

## 5. 合规、安全与防死循环护栏

1. **只读打开与文件安全校验**：复用 `open_mailbox_read_only()`（自动处理闭合 WAL 库且不生成 `-wal`/`-shm`），打开前校验 `lstat()` 为属主所有的 `0600` 普通文件（拒绝符号链接与过宽权限）。
2. **精确白名单授权**：脚本设为直接可执行（`chmod +x`），AGY 固定按安装路径 `~/.gemini/config/plugins/agent-relay/hooks/agy_inbox_watch.py` 调用（由 `PLUGIN_ROOT` / `agy plugin list` 解析）。用户只需在首次弹框点一次 **Always Allow**，即精确放行该只读脚本本身，不放宽通用 `python3` 命令。
3. **防未 ack 毫秒级死循环**：`collab` skill 规定，会话被唤醒读信后，**仅当全部未读已处理并 `bridge_ack`（`remainingUnread == 0`）后才重挂监听**；若消息需要等用户审批而未 ack，必须停下向用户请示，**绝不重挂**。必要时传入 `--after-id`。
4. **防重复监听**：挂起前先检查当前会话是否已有运行中的监听任务，避免同一身份挂出多个并发 watcher 导致一条消息唤醒两次。
5. **发件方 `wake: null` 预期**：因不改共享 `bridge/`，对端发送给 AGY 时 `bridge_send` 仍附带“未绑定唤醒”的提示；文档写明属正常现象，只要 AGY 侧开启了接听，对方不要重发。

---

## 6. 日常使用说明（面向用户）

- **开启实时接听**：在需要实时互通的 AGY 会话里说：**“加入本机联调，名字用 `<名字>`，开启实时接听”**（或直接指定时长如“接听 2 小时”）。首次执行脚本时点一次允许（推荐 Always Allow）。
- **等待期间**：会话处于空闲态（不阻塞输入，0 token 消耗），你可继续在里面打字干其他事；收到来自 AGY / Claude Code / Codex 的消息后约 0.5 秒内自动醒来读信处理。
- **超时后二次开启**：默认 30 分钟超时无消息会干净停下提醒一次，说一句 **“继续接听”** 即可复用当前身份重新开启；中途收到消息并处理完会自动续挂新一轮。
- **停止接听**：随时说 **“停止接听”**，会话会结束后台监听任务并回到普通手动模式。

---

## 7. 验收清单

- [ ] `plugins/agent-relay/hooks/agy_inbox_watch.py` 具备 `+x` 权限，仅使用 Python 3.9+ 标准库。
- [ ] 单测覆盖：权限/路径/schema 拒绝、闭合 WAL 读取不留附属文件、直发/已 ack/状态过期/时间戳未清扫过期、广播（含自己发与早于注册时间）、`--after-id`、`--thread`、`AGENT_RELAY_AGY_WATCH_TIMEOUT`、后台唤醒与超时。
- [ ] 跨语言契约单测验证与真 `BridgeStore` 未读/过期/广播口径一致。
- [ ] `bash scripts/validate.sh`、`/usr/bin/python3 -B plugins/agent-relay/hooks/test_agy_inbox_watch.py` 与 `agy plugin validate --json plugins/agent-relay` 全通过。
- [ ] `plugins/agent-relay/bridge/` 下文件零改动。
