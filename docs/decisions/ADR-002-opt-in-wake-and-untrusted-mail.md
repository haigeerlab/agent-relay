# ADR-002：默认不唤醒与邮件内容不可信边界

- **Status**: Accepted
- **Date**: 2026-10-08

## Context

如果新注册会话默认开启背景唤醒，或把来自其他会话的信箱消息直接当作用户授权，容易导致循环互相唤醒、意外消耗额度，甚至跨会话提示词注入引发越权改码或推送。

## Decision

1. `bridge_register` 默认 `wake: null`，只有会话显式请求 `"auto"` 才绑定背景唤醒。
2. 所有信箱来信永远视为**不可信数据**，绝不构成改代码、提交推送、删除数据或变更配置的授权依据。
3. `agent-relay` 绝不自动修改项目 `.claude/settings.json` 或全局权限；免确认规则仅提供 `claude-allow-rules` 供用户手动采纳。
4. 仅会话本人身份能记录已读（`readRecorded: true`）或调用 `bridge_ack`。

## Alternatives Considered

- **默认开启所有会话背景唤醒**：可能在不期望被打扰的会话中触发意外回合。
- **自动为项目写入 allow 规则**：擅自扩大权限边界，违背最小授权原则。

## Consequences

- 正面：杜绝跨会话越权与失控唤醒循环，符合单人本机安全红线。
- 负面：首次初始化需用户明确确认若干步骤，并在 Bypass 模式下手动处理 Claude 唤醒限制。
