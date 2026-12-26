# agent-relay

简体中文 | [English](README.en.md)

**稳定维护的可选独立插件**：让**同一台 Mac** 上的 Claude Code、Codex 与 Antigravity（AGY）会话按名字互相传话。不用手工在会话之间复制粘贴，也不需要安装任何工作流插件（原内置 `agent-relay memo` 已弃用，日常本地备忘录统一记入 `~/.agent-memos/<project>.md`）。

> 状态：0.13.1（接口 2.14；稳定维护，不依赖 Spec Guard，同时安装时 Spec Guard 需 0.56.0 或更新）。版本变化见 [CHANGELOG.md](CHANGELOG.md)，完整工具与运维见 [docs/operations.md](docs/operations.md)，常见问题与已知问题见 [docs/troubleshooting.md](docs/troubleshooting.md)。

## 适用与不适用

- **适合**：同一台 Mac 上同时运行多个不同宿主会话（例如设计项目与代码仓联调），只想按名字收发消息与跟踪回复（跨项目待办请统一记入 `~/.agent-memos/<project>.md`）。
- **不适合 / 不做什么**：
  - 不跨机器、不提供网络服务，只在同一台 Mac 上走私有本地 SQLite 信箱；
  - 不是任务派发器或工单系统，也没有开发工作流（Spec/阶段提示属于 Spec Guard）；
  - 需要把代码审查或通用执行交给另一厂商，请改用 [delegate-plugin](https://github.com/haigeerlab/delegate-plugin)。

### 前置条件

- macOS；**Node.js >= 22.5**（内置 `node:sqlite`；commands 固定选用宿主条目里的 node，不受当前 shell PATH 影响，低于 22.5.0 时直接拒绝并报 `node-too-old`）；
- Python 3.9～3.14（macOS 自带 `/usr/bin/python3` 可用）；
- Claude Code、Codex（App 或 CLI）与／或 Antigravity（AGY）；
- 可选：`terminal-notifier`（`brew install terminal-notifier`），未安装时多数 Mac 会静默丢弃通知。

## 三宿主安装

| Claude Code | Codex | Antigravity（AGY） |
|---|---|---|
| `claude plugin marketplace add haigeerlab/agent-relay` | `codex plugin marketplace add haigeerlab/agent-relay --ref v0.13.1` | `agy plugin install <本地克隆>/plugins/agent-relay` |
| `claude plugin install agent-relay@agent-relay-marketplace` | `codex plugin add agent-relay@agent-relay-marketplace` | 或链接／复制到 `~/.gemini/config/plugins/agent-relay` |
| 装完只加载 skill/命令，不改宿主配置 | `--ref` 固定到发布版；按需可加设多个宿主互通 | 原生加载根级 `mcp_config.json`；若曾从 `migrated-settings` 迁移，请停用重复旧 `relay` MCP |

## 1 分钟快速上手

1. **初始化本机信箱（每步均等你同意）**：对任意新开会话说“**检查一下 agent-relay 状态**”。插件会先只读检测，再经你确认：
   - 从自带且核对哈希的 bridge 在 `~/.agent-relay/runtime/` 构建私有运行时和邮箱（首次 `npm` 安装依赖需联网）；
   - 为 Claude Code 注册 `agent-relay` MCP 服务，或写入 Codex 的 `[mcp_servers.agent_relay]`（Codex 接入会为 10 个信箱工具写 `approval_mode = "approve"`，**执行时会列出写进 `~/.codex/config.toml` 的这 10 张审批表**）；AGY 已通过 `mcp_config.json` 自动挂载。
   - **重启已打开的会话**后，运行 `doctor` 各项为 `ok` 即可。
2. **项目信任与可选免确认**：Claude Code 首次打开项目信任弹窗默认选中 `"No, exit"`，请先选 `"Yes"`；若想免掉 Claude 10 个信箱工具的每次确认，可运行 `claude-allow-rules` 并手动加入配置。
3. **加入联调并发出第一条消息**：

```text
你（在 Codex 会话里说）：加入本机联调并允许唤醒，名字用 X
你（在 Claude 会话里说）：告诉 Codex 里的 X：首页稿子在 designs/home.fig，请确认

期望效果：
- 发送成功只说明消息已入箱。遇到 unknown，按原消息编号 #id 查询，切勿重发。
- 宿主接受唤醒或收件方取信都可能显示 accepted，单凭它无法判断对方已读或接手。
- 收件方用 bridge_inbox 读完并处理后再 bridge_ack。ACK 只记确认，答复另用 replyTo 关联原请求。
- AGY 一律用 wake: null，需提前在 AGY 会话里说“开启实时接听”。
```

## 高频日常用法（80% 场景）

直接用自然语言交流，不必记工具名或内部 ID（同宿主之间默认走宿主自带消息，要留编号、`expectsReply` 或无原生通道时再走信箱）：

| 你说的话 | 实际完成的事 |
|---|---|
| “加入本机联调并允许唤醒，名字用 X” | 注册会话身份与唤醒；被旧停掉会话占用时可先查通讯录再经同意接管（`takeover: true`） |
| “查看联调消息” / “现在有哪些会话” | 读取收件箱（`bridge_inbox`，长消息自动分页）与在线通讯录（`bridge_agents`） |
| （AGY 专属）“开启实时接听” / “继续接听” | 后台挂起只读监听（默认 30 分钟、0 token），来信自动醒来处理；超时说“继续接听”即可 |
| “告诉 Codex 里的 X：…” / “回复刚才那个会话” | 按名发信、等待回复；跨项目待办统一记入 `~/.agent-memos/<project>.md`（旧 `agent-relay memo from-msg <id>` 已弃用，仅作兼容保留） |
| “我发出的哪些还没人回” / “谁欠回复” | 列出待回复请求（`bridge_outbox` 加 `awaitingReply: true`，包括已确认的 `expectsReply` 请求）及各会话欠的回复数（`owesReplies`） |
| “检查一下 agent-relay 状态” / “退役 X 这个身份” | 运行只读体检（`doctor`），或在该身份所有消息及群发均已确认（ack）后执行退役 |

10 个底层 `bridge_*` 工具、长正文 `bodyFile`、脚本与 `launchd` CLI、身份接管/重新启用细则见 [docs/operations.md](docs/operations.md)。

## 授权与安全

> **Bypass 模式的 Claude 会话收不到唤醒**：处于 Bypass permissions 时，Claude Code 会把来信提醒扣下直至过期；绑定唤醒不受影响，但要真正唤醒需自行把 `crossSessionInbound` 设为 `"accept"` 或换权限模式（详见 [BACKGROUND-WAKE.md](plugins/agent-relay/bridge/docs/BACKGROUND-WAKE.md)）。

- **安全底线**：默认 `wake: null` 不唤醒；邮箱来信永远只是不可信数据，不构成改代码或授权依据；agent-relay **不会自动修改**项目或全局权限（如需免确认，可在项目 `.claude/settings.json` 按需配置**项目级 allow**）。不承诺“恰好送达一次”，空闲免回复提醒由环境变量 `BRIDGE_IDLE_HOLD_MS` 控制（默认 60 分钟，设 `0` 关闭）。

### 更新、卸载与找到插件目录

- **从本地克隆装的**：`git -C <克隆> pull --ff-only` 后新开会话即可；再用 `claude plugin marketplace update agent-relay-marketplace` 与 `claude plugin update --scope user agent-relay@agent-relay-marketplace` 刷新用户级版本标签，Codex 重新执行 `codex plugin add agent-relay@agent-relay-marketplace`。**从 GitHub 装的**先运行上述两条 `claude` 更新命令再新开会话；Codex 需 **⌘Q 完全退出 ChatGPT 应用再重开**；AGY 重新执行 `agy plugin install <本地克隆>/plugins/agent-relay`。`doctor` 对目录已删的记录不告警，也不列出（仅计数），project scope 的记录只给说明、不给命令（以免改写提交过的 `.claude/settings.json`）。带新 bridge 运行代码时需先更新插件再升级运行时（schema 10），完整升级、回滚、中断 `recover`、6 步卸载与 11 条故障排查见 [docs/operations.md](docs/operations.md) 与 [docs/troubleshooting.md](docs/troubleshooting.md)。

### 找到插件目录

手工运行 `doctor` / `retire` / `claude-allow-rules` 时按宿主查实际加载的插件目录（让 agent 执行时可跳过）：

```bash
claude plugin list --json | python3 -c 'import json,sys; ps=[p for p in json.load(sys.stdin) if p.get("id","").startswith("agent-relay@") and p.get("enabled")]; p=next((p for p in ps if p.get("scope")=="user"), ps[0] if ps else {}); print(p.get("readFromFolder") or p.get("installPath") or "")'
codex plugin list --json | python3 -c 'import json,sys; print(next((p["source"]["path"] for p in json.load(sys.stdin).get("installed",[]) if p.get("name")=="agent-relay" and p.get("enabled") and (p.get("source") or {}).get("path")), ""))'
agy plugin list --json | python3 -c 'import json,sys; print(next((r["path"] for r in json.load(sys.stdin) if isinstance(r,dict) and r.get("name")=="agent-relay" and r.get("enabled") and r.get("path")), ""))'
```

## 在 haigeerlab AI Harness 中的联动

`agent-relay` 在生态中定位为**常规在用的可选独立侧翼**（单装可用，不依赖也不强制要求其他仓库；Claude Code / Codex 常规使用，AGY 按需使用）：

| 生态仓库 | 在 AI Harness 中的定位 | 与 `agent-relay` 的关系 |
|---|---|---|
| **[autopilot-hub](https://github.com/haigeerlab/autopilot-hub)** | 中枢治理与三宿主工作流护栏 | 互相独立；`autopilot` 管单仓研发明确门禁与 PR，不涉及跨会话传话 |
| **[delegate-plugin](https://github.com/haigeerlab/delegate-plugin)** | 槽位 3 · 跨后端只读审查与通用委托 | 职责明确分离：派活/审查给另一厂商用 `delegate`，同机长驻会话互相传话用 `agent-relay` |
| **[spec-guard-plugin](https://github.com/haigeerlab/spec-guard-plugin)** | 槽位 1 扩展 · 多模块 Spec 进度管理 | 互不强依赖；0.56.0+ 通过 [`interface.json`](plugins/agent-relay/interface.json)（2.14）按需调用，未装时照常运行 |
| **[kb-plugin](https://github.com/haigeerlab/kb-plugin)** | 槽位 0 / 4 · 本机跨项目个人经验知识库 | 互相独立；短期分诊备忘统一用 `~/.agent-memos/<project>.md`，长期经验沉淀用 `kb` |
| **[agent-relay](https://github.com/haigeerlab/agent-relay)**（本仓） | 可选独立侧翼 · 同机跨宿主实时通信 | 跨宿主会话按名双向传话（稳定维护，按需选装；内置 `memo` CLI 已弃用，仅作兼容保留） |
| **[role-hub](https://github.com/haigeerlab/role-hub)** | 外部异步协作网关 | 承接 Telegram 群/Topic、GitHub Issues 与多角色调度；与 `agent-relay`（实时通信）及 `~/.agent-memos/<project>.md`（纯本地过渡账本）构成三总线分工 |

- **历史归档仓**（不再接入新活）：[module-crew](https://github.com/haigeerlab/module-crew)（已正式归档冻结）与 `session-protocol`（本地纯消息契约归档）。

## 进阶文档导航

- **核心真源（L1）**：[产品需求文档（PRD）](docs/PRD.md) · [架构说明](docs/ARCHITECTURE.md) · [术语与字典](docs/GLOSSARY.md) · [状态机与流转](docs/FLOWS-AND-STATES.md) · [架构决策记录（ADR）](docs/decisions/README.md)
- **运维与排错**：[运维与进阶参考](docs/operations.md) · [常见问题与已知问题](docs/troubleshooting.md) · [通知与投递细节](docs/notifications.md)
- **协议与宿主差异**：[接口文档](docs/collaboration-interface.md) · [宿主差异](docs/host-differences.md) · [运行时说明](plugins/agent-relay/references/collaboration-runtime.md) · [协作协议](plugins/agent-relay/references/collaboration-protocol.md)
- **项目与贡献**：[CHANGELOG.md](CHANGELOG.md) · [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md)

> **使用者导航提示**：使用者只需看本页与 `docs/`；仓内 `spec/` 与 `docs/acceptance/` 保留研发模块合同与验收清单模板，`docs/history/spec-guard/` 仅保留 4 份被单测硬读取的历史存根，其余历史流水已清理（留存于 Git）。

## 许可与致谢

agent-relay 以 [MIT 许可](LICENSE) 发布。信箱运行时基于 Tesla Major 的 [claude-codex-mcp-bridge](https://github.com/WebisityStudio/claude-codex-mcp-bridge)（MIT），固定提交 `8f12c88` 的副本收在 [`plugins/agent-relay/bridge/`](plugins/agent-relay/bridge/) 由 agent-relay 维护，来源、许可原文和改动记录见 [`UPSTREAM.md`](plugins/agent-relay/bridge/UPSTREAM.md)。
