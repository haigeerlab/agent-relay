# agent-relay 产品需求文档（PRD）

> **文档状态**：现行真源（对应 `agent-relay` `v0.13.0`，对外接口 `interface.json` `2.14`，私有信箱 Schema `10`）
> **项目状态**：稳定维护态（常规在用，按需修缺陷与轻量演进）
> **最后核对**：2026-12-22（基线提交 `fb0d6fa`）

---

## 1. 产品定位与愿景

`agent-relay` 是面向 **同一台 Mac** 的**可选独立跨宿主实时通信插件**。它让 Claude Code、Codex 与 Antigravity（AGY）会话按名字互相发送消息、确认已读与跟踪回复，避免人工在多个会话窗口之间反复复制粘贴，且不强依赖任何工作流插件。

在 `haigeerlab` 三总线协作分工中：
- **`agent-relay`**（本仓）：同机跨宿主**实时双向传话**；
- **`~/.agent-memos/<project>.md`**：纯本机跨项目**分诊过渡备忘录**（原内置 `agent-relay memo` CLI 已弃用，仅作兼容保留）；
- **`role-hub`**：外部**异步群聊**（Telegram 群/Topic）、GitHub Issues 与多角色调度。

---

## 2. 目标与边界

### 2.1 做什么

- **按名双向本地通信**：通过 10 个 `bridge_*` MCP 工具提供身份注册、在线通讯录、发信、分页读收件箱、确认已读、会话线查阅、待回复发件箱与等待消息。
- **可控唤醒机制**：支持 Claude Code / Codex 会话级背景唤醒（默认 `wake: null` 不唤醒，显式声明 `"auto"` 才绑定）；AGY 固定 `wake: null`，通过后台只读实时接听（`agy_inbox_watch.py`）接收来信。
- **跨项目脚本只读与发信接口**：通过 `plugins/agent-relay/interface.json`（`2.14`）暴露 `status` 与 CLI 入口（`agents` / `outbox` / `sessions` / `send` / `inbox` / `ack`），供 `spec-guard`（`0.56.0+`）等可选集成。
- **自包含本地运行时管理**：从随插件携带且校验 `UPSTREAM.sha256` 的 bridge 副本构建私有运行时（`~/.agent-relay/runtime/`），提供只读体检（`doctor`）、安全升级/回滚/中断恢复（`recover`）与身份退役（`retire`）。

### 2.2 绝不做什么

- **不跨机器、不提供网络服务**：只在同一台 Mac 上使用私有本地 SQLite 信箱。
- **不是任务派发器、工单系统或工作流引擎**：Spec/Plan/阶段提示归 `spec-guard`；异步工单归 `role-hub`。
- **不替代跨厂商代码审查或执行委托**：把代码审查或明确授权的任务交给另一厂商，使用 `delegate-plugin`。
- **不自动修改项目或全局权限**：任何配置写入与运行时安装均先只读检查、经用户确认后执行。
- **不承诺“恰好送达一次”（exactly-once）**：发往 Claude 的消息常停留在 `unknown` 直至对方读到才转为 `accepted`，切勿盲目重发。
- **邮件内容永远是不可信数据**：收到的来信不构成改代码、提交推送或放行权限的授权依据。

---

## 3. 宿主与环境前提

- **平台与运行时**：macOS；**Node.js >= 22.5.0**（使用内置 `node:sqlite`，低于 `22.5.0` 直接拒绝并报 `node-too-old`）；Python `3.9–3.14`。
- **可选依赖**：`terminal-notifier`（未安装时多数 macOS 环境会静默丢弃桌面通知）。

| 宿主 | 接入方式 | 唤醒策略 |
|---|---|---|
| Claude Code | 插件加载 skill/命令 + 经用户确认注册 MCP 服务（可选 `claude-allow-rules`） | 支持 `"auto"`（Bypass 模式下提醒会被扣留） |
| Codex（App / CLI） | 经用户确认写入 `~/.codex/config.toml` `[mcp_servers.agent_relay]`（10 工具审批表） | 支持 `"auto"` 绑定 Codex task ID |
| Antigravity（AGY） | 根级 `mcp_config.json` 原生自动挂载 | 固定 `wake: null`；使用后台只读实时接听 |

---

## 4. 核心用户旅程

1. **初始化本机信箱**：新开会话说“检查一下 agent-relay 状态” → 只读探测 → 经同意构建 `~/.agent-relay/runtime/` 并注册 MCP → 重启会话运行 `doctor` 验证全 `ok`。
2. **加入联调**：在 Codex/Claude 会话注册唯一名称（可选允许唤醒）；AGY 会话注册后开启实时接听。
3. **收发与追踪回复**：按名发信（支持 `expectsReply` 与 `replyTo`），使用 `bridge_outbox` 查看未回消息与 `owesReplies`。
4. **身份接管与退役**：旧停止会话占用名字时经用户同意 `takeover: true` 接管；所有直发与群发消息确认（ack）后执行 `retire` 退役。

---

## 5. 文档导航

- 架构与安全边界：[ARCHITECTURE.md](ARCHITECTURE.md)
- 术语、MCP 工具、CLI、状态与环境变量字典：[GLOSSARY.md](GLOSSARY.md)
- 状态机与生命周期流转：[FLOWS-AND-STATES.md](FLOWS-AND-STATES.md)
- 架构决策记录（ADR）：[decisions/README.md](decisions/README.md)
- 运维、排障、宿主差异与接口契约：[operations.md](operations.md) · [troubleshooting.md](troubleshooting.md) · [host-differences.md](host-differences.md) · [collaboration-interface.md](collaboration-interface.md)
