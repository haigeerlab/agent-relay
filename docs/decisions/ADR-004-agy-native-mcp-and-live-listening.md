# ADR-004：AGY 根级 `mcp_config.json` 原生挂载与只读实时接听

- **Status**: Accepted
- **Date**: 2026-12-08

## Context

Antigravity（AGY）支持通过插件根目录 `mcp_config.json` 原生自动挂载 MCP 服务，但不同于 Claude Code / Codex 的外部会话唤醒机制，AGY 会话无法可靠接收来自外部进程的背景 ping 注入。

## Decision

1. 在 `plugins/agent-relay/mcp_config.json` 声明 MCP 服务，由 AGY 原生自动加载（若曾有旧版 `migrated-settings` 的重复 `relay` MCP 需用户停用）。
2. AGY 会话注册时一律固定使用 **`wake: null`**，不伪造不支持的背景唤醒绑定。
3. 提供 `plugins/agent-relay/hooks/agy_inbox_watch.py` 实现后台只读实时接听（默认超时 `1800s`，可由 `AGENT_RELAY_AGY_WATCH_TIMEOUT` 调节至 `0..7200s`，等待期间零 token 消耗），来信后唤醒会话执行收件、确认与回复。

## Alternatives Considered

- **强行模拟桌面 UI 自动化唤醒 AGY**：脆弱且侵入性强，容易误操作前台窗口。

## Consequences

- 正面：AGY 零配置挂载 MCP，监听稳定且空闲零 token。
- 负面：用户需按需在 AGY 会话中主动开启“实时接听”（超时后说“继续接听”）。
