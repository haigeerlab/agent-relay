# agent-relay 运维、工具与进阶参考

[English](operations.en.md) | 简体中文

本文档承接原首页中的底层工具清单、长消息与身份生命周期细则、授权与通知机制、脚本/launchd 用法、插件与运行时升级/回滚/恢复、完整 6 步卸载流程、进阶环境变量及术语表。日常快速安装与基础传话请返回 [README.md](../README.md)。

## 10 个信箱工具

平时由 agent 根据自然语言自动选用；在权限弹窗、`claude-allow-rules` 和发件结果里会看到这些名字（Claude Code 里全名是 `mcp__agent-relay__<工具>`）。完整参数与返回值见[接口文档](collaboration-interface.md) §2.1。

| 工具 | 作用 |
|---|---|
| `bridge_register` | 注册本会话的名字，可选绑定唤醒（`wake`）；接管别人的名字要 `takeover`，重新启用退役的名字要 `reactivate` |
| `bridge_send` | 发消息：`replyTo` 回复某条、`expectsReply` 标成要回复的请求、`idempotencyKey` 防重发、`bodyFile` 从文件读正文 |
| `bridge_inbox` | 读收件箱（从旧到新，长消息分页）；本人读到才记为已读 |
| `bridge_ack` | 标记已处理，历史保留 |
| `bridge_outbox` | 我发出的消息处理到哪一步；带 `awaitingReply` 只列还在等回复的请求 |
| `bridge_agents` | 通讯录：每个会话的状态、未处理消息、欠的回复 |
| `bridge_sessions` | 本机运行中的 Claude 会话，以及“我是谁”（`whoami`） |
| `bridge_wake_status` | 唤醒记录；带 `messageId` 查某条消息的进度 |
| `bridge_thread` | 按线程看整段对话 |
| `bridge_wait` | 在当前这一轮里等新消息，或等某条消息出结果 |

## 日常进阶细节

- **长消息（`long-messages`）**：发送结果只回编号和长度，不回显正文；收件方一页读不完时，结果里的 `continue` 行写明下一次 `bridge_inbox` 的参数（`messageId`、`bodyOffset`），一段段读完即可，不需要 Bash。每页按大约 1.2 万个 token 控制，中文和英文都不会超过宿主的输出上限。
- **长正文或带 `$`、反引号、引号的正文**：先写进文件，再用 `bodyFile` 发，内容逐字节不变（绝对路径、自己的普通文件、不超过 256 KiB、UTF-8）。
- **“我在信箱里是谁”**：读取本会话的身份、宿主、会话标题和项目（`bridge_sessions` 的 `whoami`）。
- **名字接管与取消唤醒**：
  - 名字被一个已停止的旧会话占着时，先问“有哪些会话”确认 `stopped`，再说“接管这个名字”并明确同意，会话带 `takeover: true` 重新注册；占着它的 Claude 会话还在运行时会被拒绝（`holder-still-running`）。
  - 取消唤醒：说“取消唤醒”，会话以 `wake: null` 重新注册，排着还没送出的提醒一起取消，身份与消息都保留。
- **Antigravity（AGY）实时接听参数**：`bridge_register` 一律使用 `wake: null`（不传 `wake: "auto"`、`host` 或 `desktop`）；在 AGY 会话说“开启实时接听” / “接听 2 小时” / “继续接听” / “停止接听”时，会在后台挂起只读监听脚本 `<插件目录>/hooks/agy_inbox_watch.py`（默认 30 分钟、上限 2 小时，可用环境变量 `AGENT_RELAY_AGY_WATCH_TIMEOUT` 覆盖默认）。等待期 0 token，来信自动醒来读信并在全部 ack 后自动续听，未 ack 等审批的消息会停下等你确认；首次弹出权限时点一次 **Always Allow** 即可精确放行该脚本（见[宿主差异](host-differences.md) `H28`）。
- **退役身份（“退役 X 这个身份”）**：由你点名或确认清单后，agent 运行：
  `python3 -B <插件目录>/hooks/native_collaboration_retire.py --name <名字> --confirm-retire`（可加 `--note <说明>`）。
  若该身份仍有未确认（ack）消息则拒绝执行：已过期直发不算，**群发不会过期**，收到的群发都必须确认。会话自己不能退役身份；别的会话也不能替它 ack。被拒后三选一：
  1. 回到原会话说“查看联调消息，处理完确认”后再退役；
  2. 原会话已不在时，新开会话经你同意带 `takeover: true` 接管该名字，读完 ack 后再退役；
  3. 或等直发消息过期（默认 24 小时；群发不会过期，只能确认）。
  - 脚本身份使用 `~/.agent-relay/bin/agent-relay inbox <名字>` 读信、`ack <名字> --ids …` 确认。
