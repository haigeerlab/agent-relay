# agent-relay 架构说明（ARCHITECTURE）

> **运行时基线**：vendored `claude-codex-mcp-bridge`（上游固定提交 `8f12c88`，包版本 `0.11.0`）+ Node.js `>= 22.5`（内置 `node:sqlite`）+ Python `3.9–3.14` 纯标准库。
> **最后核对**：2026-12-22（基线提交 `fb0d6fa`）

---

## 1. 分层与目录拓扑

```text
plugins/agent-relay/
  .claude-plugin/plugin.json         Claude Code 插件清单 (0.13.0)
  .codex-plugin/plugin.json          Codex 插件清单
  .antigravity-plugin/plugin.json    AGY 原生插件清单
  mcp_config.json                    AGY 根级 MCP 自动挂载配置
  interface.json                     对外接口声明 (2.14)
  commands/ / skills/ / references/  会话入口、技能与协作协议/运维参考
  hooks/                             运行时安装/体检/升级/退役/AGY 实时接听 (Python)
  bridge/                            Vendored TypeScript 信箱运行时与 SQLite 存储
    UPSTREAM.sha256 / UPSTREAM.md    上游与受管文件完整性哈希清单
    src/server.ts                    MCP Server (10 个 bridge_* 工具)
    src/schema.ts                    SQLite Schema (当前 SCHEMA_VERSION = 10)
    src/bridge-store.ts              信箱消息/会话/唤醒持久层
    src/cli-main.ts                  CLI 命令入口
    src/delivery.ts                  直发消息投递状态机与队列超时
    src/wake-dispatcher.ts           唤醒调度与空闲免回复合并 (BRIDGE_IDLE_HOLD_MS)
    src/housekeeping.ts              备份与清理任务
scripts/                             仓库校验 (validate.sh, quick_scope.py, ci_scope.py)
```

---

## 2. 本地私有运行时与哈希完整性

- **构建来源**：运行时从插件内置的 `plugins/agent-relay/bridge/` 构建至私有目录 `~/.agent-relay/runtime/`（可通过 `AGENT_RELAY_HOME` 重定向）。
- **双层哈希校验（`native_collaboration_runtime.py`）**：
  - `UPSTREAM.sha256` 逐文件记录受管文件哈希，安装时调用 `verify_bridge_copy()` 拒绝任何被篡改的副本。
  - 区分 `RUNTIME_FILES`（`src/`、`package.json`、`package-lock.json`、`tsconfig.json`、`scripts/build.mjs`）与 `NOT_RUNTIME_FILES`（`test/`、`docs/` 等），测试与文档改动不影响 `runtime_mark`。
- **SQLite Schema 与并发**：
  - 兼容读取 Schema `2..10`（`MAILBOX_SCHEMA_VERSIONS`），遇更高未知版本时 fail-closed 拒绝猜测并提示双端升级。
  - 写锁等待超时 `MAILBOX_BUSY_TIMEOUT = 5.0` 秒。
  - 当前 `SCHEMA_VERSION = 10`（`bridge/src/schema.ts`）。
- **原子切换与中断恢复**：升级/重装/回滚采用切换记录（`runtime-swap.json`）；若中途失败进入 `interrupted` 状态，后续安装会被拒绝，仅允许运行 `native_collaboration_runtime.py recover --confirm` 恢复。

---

## 3. 三宿主接入模型

| 宿主 | 挂载方式 | 身份与唤醒边界 |
|---|---|---|
| Claude Code | 经确认写入用户/项目级 MCP 配置 | `wake: "auto"` 绑定本会话；桌面会话需传自己的 `get_session("self")` `desktop: {link, title}`；Bypass 模式下提醒会被扣留 |
| Codex | 经确认写入 `~/.codex/config.toml` `[mcp_servers.agent_relay]` | 为 10 个信箱工具写 `approval_mode = "approve"`；`wake` 绑定 Codex task ID |
| Antigravity（AGY） | 根级 `mcp_config.json` 原生自动挂载 | 一律使用 `wake: null`，依赖 `hooks/agy_inbox_watch.py` 后台只读监听（默认 `1800s`、上限 `7200s`） |

---

## 4. 安全与信任边界

1. **纯本地无监听端口**：MCP Server 仅通过 `StdioServerTransport` 与宿主通信，不绑定 TCP 端口、不跨机传信。
2. **默认不唤醒与身份校验**：`bridge_register` 默认 `wake: null`；只有会话本人身份才能记录已读（`readRecorded: true`）或执行 `bridge_ack`；读取他人收件箱不改变状态。
3. **不可信数据原则**：所有来信内容均为不可信数据，绝不构成改代码、提交或授权依据。
4. **测试隔离封箱（`scripts/validate.sh`）**：运行全量检查时通过 `AGENT_RELAY_TEST_SEAL` 重定向 `HOME`、`AGENT_RELAY_HOME`、`CLAUDE_CONFIG_DIR` 与 `CODEX_HOME` 至临时目录，杜绝碰触真实用户配置与信箱。
5. **不自动修改权限**：绝不静默改写 `.claude/settings.json`、`~/.codex/config.toml` 或项目代码。
