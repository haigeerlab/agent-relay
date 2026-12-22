# agent-relay 状态机与生命周期流转（FLOWS-AND-STATES）

> 本文件描述 `agent-relay` 的三条核心生命周期与流转边界。
> **最后核对**：2026-12-22（基线提交 `fb0d6fa`）

---

## 1. 运行时初始化、升级与中断恢复

```mermaid
flowchart TD
  Check["运行 relay_status.py / doctor (只读)"] --> State{"运行时状态?"}
  State -- "ready" --> Ok["返回 ready: true"]
  State -- "absent" --> Consent["用户确认安装"]
  Consent --> Verify["verify_bridge_copy() 核对 UPSTREAM.sha256"]
  Verify --> Build["在 ~/.agent-relay/runtime/ 构建私有运行时 (Node >= 22.5)"]
  Build --> Host["按需挂载宿主 MCP (重启生效)"]
  State -- "interrupted" --> Recover["拒绝覆盖安装；关闭占用会话后<br/>执行 native_collaboration_runtime.py recover --confirm"]
  State -- "invalid" --> Fix["诊断报错 (如 node-too-old / schema 过新)"]
```

- 升级含新 bridge 运行代码时，必须**先更新各宿主插件，再升级运行时**（避免旧插件遇到未知更高 Schema）。
- 若 `runtime-swap.json` 损坏不可读，`relay_status.py` 明确提示交维护者检查，不移动运行时目录。

---

## 2. 跨宿主消息发送、投递、确认与回复流转

```mermaid
flowchart LR
  Send["bridge_send (queued)"] --> Target{"收件人唤醒类型?"}
  Target -- "AGY (wake: null)" --> Watch["agy_inbox_watch.py 只读监听<br/>(默认 1800s / 0 token)"]
  Target -- "Claude / Codex (wake: auto)" --> Delivery{"空闲合并 / 模式检查"}
  Delivery -- "免回复且空闲" --> Hold["pendingReason: idle<br/>(BRIDGE_IDLE_HOLD_MS)"]
  Delivery -- "Bypass 模式 Claude" --> Hold
  Delivery -- "正常发送" --> State["accepted / unknown<br/>(unknown 切勿重发)"]
  Watch --> Inbox["bridge_inbox (readRecorded: true)"]
  State --> Inbox
  Inbox --> Ack["bridge_ack (acknowledged)"]
  Ack --> Reply["带 replyTo bridge_send (replied)"]
```

- **发给 Claude 的 `unknown` 语义**：由于宿主回执特性，消息常停在 `unknown`，直至对方实际读取才变为 `accepted`；重发会导致重复消息。
- **长消息续读**：`bridge_inbox` 返回 `nextOffset` 时，继续带 `messageId` + `bodyOffset` 读取完剩余正文。
- **`bridge_outbox` 默认过滤**：默认隐藏已过期及发往已退役身份的消息，返回 `hiddenStale` 计数；传 `includeStale: true` 查看完整历史。

---

## 3. 会话身份注册、接管与退役生命周期

| 操作 | 守卫条件 | 结果 |
|---|---|---|
| 注册新名称 `bridge_register` | 名称未被占用且未退役 | 激活身份（默认 `wake: null`） |
| 同名被停用旧会话占用 | 先查 `bridge_agents` 确认对方已停，经用户同意传 `takeover: true` | 接管身份并重绑当前会话 |
| 注册已退役名称 | 默认拒绝；须询问用户，改用新名或显式传 `reactivate: true` | 恢复身份或另建 |
| 退役身份 `retire` | 运维入口 `native_collaboration_retire.py`（带 `--keep-backlog`，忽略已过期消息）校验全部未过期直发与群发消息均已 `ack`（注：底层 `cli.js retire` 默认关闭未读积压） | 标记为 `retired`（默认在 `bridge_agents` / `bridge_outbox` 隐藏） |