- **复用已退役的名字**：直接注册会被拒绝；经你同意后带 `reactivate: true` 重新启用，或换新名字。
- **自检与版本**：
  - `python3 -B <插件目录>/hooks/native_collaboration_runtime.py doctor`：只读体检，有 fail 退出码为 1；
  - `python3 -B <插件目录>/hooks/native_collaboration_runtime.py probe`：用一次性临时数据测试运行时应答，不碰真实信箱；
  - `python3 -B <插件目录>/hooks/native_collaboration_runtime.py status`：只读报告运行时是否就绪；
  - `~/.agent-relay/bin/agent-relay --version`：查看运行时版本。

## 授权、权限与通知细则

- **被唤醒的会话按它自己的权限运行（`wake-any-mode`）**：被唤醒那一轮的操作完全由该会话自身设置决定，bridge 不改、不降、也不代批；Codex 用“帮我批准”或 Claude 用 auto 模式时，被唤醒轮次由会话自己的自动审查或分类器批复。Codex App 中的审批选择器只管你手动发起的那一轮，不写进 `config.toml`。
- **同宿主与跨宿主通道差异**：同宿主之间（Claude ↔ Claude、Codex ↔ Codex）默认走宿主自带通信、不经过信箱；需要消息编号、`expectsReply` 或宿主无原生通道时再走信箱。
- **权限与项目信任**：
  - Claude Code 首次打开项目的信任弹窗默认预选 `"No, exit"`，需先选中 `"Yes"`；
  - Codex 已有安装可用 `python3 -B <插件目录>/hooks/native_collaboration_adapters.py install-codex --approve-mailbox-tools` 补写 10 张审批表（`[mcp_servers.agent_relay.tools.<工具>]`，只列出本次补上的表）；
  - 可用 `python3 -B <插件目录>/hooks/native_collaboration_adapters.py claude-allow-rules` 生成 10 条精确规则，按需手动加进 `~/.claude/settings.json` 或项目级 `.claude/settings.json` 的 `permissions.allow`（`mcp__agent-relay__bridge_*`）。agent-relay **不会自动修改**项目或全局权限。
- **通知、隐私与等待列表**：
  - Claude 等授权、Codex 收不到、Claude 停了送不进去时，本机最多弹 1 条通知。
  - Codex 收不到的通知正文包含**消息开头最多 60 字的单行预览**（会出现在锁屏和共享屏幕上）。在 `~/.agent-relay/runtime/mailbox/` 放 `notify-preview.off` 文件则只显示编号，放 `notify.off` 完全关闭通知。详见[通知与投递细节](notifications.md)。
  - 在任意会话问“有哪些等 Codex 处理的消息”，或运行 `doctor` 查看 `codex-waiting`，可查看等待列表。
