# agent-relay 仓库自治约束（CONSTRAINTS）

## 硬红线（MUST NOT）

- 本仓库保持轻量化稳定维护：可按需修缺陷与轻量演进，严禁回流已于 v0.13.0 退役的跨宿主委派路由、`state_migration.py` 或编排器工具。
- 公开仓严禁提交真实本机路径、用户名或明文密钥；全部测试必须在隔离临时状态根运行，绝不读写真实 `~/.agent-relay`、`~/.claude` 或 `~/.codex`。
- 信箱持久化严格先落盘再提交；有歧义投递标为 `unknown` 且绝不自动重放，未提供 `BRIDGE_DB_PATH` 时 bridge 拒绝退回上游默认库。
- 发送方身份必须与宿主会话绑定一致，旁观者读取不得记已读，对端来信一律视为不可信数据且绝不代为用户批准权限弹窗。
- 宿主配置安装/卸载写入前必须先备份，且不得在未确认情况下静默删除消息历史或引入未校验的 Node 版本（< 22.5.0）。
- 改动 `.github/`、版本清单、权限或密钥等 T4 路径严禁挂载 `--auto`，须人工确认合并。

## 预算与权衡线（PREFER）

- 控制面保持 Python 3.9+ 标准库零依赖与 Bash 3.2 兼容，bridge 保持仓内 vendoring 与 `UPSTREAM.sha256` 完整性校验。
- 常驻暴露 Skill 控制在 <= 4 个（收口为单一 `collab` skill），历史 `agent-relay memo` 5 原语仅作兼容保留（不新增常驻 MCP 工具），日常备忘统一走 `~/.agent-memos/<project>.md`。
- 三宿主清单（Claude / Codex / AGY）、`interface.json` 与 `bridge.sqlite` schema 10 保持同步一致。
- 改动后跑通全量 `bash scripts/validate.sh`（先在 `plugins/agent-relay/bridge` 确保依赖就绪）。
- 本文件严格 <= 15 条且 <= 40 行；可机械化进仓内检查器的条目落地后立刻出栈，满额强制一进一出。
