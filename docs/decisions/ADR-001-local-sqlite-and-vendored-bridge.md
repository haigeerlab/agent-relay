# ADR-001：基于 Node.js `node:sqlite` 本地私有信箱与 vendored bridge

- **Status**: Accepted
- **Date**: 2026-10-08

## Context

跨宿主（Claude Code / Codex / AGY）实时通信需要可靠的持久化、分页、去重与并发锁，但引入常驻网络服务或远程数据库会放大安全面并增加跨机运维成本。此外，直接从外部 Git 仓库动态拉取运行时存在供应链与版本漂移风险。

## Decision

1. 采用 **Node.js >= 22.5.0** 内置 `node:sqlite` 的单机私有 SQLite 信箱（当前 `SCHEMA_VERSION = 10`），仅通过 `StdioServerTransport` 暴露 MCP，不绑定 TCP 端口。
2. 将 `claude-codex-mcp-bridge`（上游提交 `8f12c88`）固定 vendored 到 `plugins/agent-relay/bridge/`，通过 `UPSTREAM.sha256` 逐文件校验完整性。
3. 安装时仅在用户确认后构建私有运行时 `~/.agent-relay/runtime/`；Python 侧兼容读取 Schema `2..10`，遇更高未知版本拒绝猜测。

## Alternatives Considered

- **本地 HTTP/WebSocket 守护进程**：需要端口分配、鉴权令牌与跨重启保活，安全边界复杂。
- **安装时实时从 GitHub 克隆上游仓库**：上游变动可能破坏兼容性或导致无网安装失败。

## Consequences

- 正面：纯本地零端口暴露、离线可复核哈希、版本完全可控。
- 负面：硬性要求 Node.js `>= 22.5.0`（旧版本报 `node-too-old`），且升级运行时需遵循“先升级插件，再升级运行时”顺序。