- **不保证“恰好送达一次”**：单发消息投递状态为 `queued`、`sending`、`accepted`、`failed`、`unknown`、`expired`；超过时限（默认 24 小时）标为 `expired`。排队上限、`idempotencyKey` 和回复规则见[通知与投递细节](notifications.md#投递)与[接口文档](collaboration-interface.md) §6。

## 脚本与 launchd

脚本和 launchd 任务（PATH 只有 `/usr/bin:/bin`、读不了用户文稿目录）通过 `~/.agent-relay/bin/agent-relay` 读写信箱（由 `install`/`upgrade` 生成并写死 node 与运行时绝对路径）。`agents`、`outbox <名字>`、`sessions` 只读；`send`、`inbox`、`ack` 仅限用户确认登记的脚本身份（`send` 从 `--body-file` 或标准输入读正文，`inbox` 读到即记已读）：

```bash
~/.agent-relay/bin/agent-relay register-script-identity my-patrol --confirm
printf '巡检发现 #12 未处理' | ~/.agent-relay/bin/agent-relay send --from my-patrol --to some-agent
~/.agent-relay/bin/agent-relay inbox my-patrol            # 读取消息与回复（含群发），读到即记已读
~/.agent-relay/bin/agent-relay ack my-patrol --ids 12,15  # 处理完确认
~/.agent-relay/bin/agent-relay memo from-msg 12           # （已弃用，仅兼容保留；日常本地备忘请直接记入 ~/.agent-memos/<project>.md）
```

脚本身份不会被唤醒：消息停在 `queued` 直到脚本运行 `inbox`，超时会过期。脚本可带 `--expects-reply` 发请求，并用 `send --reply-to <编号>` 回复。命令清单与退出码见[接口文档](collaboration-interface.md) §2.4。

## 更新插件与升级运行时

### 更新插件

Claude Code 会话在启动时固定插件与工具定义；更新后必须**新开一个会话**，否则传递新参数会被拒（`expected boolean`）。Codex 更新后需 **⌘Q 完全退出 ChatGPT 应用再重开**。

- **从本地克隆装的**：`git -C <克隆> pull --ff-only` 后新开会话即可；再用 `claude plugin marketplace update agent-relay-marketplace` 与 `claude plugin update --scope user agent-relay@agent-relay-marketplace` 刷新用户级版本号标签。Codex 重新执行 `codex plugin add agent-relay@agent-relay-marketplace`。
- **从 GitHub 装的**：先 `claude plugin marketplace update agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`（不带 `--scope` 只改当前目录），之后新开会话。
- **Antigravity（AGY）**：重新执行 `agy plugin install <本地克隆>/plugins/agent-relay` 刷新副本并重开会话（目录软链直接重开生效）。若曾从 `migrated-settings` 迁移，停用重复的旧 `relay` MCP。
- **`doctor` 对历史记录的处理**：`doctor` 核对新会话实际加载的 `plugin.json`。版本标签过时时只列出清理命令（如 `claude plugin uninstall --scope local`），不自动执行；目录已删的记录不告警，也不列出（仅计数）；project scope 的记录只给说明、不给命令，以免改动目标仓 `.claude/settings.json`。

### 升级、回滚与中断恢复

**先更新所有宿主的插件，再升级运行时**（新版 bridge 会将邮箱升级到 schema 10；旧版插件钩子读不了新 schema）。

1. **停止旧 bridge**：关掉所有 Claude Code 会话并 ⌘Q 退出 ChatGPT 应用（或运行 `pkill -TERM -f "[a]gent-relay/runtime/dist/server.js"` 后再 ⌘Q 重开 ChatGPT），用 `pgrep -fl "agent-relay/runtime/dist/server.js"` 确认无输出。
2. **执行升级**：`status` 报 `bridge.current: false` 时，运行：
   ```bash
   python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm
   ```
   自动备份邮箱至 `~/.agent-relay/backups/<时间>/`，旁路构建后切换，旧目录保留为 `runtime.previous-<时间>`。完成后重开会话并重新用原名注册，再跑 `doctor` 检查 `codex-restart`（CLI `codex` 会话也需重启）。
3. **回滚**：关掉所有会话后运行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py rollback --confirm`（当前版保留为 `runtime.rolled-back-<时间>`）。若需兼容更早插件，必须连插件一起回滚或从备份恢复邮箱（之后新消息会丢失）。
4. **中断恢复**：升级/回滚中途被打断导致 `~/.agent-relay/runtime-swap.json` 残留时，`status` 报 `interrupted`、`doctor` 报 fail，关掉所有会话后运行：
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py recover --confirm`（回到切换前版本，失败半成品保留为 `.runtime-*-failed-<时间>`）。以上保留目录确认无误后需手动清理。

## 完整卸载（6 步）

消息历史默认保留，完整流程另见 [collaboration-guide.md](../plugins/agent-relay/references/collaboration-guide.md)：

1. 关掉所有正在使用信箱的会话（Claude 需关掉**全部** Claude Code 会话）。
2. 运行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py doctor` 查看已接入宿主。
3. **在终端里**移除宿主配置（先自动备份原文件至 `~/.agent-relay/backups/<UTC 时间>/host-config/`，含凭据请自行删除）：
   - `python3 -B <插件目录>/hooks/native_collaboration_adapters.py uninstall-codex --confirm-uninstall`
   - `python3 -B <插件目录>/hooks/native_collaboration_adapters.py uninstall-claude --confirm-uninstall`（若有 Claude 会话仍开着，会保留 0.4.0 旧版 7 条禁用规则并打印供终端执行的命令）。
4. 移除运行时：`python3 -B <插件目录>/hooks/native_collaboration_runtime.py uninstall --confirm`（保留 `mailbox/` 与 `data/`）。
5. 卸载插件：`claude plugin uninstall agent-relay@agent-relay-marketplace`、`codex plugin remove agent-relay@agent-relay-marketplace`、`agy plugin uninstall agent-relay`。
6. 再跑一次 `doctor` 确认宿主未接入、运行时已卸载。若不再需要消息历史，自行删除 `~/.agent-relay/`（旧 `codex-gate.off` 可一并删除）。

## 进阶环境变量

- **`BRIDGE_IDLE_HOLD_MS`**：接口 2.14 起，发给空闲 Claude 会话的免回复提醒可暂存至收件方活跃或临近过期一起送出；该变量以毫秒设空闲阈值（默认 60 分钟，设 `0` 关闭）。
- **`AGENT_RELAY_HOME`**：替换默认状态目录 `~/.agent-relay/`（必须为**绝对路径**）。由于接入宿主时会把当时的绝对路径写入宿主配置，更改该变量后须在新目录下重新安装运行时并重新接入宿主。

## 术语表

| 术语 | 意思 |
|---|---|
| 宿主 | 会话跑在哪个应用里：Claude Code（CLI 或桌面应用）、Codex（ChatGPT 应用或 CLI）或 Antigravity（AGY） |
| 信箱 | 本机的一个私有 SQLite 邮箱，所有经 agent-relay 的消息都存在这里，在 `~/.agent-relay/runtime/mailbox/` |
| bridge | 每个会话里连着信箱的那个 MCP 服务（`agent-relay`），提供 10 个 `bridge_*` 工具，负责投递和唤醒 |
| 运行时 | `~/.agent-relay/runtime/` 下构建好的 bridge 程序和信箱；`install`／`upgrade` 管它 |
| 身份 | 会话在信箱里注册的名字；归注册它的会话所有，用完可以退役 |
| 唤醒绑定 | 把身份绑到当前会话（`wake`），有信来时 bridge 叫醒这个会话；默认不绑 |
| 脚本身份 | 用户在终端登记、给脚本和 launchd 用的身份，用 CLI 发信、读收件箱、确认，不会被唤醒 |
| 投递状态 | 一条单发消息走到哪一步：`queued`、`sending`、`accepted`、`failed`、`unknown`、`expired` |
| `held` | Claude Code 把发给某个会话的提醒扣住了（例如会话刚启动或处于 Bypass permissions） |
| `expectsReply` | 发件方把消息标成“要回复的请求”；收件方处理完要用 `replyTo` 回复，只 ack 不算 |
| `not-loaded` | Codex 任务所在的 ChatGPT 应用这次启动后还没打开过它 |
