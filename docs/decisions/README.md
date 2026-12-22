# 架构决策记录（ADR）索引

本目录记录 `agent-relay` 中难以逆转的核心架构取舍、备选方案与后果。

## 生命周期规则

- 命名格式：`ADR-NNN-<kebab-case-slug>.md`，编号顺序递增，不重启编号。
- 状态枚举：`Proposed` → `Accepted` → (`Superseded by ADR-XXX` | `Deprecated`)。
- **严禁删除旧 ADR**；决策演进时新增 ADR，并在旧 ADR 顶部注明 `Superseded by ADR-XXX`。

## 索引表

| 编号 | 标题 | 状态 | 日期 |
|---|---|---|---|
| [ADR-001](ADR-001-local-sqlite-and-vendored-bridge.md) | 基于 Node.js `node:sqlite` 本地私有信箱与 vendored bridge | Accepted | 2026-10-08 |
| [ADR-002](ADR-002-opt-in-wake-and-untrusted-mail.md) | 默认不唤醒与邮件内容不可信边界 | Accepted | 2026-10-08 |
| [ADR-003](ADR-003-three-bus-split-and-deprecate-memo.md) | 确立三总线协作分工并弃用内置 `agent-relay memo` CLI | Accepted | 2026-12-19 |
| [ADR-004](ADR-004-agy-native-mcp-and-live-listening.md) | AGY 根级 `mcp_config.json` 原生挂载与只读实时接听 | Accepted | 2026-12-08 |
