# ADR-003：确立三总线协作分工并弃用内置 `agent-relay memo` CLI

- **Status**: Accepted
- **Date**: 2026-12-19

## Context

早期 `agent-relay` 曾内置 `agent-relay memo` 子命令与 SQLite `memos` 表（Schema 10）承担跨会话备忘录，同时生态后来引入了纯本地 Markdown 备忘录（`~/.agent-memos/<project>.md`）与外部异步协作网关 `role-hub`（Telegram 群/Topic + GitHub Issues）。双账本并行导致待办分散、难以人工直观查阅。

## Decision

1. 明确三总线协作分工：
   - **`agent-relay`**：同机跨宿主**实时双向传话**；
   - **`~/.agent-memos/<project>.md`**：纯本机跨项目**过渡分诊备忘录**；
   - **`role-hub`**：外部**异步群聊、GitHub 工单与多角色调度**。
2. 正式弃用内置 `agent-relay memo` CLI（仅为兼容既有信箱与 Schema 10 保留只读/兼容壳，不再作为推荐入口）。
3. 仓库回归“稳定维护状态”，专注修缺陷与轻量跨宿主适配。

## Alternatives Considered

- **继续双轨维护 SQLite `memos` 与 `~/.agent-memos/`**：产生两个真相源，用户需在两处核对未闭项。

## Consequences

- 正面：协作边界清晰，用户直接用任意编辑器或 `autopilot` 即可查看 `~/.agent-memos/<project>.md`。
- 负面：保留 Schema 10 `memos` 表兼容历史库，后续主版本再评估彻底移除。
