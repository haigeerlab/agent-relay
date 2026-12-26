# Changelog

## [Unreleased]

## [0.13.2] - 2026-12-27

**运行时不用升级，更新插件并新开会话即可。** 接口保持 2.14，信箱 schema 保持 10。

- `collab` 技能和使用指南说明如何区分入箱、唤醒、取信、确认与关联答复，以及如何核对接手承诺和交付结果（#250）。
- 此版本包含此前合入的工作流引用更新（#249）。

### 从 0.13.1 升级

1. Claude Code 用户如从本地克隆安装，先执行 `git -C <克隆> pull --ff-only`。再执行 `claude plugin marketplace update agent-relay-marketplace` 和 `claude plugin update --scope user agent-relay@agent-relay-marketplace`。
2. Codex 用户如已固定市场版本，将 `~/.codex/config.toml` 中 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改为 `"v0.13.2"`，再执行 `codex plugin marketplace upgrade agent-relay-marketplace` 和 `codex plugin add agent-relay@agent-relay-marketplace`。
3. Antigravity（AGY）用户执行 `agy plugin install <本地克隆>/plugins/agent-relay`。

## [0.13.1] - 2026-12-26

**接口保持 2.14，信箱 schema 保持 10；`#229` 仅清理 `bridge/src/server.ts` 6 行未使用的死函数（无行为变化，无需迁移数据库；若 `doctor` 提示 `bridge.current` 变动，可按需运行 `upgrade --confirm` 刷新运行时，普通用户更新插件并新开会话即可）。**

- **收敛 `collab` Skill 与指南口径**（`#234` / `#240` / `#244`）：标明旧 `agent-relay memo` 弃用，跨项目本地备忘录统一归口 `~/.agent-memos/<project>.md`。
- **清理遗留死代码与旧钩子**（`#228` / `#229`）：删除未使用的 `hooks/defect_guard.py` 与 `bridge/src/server.ts` 6 行死函数，同步 `bridge/UPSTREAM.sha256` 与三宿主文档。
- **工程护栏与 CI 升级**（`#233` / `#241` / `#242` / `#243` / `#245`）：接入 `.harness/manifest.json`、迁移 `autopilot v2`、CI 切换 `ubuntu-24.04`、隔离 `test_host_backup` 外部进程依赖并标准化 L1 文档体系。

### 从 0.13.0 升级

1. Claude Code：`git -C <克隆> pull --ff-only`，然后执行 `claude plugin marketplace update agent-relay-marketplace` 与 `claude plugin update --scope user agent-relay@agent-relay-marketplace`。
2. Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改为 `"v0.13.1"`，然后执行 `codex plugin marketplace upgrade agent-relay-marketplace` 与 `codex plugin add agent-relay@agent-relay-marketplace`。
3. Antigravity（AGY）：运行 `agy plugin install <本地克隆>/plugins/agent-relay` 更新已安装副本并重开会话。

## [0.13.0] - 2026-12-15

**bridge 有改动（新增 v10 极简本地备忘录表与 5 个 CLI 原语），要 `upgrade --confirm` 升级运行时；信箱 schema 9 → 10；接口保持 2.14。**

- **新增 v10 极简本地备忘录表与 5 个 CLI 原语**（`#223`）：在 `bridge` 数据库新增 `memos` 表（schema 9 → 10），提供 `memo add/list/note/close/from-msg` 5 个纯 CLI 原语用于跨项目记录与闭环跟进，更新 `ROLLBACK_CAVEAT` 说明。
- **精简常驻 Skill 至 2.5KB 并移除委派与路由子系统**（`#224`）：删除 `session-delegation`、`session-routing`、`collaboration-ops` 常驻 Skill 及 `state_migration.py` 等委派路由代码，统一收敛为单 `collab` Skill（`<=2.5 KB`），并将安装指南下沉至 `references/collaboration-guide.md`。
- **新增 AGY 按需只读信箱监听脚本与使用说明**（`#222`）：补充 Antigravity（AGY）侧按需监听脚本与指南。
- **升级 `autopilot-hub` 工作流钉刺至 `6670ce8`**（`#225`）：同步 `.github/workflows/` 钉刺并更新 `test_ci_workflow.py` 校验 `uses:` 与 `hub_ref:` 一致。

### 从 0.12.0 升级

bridge 的运行时文件有改动，需按常规流程关闭正在使用信箱的会话或结束 bridge 后执行 `upgrade --confirm` 升级运行时并迁移信箱 schema 9 → 10（升级前会自动备份）：

1. Claude Code：`git -C <克隆> pull --ff-only`，然后执行 `claude plugin marketplace update agent-relay-marketplace` 与 `claude plugin update --scope user agent-relay@agent-relay-marketplace`。
2. Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改为 `"v0.13.0"`，然后执行 `codex plugin marketplace upgrade agent-relay-marketplace` 与 `codex plugin add agent-relay@agent-relay-marketplace`。
3. Antigravity（AGY）：运行 `agy plugin install <本地克隆>/plugins/agent-relay` 更新已安装副本。
4. 运行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm` 升级本机运行时，然后重启各宿主会话。

## [0.12.0] - 2026-12-08

**运行时不用升级，更新插件并新开会话即可；接口 2.14、信箱 schema 9、委派库 schema 3 均不变。**

- **新增第一版 Antigravity（AGY）原生插件支持**（`#216`）：新增 `plugins/agent-relay/.antigravity-plugin/plugin.json`、插件根目录 `plugins/agent-relay/mcp_config.json` 与 `plugins/agent-relay/hooks/agy_mcp_server.py`，更新 `skills/` 根目录解析逻辑并在 `docs/host-differences.md` 登记 `H28`。`bridge/` 运行时文件未作改动，版本保持 `0.11.0`。
- **文档与授权规则同步**：共享段与 README 落地「职责边界」（`#215`），共享段落地自动驾驶模块 1 长期授权（`#214`）。

### 从 0.11.0 升级

运行时没有改动，无需运行 `upgrade --confirm`；直接更新对应宿主的插件并重开会话即可：

1. Claude Code（从本地克隆装的）：`git -C <克隆> pull --ff-only`，然后执行 `claude plugin marketplace update agent-relay-marketplace` 与 `claude plugin update --scope user agent-relay@agent-relay-marketplace`。
2. Codex（固定版本市场）：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改为 `"v0.12.0"`，然后执行 `codex plugin marketplace upgrade agent-relay-marketplace` 与 `codex plugin add agent-relay@agent-relay-marketplace` 并重启会话。
3. Antigravity（AGY）：运行 `agy plugin install <本地克隆>/plugins/agent-relay` 更新已安装副本并重开会话（停用 `migrated-settings` 中重复的旧 `relay` MCP）。

## [0.11.0] - 2026-11-26

**bridge 有改动，要 `upgrade --confirm` 升级运行时；接口 2.13 → 2.14（只增加内容：`pendingReason` 新增 `idle`，`bridge_send` 新增提醒，CLI `send` 新增 `--wake`）；信箱 schema 8 → 9（`wake_jobs` 加一列 `explicit_wake`）。回滚要连插件一起回滚：0.10.x 的钩子只认到 schema 8。**

- **攒住发给空闲 Claude 会话的免回复提醒**（模块 `idle-wake-batching`）。消息照常入箱，省略 `wake` 时提醒可随下次唤醒送出。发件箱和唤醒状态会显示 `idle`，需要立即唤醒可显式传 `wake: true` 或用 `send --wake`。Codex 收件方沿用现有唤醒规则。接口升至 2.14，信箱 schema 8 → 9。bridge 有改动，要 `upgrade --confirm` 升级运行时。新旧版本混用时，旧 bridge 可能在 1 小时后作废攒住的提醒（消息仍在收件箱），而且在这 1 小时内，只剩旧 bridge 时，同一收件方后面的提醒会被攒住的那条挡住，所以升级后请尽快重启各会话。回滚如需恢复 schema 8，可使用升级前的信箱备份。

- bridge 的版本号随运行时改动抬到 0.11.0，`agent-relay --version` 和 MCP 的 `serverInfo.version` 报 0.11.0。

### 从 0.10.1 升级

bridge 的运行时文件有改动，要升级运行时（步骤见 README“更新插件”“升级运行时”）；信箱 schema 8 → 9，升级时自动迁移并留备份。

1. 把主克隆快进到 v0.11.0：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.11.0"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. **升级运行时**：关掉所有用到信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`。
5. Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开，然后新开 Claude Code 和 Codex 会话。升级后尽快重启所有会话：还在跑 0.10.x
   bridge 的会话最多会把同一收件方后面的提醒挡 1 小时。
6. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.11.0，`runtime` 为 ok）；
   `~/.agent-relay/bin/agent-relay --version` 应报 0.11.0。
7. 要马上叫醒一个空闲已久的会话时，`bridge_send` 显式写 `wake: true`（CLI 用 `--wake`）；不想攒时设 `BRIDGE_IDLE_HOLD_MS=0`。

## [0.10.1] - 2026-11-26

**bridge 有改动，要 `upgrade --confirm` 升级运行时；接口 2.12 → 2.13（`bridge_outbox` 新增可选参数 `includeStale` 和结果字段 `hiddenStale`，默认不再列出已过期或收件方已退役的消息）；信箱 schema 8 不变，回滚到 0.10.0 不用动信箱。**

- **发件箱过期消息筛选**（模块 `outbox-stale-filter`）：`bridge_outbox` 默认不再列出已过期或收件方已退役的消息，`includeStale` 可列回，`hiddenStale` 给出计数；接口升至 2.13，信箱 schema 8 不变。bridge 有改动，要 `upgrade --confirm` 升级运行时。

- bridge 的版本号随运行时改动抬到 0.10.1，`agent-relay --version` 和 MCP 的 `serverInfo.version` 报 0.10.1。

### 从 0.10.0 升级

bridge 的运行时文件有改动，要升级运行时（步骤见 README“更新插件”“升级运行时”）；信箱 schema 不变。

1. 把主克隆快进到 v0.10.1：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.10.1"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. **升级运行时**：关掉所有用到信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`。
5. Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开，然后新开 Claude Code 和 Codex 会话。
6. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.10.1，`runtime` 为 ok）；
   `~/.agent-relay/bin/agent-relay --version` 应报 0.10.1。
7. 还要看已过期或收件方已退役的旧消息时，`bridge_outbox` 带 `includeStale: true`；它们只是默认不列，没有删除。

## [0.10.0] - 2026-11-26

**bridge 有改动，要 `upgrade --confirm` 升级运行时；接口 2.11 → 2.12（只增加内容：`bridge_register`、`bridge_agents` 新增可选字段 `desktop`）；信箱 schema 7 → 8（agents 表加两列）。回滚要连插件一起回滚：0.9.x 的钩子只认到 schema 7。**

- **暂停 Claude 会话的统一提示与回到会话入口**（模块 `paused-session-link`）：`bridge_register` / `bridge_agents` 新增 `desktop`，离线通知在记录 link 且装有 terminal-notifier 时可点击打开会话，并补充手动唤醒说明；接口升至 2.12，信箱 schema 8，升级运行时需 `upgrade --confirm`。

- `scripts/validate.sh` 新增 `--quick`：按本分支改动只运行关联的 hooks 测试和 bridge 检查，无法可靠映射时自动退回全量；全量校验末尾增加最慢五项耗时。

- **autopilot-hub 钉住 b34560f8d398cd946f2fc3f0cd7526d336f59a01 并对齐 CI 模板**：准入与降级工作流改为任务级最小权限；插件校验改在 `git archive` 导出副本中使用 Claude Code 2.1.321 和 hub 的 `rules/frontmatter.py`（取代下一条里的 `scripts/check_frontmatter.py`，该脚本已删除）；新增 report 模式的 rules 任务、`release-tag` 工作流，并让「CI required」接受被跳过的规则任务。PR 的 `edited` 事件（改标题或正文）也重跑整套 CI，让规则重新检查标题（hub#69）。

- **CI 按插件开发规范 v1.2 补齐**（只改仓库的 CI，插件本身不变）：新增汇总任务「CI required」，`if: always()`、依赖其余
  全部任务，任何一个没成功就失败，今后主干只需把它设为必需检查（C1）；新增 Linux 任务，用钉死版本的 Claude Code CLI 跑
  `claude plugin validate --strict`（插件目录和 marketplace，警告也算失败），再用 `scripts/check_frontmatter.py` 查每个
  skill、command、agent 的 frontmatter 是合法 YAML，skill 和 agent 有 `name`、`description`，command 有 `description`——
  CLI 不检查 YAML 能否解析（C7）；workflow 顶层改为 `permissions: {}`，各任务只拿 `contents: read`（C8）；新增
  `.github/dependabot.yml`，只更新 GitHub Actions，每月一次，新版本冷却 7 天（C9）；macOS 任务在检查之后跑
  `git diff --exit-code`，检查改动了已跟踪文件就失败（C10）。`.gitignore` 加 `__pycache__/`。

- bridge 的版本号随运行时改动抬到 0.10.0，`agent-relay --version` 和 MCP 的 `serverInfo.version` 报 0.10.0。

### 从 0.9.6 升级

信箱 schema 变成 8，bridge 的运行时文件有改动，要升级运行时（步骤见 README“更新插件”“升级运行时”）。**先更新插件，再升级运行时**：
0.10.0 的钩子同时认 schema 7 和 8，中间这段时间不会拦住会话；反过来先升运行时的话，0.9.6 的钩子读不了 schema 8。

1. 把主克隆快进到 v0.10.0：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.10.0"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. **升级运行时**：关掉所有用到信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`。
5. Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开，然后新开 Claude Code 和 Codex 会话。
6. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.10.0，`runtime` 为 ok）；
   `~/.agent-relay/bin/agent-relay --version` 应报 0.10.0。
7. 想让离线通知能点开某个 Claude 桌面会话：在那个会话里重新加入信箱（`bridge_register`，按 collab 技能先取自己的
   `get_session("self")`），它的链接和标题才会记下。不重新加入也照常收发，只是通知点了不跳转、提示里没有标题。

## [0.9.6] - 2026-11-20

**bridge 有改动，要 `upgrade --confirm` 升级运行时；接口 2.10 → 2.11（只增加内容：脚本命令 `inbox`、`ack`）；信箱 schema 7 不变。**

- **脚本身份能读收件箱和确认了**（模块 `script-inbox-ack`，D271–D275，账本 99V3EDK）：运行时 CLI 新增
  `~/.agent-relay/bin/agent-relay inbox <脚本身份>`（输出与 `bridge_inbox` 相同，读到即记已读，参数 `--from-agent`、
  `--thread`、`--after-id`、`--include-acknowledged`、`--include-expired`、`--limit`、`--max-chars`、`--max-body-chars`，
  长消息用 `--message-id N --body-offset M` 分段读）和 `ack <脚本身份> --ids 12,15`（输出与 `bridge_ack` 相同，直发和群发都能
  确认）。只代表脚本身份：给会话身份的名字明确拒绝，说明只有它自己的会话能读和确认；会话照旧不能代脚本身份确认。
  原来发给脚本身份的消息只能等过期，群发永不过期，收过群发的脚本身份就永远退役不了。发给脚本身份时的提示改为说明
  脚本下次运行 `inbox` 才读到。README 中英文的退役说明改正：群发不会过期，必须确认。**接口 2.11（`interface.json` 加
  `inbox`、`ack`），信箱 schema 7 不变；改了运行时，要 `upgrade --confirm`。**

- **doctor 对目录已删的 project scope 记录给对删法**（模块 `post-090-docs`，D269，账本 M04WZ94 第 2 条）：这类记录在目录删后
  仍留在 `installed_plugins.json` 里；说明原来一律写 `--scope local`，对它会失败。现在按记录的 scope 给
  `claude plugin uninstall --scope local …` 或 `--scope project …`（重建空目录后在里面跑，不会写出任何文件）。只改 hooks，运行时不用升级。

- **Claude 回执的回归测试**（D270，账本 M4D0XJA）：锁定 Claude 每条回执都新开连接，held 之后迟到的 `delivered` 不会丢。只加测试。
- CI：放入接入结论，准入检查钉住的版本升级（#178）。不影响使用。
- bridge 的版本号随运行时改动抬到 0.9.6，`agent-relay --version` 和 MCP 的 `serverInfo.version` 报 0.9.6。

### 从 0.9.5 升级

schema 不变；bridge 的运行时文件有改动，要升级运行时（步骤见 README“更新插件”“升级运行时”）。

1. 把主克隆快进到 v0.9.6：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.9.6"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. **升级运行时**：关掉所有用到信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`。
5. Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开，然后新开 Claude Code 和 Codex 会话。
6. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.9.6，`runtime` 为 ok；环境类的 warn 按它给的下一步处理）；
   `~/.agent-relay/bin/agent-relay --version` 应报 0.9.6，`~/.agent-relay/bin/agent-relay --help` 里有 `inbox` 和 `ack`。

## [0.9.5] - 2026-11-04

**只改技能和文档，运行时不用升级；更新插件并新开会话即可。接口 2.10、信箱 schema 7 不变；bridge 与 0.9.4 相同，
`agent-relay --version` 仍报 0.9.4。**

- 同宿主走哪条路的说法统一（技能 `collab`，README 中英文“能做什么”和“发出第一条消息后”）：同宿主默认走宿主自带的通信；
  要留消息编号、要对方回复（`expectsReply`），或宿主没有原生通道时用信箱。原来写的“只有跨宿主才用信箱”与 `session-routing`
  里 Codex → Codex 派活走信箱（`codex-work-via-mailbox`）矛盾。
- 技能 `session-delegation` 与 README：Claude Code 里装了 delegate 插件时，“派给 Codex 审查”交给 `delegate:review`、
  “派给 Codex 执行”交给 `delegate:run`。原来写的 `delegate:delegate` 在 delegate 0.8.2 里已经没有。
- README 中英文补充：退役身份因有没确认的消息被拒后怎么办（回原会话读完并 ack／原会话不在了经同意 `takeover` 接管后 ack／
  等过期，别的会话不能代 ack）；前置条件列出可选的 terminal-notifier；“发出第一条消息后”补上收件那个会话里会看到什么。
- README 中英文：停掉的 Claude 会话除了打开它，还能从桌面应用里另一个 Claude 会话发跨会话消息（`SendMessage`）把它叫醒，
  再让它读信箱（2026-11-04 真实宿主实测：测试会话的进程结束后，跨会话消息让桌面应用重新拉起它并处理了这条消息）；
  信箱消息本身仍叫不醒它，Codex 会话没有这条路。
- 接口文档开头写明怎么读出现行行为：Current (baseline) 栏，加上 Hardening target 栏里标了 done 或 “Since interface …” 的部分。

- README 中英文补上 0.9.4 用户能感知的变化：`bridge_send` 报错就说明没存下，存下之后的步骤失败只给“Saved as #编号 …
  Do not send it again.”警告（D261）；重要消息带 `idempotencyKey`，报错后用同一个 key 重试（D263）。
- README 中英文写明：Claude 收件方没被扣住时通常不给回执，消息在发件箱里一直是 `unknown`，直到对方读到（0.9.4 真实宿主验收）。
- `tasks/delivery-robustness/todo.md` 记下 0.9.4 已发布、真实宿主已升级并验收。
- README 中英文按使用者通读的反馈修正：状态行写明不依赖 Spec Guard（同时安装时 Spec Guard 要 0.56.0 或更新）；
  “怎么用”补上退役身份、`reactivate` 重新启用退役名字、`probe`／`status` 自检和 `agent-relay --version`，并列出 10 个信箱工具；
  脚本示例去掉 `--expects-reply`（脚本读不到回复正文，回复会积在脚本身份的信箱里）。
- 接口文档 §2.1 的 MCP 服务名改为现在的 `agent-relay`／`agent_relay`（原来写的是拆分前的旧名）。
- README 中英文按重组后的复读修正：委派结果 `recipient-unavailable` 的条件改正为“发起会话没有恰好一个绑定唤醒的身份”，
  Bypass 模式下结果照样存进信箱、只是提醒被扣；写明 `/agent-relay:collaboration` 的用途、怎么取消唤醒、怎么接管名字
  （`takeover`、`holder-still-running`）；“更新插件”一节去掉“本机实测”这类维护者备注。
- README 中英文调整结构：新增“快速上手”（含发出第一条消息后会看到什么）、“委派：从头到尾”（含 held 原因与补法）、
  “常见问题与故障处理”、“已知问题”（只列仍有效的）和术语表；“配置清单”并入快速上手，去掉与“怎么用”重复的两处；
  “授权与安全”只留原则与警告，Bypass 警告放在最前；通知与投递细节移到新的 `docs/notifications.md`／`docs/notifications.en.md`；
  “开发与 CI”和验收清单、发版流程链接移到新的 `CONTRIBUTING.md`；node 选取顺序移到运行时说明。
- 改正 README 的一处旧说法：0.8.3 起，ChatGPT 已加载的 Codex 任务在批准框上或等你回答时，通讯录报 `waiting-approval`／
  `waiting-input`（原文写的是分不出、仍显示运行中）；“等你授权”的 Mac 通知仍只给 Claude 会话。

### 已知问题

- 脚本身份没法确认（ack）收到的消息：CLI 没有 `inbox`／`ack` 命令，会话的 `bridge_ack` 代它确认会被拒绝。发给它的消息
  只能等过期，在那之前这个身份退役不了（0.9.3 真实宿主验收发现；README“脚本与 launchd”已写明）。

### 从 0.9.4 升级

schema 不变；bridge 与 0.9.4 相同，不需要 `upgrade --confirm`（还在更早版本的，按那一版的说明升级运行时）。

1. 把主克隆快进到 v0.9.5：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.9.5"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. 新开 Claude Code 会话；Codex 新开任务（已经打开的会话还用旧技能）。
5. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.9.5，`runtime` 为 ok）。

## [0.9.4] - 2026-10-27

**bridge 有改动，要 `upgrade --confirm` 升级运行时；接口 2.9 → 2.10（只增加内容）；信箱 schema 7 不变。**

- **会话刚启动时的短暂扣留不再误报成 Bypass**（模块 `delivery-robustness`，D259、D260）：Claude Code 在会话刚启动、
  还不知道它的权限模式时会把跨会话消息扣住几秒再自动放行。以前 bridge 一收到 held 就告诉发信方“对方在 Bypass”；现在 Claude
  的 held 要持续 90 秒仍未放行才通知。告警、发送时的警告、`bridge_wake_status` 的 `explanation` 和文档改为“Claude 按权限模式对等
  扣住：常见于会话刚启动（通常几秒内自动放行），也可能对方处于 Bypass；held 时不要重发”。
- **`bridge_send` 报错就说明没写入**（D261）：消息存进信箱之后，记录发信方活动、派发唤醒这些后续步骤撞上数据库忙
  （`database is locked`）不再让整次发送报错，而是照常返回已存的消息，并附一条警告“Saved as #id; … Do not send it again.”；
  唤醒由后台稍后重试。CLI `send` 同样处理。
- **空转时不再占写锁**（D262）：过期清扫的查询改成能走现有索引 `idx_messages_delivery`（不加索引）；每个 bridge 每 2 秒一次的
  认领在没有可做的事时只读一下就返回，不再开写事务，多个会话同时开着时锁竞争明显减少。
- **重要消息带 `idempotencyKey`，报错后用同一个 key 重试**（D263）：写进 `bridge_send` 的描述和 INSTRUCTIONS。
- **幂等重试先清扫过期消息**（D264，#161 审查遗留）：同一个 `idempotencyKey` 的重试里新加的编号如果已过期但还没被清扫，
  现在列进 `skipped`（原因 `expired`），不再整次被当成内容冲突拒绝。
- **合并后审查的修复**（D266–D268）：空转判断与实际认领条件对齐，收信方离线且排着两条以上消息、或对方忙超过 1 小时时，
  空转认领也不再开写事务；Claude 放行后的迟到回执写库遇到数据库忙会再试几次，不会因此被当成持续扣留去通知发信方；
  消息已被收信方读过或确认过的 Claude held 不再通知发信方。
- bridge 的版本号随运行时改动抬到 0.9.4，`agent-relay --version` 和 MCP 的 `serverInfo.version` 报 0.9.4。

### 从 0.9.3 升级

schema 不变；bridge 的运行时文件有改动，要升级运行时。

1. 把主克隆快进到 v0.9.4：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.9.4"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. **升级运行时**：关掉所有用到信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`。
5. Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开，然后新开 Claude Code 和 Codex 会话。
6. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.9.4，`runtime` 为 ok；环境类的 warn 按它给的下一步处理）；
   `~/.agent-relay/bin/agent-relay --version` 应报 0.9.4。

## [0.9.3] - 2026-10-25

**bridge 有改动，要 `upgrade --confirm` 升级运行时；接口 2.8 → 2.9（只增加内容）；信箱 schema 7 不变。**

- **发给 script 身份时有提示**（模块 `post-090-bridge`，D251）：session 用 `bridge_send`（或脚本用 CLI `send`）发给 script
  身份时，`warnings` 写明它不会被唤醒、也没有东西提醒它去读，回信只能等它的脚本下次运行；不再给“没有唤醒绑定、最近活跃于…”那条。
- **`--version` 报运行时来自哪一版**（D252）：bridge 的版本号改为最近一次改动运行时的 agent-relay 发版（原来一直是上游的
  0.4.0），`agent-relay --version` 和 MCP 的 `serverInfo.version` 都报它；只改 hooks 或文档的发版不改它。
- **重复重试也列出已在别处关掉的请求**（D253，修订 D238，接口 2.9）：带 `alsoAnswers` 或 `withdraws` 的发送被当成重复
  （同一个 `idempotencyKey`，或 D35 的同一份回复）时，`skipped` 列出这条消息没关、而现在已被别的消息关掉（或失败、过期）的编号，
  不再总是 `[]`；每个编号都会出现在 `closed` 或 `skipped` 里。
- **关闭请求时撞到意外的约束会给出可读的错误**（D254），整次发送照旧不存任何东西。
- **重试也按全新发送的规则校验编号**（#161 审查）：重复重试里 `alsoAnswers` 或 `withdraws` 带了不存在的编号、不是发给自己的请求、不是自己发的请求或不是请求的消息时，整次拒绝，跟全新发送一样；以前这种编号只要已被别人回过，就会被当成重复吞掉（0.9.2），或者被报成 skipped。
- **doctor 的 `claude-plugin` 清理建议更细**（模块 `post-090-docs`，D257，修订 D247）：目录已删的记录仍只计数，说明里加上
  “可以留着，或由你删掉”和实测过的删法（重建同名目录，它位于另一个仓库里面时先 `git init`，进去跑
  `claude plugin uninstall --scope local …`，再删掉目录）；清理命令里的路径加了引号；project scope 的记录只给说明、不给命令
  （改它会改那个仓库里提交的 `.claude/settings.json`）；`next` 先列 user 的两步，再按目录列各条命令。
- **从本地克隆装的，升级后要刷新标签**（D258）：README 中英文“更新插件”与 RELEASING 写明 `git pull` 之后再跑
  `claude plugin marketplace update agent-relay-marketplace` 和 `claude plugin update --scope user agent-relay@agent-relay-marketplace`，
  否则用户级记录的标签停在旧版本、doctor 报 warn。
- request-closing 的测试改名并补“不记已读”的断言，spec 修订假设 4 的措辞改正（D256），不影响运行时。

### 从 0.9.2 升级

schema 不变；bridge 的运行时文件有改动，要升级运行时。

1. 把主克隆快进到 v0.9.3：`git -C <克隆> pull --ff-only`（从 GitHub 装的，把 `~/.codex/config.toml` 里的 `ref` 改成
   `"v0.9.3"` 并 `codex plugin marketplace upgrade`）。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`。
3. Claude Code：`claude plugin marketplace update agent-relay-marketplace`，再
   `claude plugin update --scope user agent-relay@agent-relay-marketplace`，刷新用户级记录的标签。
4. **升级运行时**：关掉所有用到信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`。
5. Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开，然后新开 Claude Code 和 Codex 会话。
6. 新会话里跑 `doctor`，各项应为 ok（`claude-plugin` 显示加载的是 0.9.3，`runtime` 为 ok；环境类的 warn 按它给的下一步处理）；
   `~/.agent-relay/bin/agent-relay --version` 应报 0.9.3。

## [0.9.2] - 2026-10-23

接口 **2.8** 不变，信箱 schema 仍为 **7**。

- **bridge 没变，不用升级运行时；更新插件后新开会话即可。** 0.9.1 升级后 `doctor` 的 `runtime` warn，在升级到 0.9.2
  后应回到 ok。
- **运行时是否最新只比运行时会用到的 bridge 文件**（模块 `runtime-mark-scope`，D248–D250）：`status` 的 `bridge.current`
  只看 `bridge/UPSTREAM.sha256` 里 `src/`、`package.json`、`package-lock.json`、`tsconfig.json`、`scripts/build.mjs` 这几类文件；
  bridge 里只改测试或文档不再让 `doctor` 的 `runtime` 报 warn、建议 `upgrade --confirm`（0.9.1 的那个 warn 就此消失），
  `upgrade --confirm` 遇到这种安装也直接返回 `current`。已装的运行时不用重装：按它目录里那份清单判断，那份清单的哈希须等于
  manifest 记的 `tree`，否则照旧整份比较。manifest 格式、`status` 输出与接口都不变；安装时的逐文件完整性校验不变。
  `doctor` 的 warn 改为“运行时的 bridge 文件比插件旧”，只在运行时文件真不同时出现；运行时目录里的清单缺失、不可读或
  对不上 `tree` 时，改说无法核实那份清单、按整份清单比较与插件不同。
- RELEASING 与 README 中英文的“更新插件”“升级运行时”同步改为：只有 bridge 的运行时文件有改动才要升级运行时。

### 从 0.9.1 升级

只更新插件，不动运行时，也不用停 bridge。

1. Claude Code：从本地克隆装的，`git -C <克隆> pull --ff-only` 拉到 v0.9.2 后新开会话；从 GitHub 装的，先
   `claude plugin marketplace update agent-relay-marketplace`，再 `claude plugin update --scope user
   agent-relay@agent-relay-marketplace`，然后新开会话。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`（从 GitHub 装的先把 `~/.codex/config.toml` 里的 `ref`
   改成 `"v0.9.2"` 并 `codex plugin marketplace upgrade`）。
3. 新会话里 `doctor` 的 `claude-plugin` 应显示加载的是 0.9.2，`runtime` 应为 ok。

## [0.9.1] - 2026-10-23

接口 **2.8** 不变，信箱 schema 仍为 **7**。

- **bridge 只改了一条测试，运行代码没变，不用跑 `upgrade --confirm`；更新插件后新开会话即可。** 升级后 `doctor` 的
  `runtime` 项会报 warn（运行时标记比插件旧），原因是 `bridge/UPSTREAM.sha256` 里那条测试的哈希变了，不影响收发和
  唤醒，可以不理；根因会在后续小版本里修。
- **doctor 报出插件记录上的旧版本标签**（模块 `claude-plugin-label`，D246–D247）：`claude plugin list` 给 agent-relay 的
  某条记录显示的版本（如 0.6.1）与新会话实际加载的副本（如克隆里的 0.9.0）不一致时，`claude-plugin` 一项给出 warn，
  每个标签只列一次并写明实际加载的版本与路径，`next` 给出逐个目录的清理命令：有用户级记录时
  `cd <目录> && claude plugin uninstall --scope local agent-relay@agent-relay-marketplace`，没有时改为 `update`；
  用户级记录的标签落后时给 marketplace update 加 `--scope user` update。目录已删除的记录只计数、不单独告警。
  doctor 只读，命令由用户逐条执行。原来“not loaded while readFromFolder is set”的说明并入这一项。
- README 与 `collab`、`collaboration-ops` 写明：问加载的是哪个版本，以 doctor 的 `claude-plugin` 为准，不看列表里的版本。
- 跨宿主接管补了一条单元测试（Claude 会话停下后 Codex 线程接管它的名字，会话还在运行时拒绝），两个方向的真实宿主
  实测记在 `docs/acceptance/2026-10-23-cross-host-takeover.md`。

### 从 0.9.0 升级

只更新插件，不动运行时，也不用停 bridge。

1. Claude Code：从本地克隆装的，`git -C <克隆> pull --ff-only` 拉到 v0.9.1 后新开会话；从 GitHub 装的，先
   `claude plugin marketplace update agent-relay-marketplace`，再 `claude plugin update --scope user
   agent-relay@agent-relay-marketplace`，然后新开会话。
2. Codex：`codex plugin add agent-relay@agent-relay-marketplace`（从 GitHub 装的先把 `~/.codex/config.toml` 里的 `ref`
   改成 `"v0.9.1"` 并 `codex plugin marketplace upgrade`）。
3. 新会话里 `doctor` 的 `claude-plugin` 应显示加载的是 0.9.1；`runtime` 的 warn 见上，不用处理。

## [0.9.0] - 2026-10-20

接口 **2.8**（只新增，Spec Guard 0.56.0 或更新照样接受），信箱 schema 仍为 **7**。来自 2026-10-20 转来的需求：上层的
巡视只能放在某个会话里由模型跑，会话一停巡视就停；launchd 任务又读不了 agent-relay。

- **bridge 和运行时脚本都有改动，要 `upgrade --confirm` 升级运行时**；升级会写好启动脚本 `~/.agent-relay/bin/agent-relay`。
- **脚本命令**（模块 `script-access`，D240–D245）：`agents`、`outbox <名字>`、`sessions` 只读打开信箱，输出与对应 MCP
  工具逐字段相同，不登记、不标已读、不清扫过期、不迁移；`send` 只能以**脚本身份**发信，正文从 `--body-file` 或标准输入
  读，发出后像 `bridge_send` 一样投递一次唤醒。启动脚本写死 node 和运行时的绝对路径，只有 `/usr/bin:/bin` 的 launchd
  也能跑，插件装在 `~/Documents` 下的开发目录也不受影响。`interface.json` 新增 `script` 一组命令。
- **脚本身份**：用户在终端运行 `register-script-identity <名字> --confirm` 登记，记为宿主 `script`、不绑唤醒；任何会话都
  不能以它发信，`bridge_register` 用它的名字要用户同意 `takeover`。在线状态显示 `unknown`。
- `doctor` 新增 `script-launcher` 检查：启动脚本在、权限 0700、指向当前运行时、node 还在。
- 升级过程中还在运行的 0.8.x bridge 会把脚本身份显示为 `unknown` 或 `not-loaded`，也不会把它当成自己的；会话通过
  这种 bridge 给脚本身份发信时，提醒会误说它的“Codex task is not open”，送达不受影响。
- 合并后复查的修正：启动脚本保留 node 的原路径（不再解析链接，Homebrew 升级后不会失效）；`install`／`upgrade`／
  `rollback` 写不成或跑不通启动脚本时在 stderr 告警；临时文件名按进程唯一。

### 从 0.8.5 升级

schema 不变，插件和运行时先升哪个都行。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.9.0"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，其中 `launcher.ok` 为 `true`（启动脚本已写好并自检通过）。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 和
   `script-launcher` 应为 ok）。
4. 要让脚本或 launchd 发信，由用户在终端登记一个脚本身份：`~/.agent-relay/bin/agent-relay register-script-identity
   <名字> --confirm`。

### 想退回 0.8.5

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.8.5，然后新开会话。schema 相同，只退一边也
能读信箱。回滚会把启动脚本改指向旧运行时，而 0.8.5 的运行时没有脚本命令，脚本会报"未知命令"；已登记的脚本身份留在
信箱里，旧 bridge 也不会把它当成自己的。

### 已知问题

- 被 Claude 桌面版停掉的会话，脚本发信叫不醒（宿主限制 H1、H4），消息照旧排队并在 5 分钟后通知用户；ChatGPT 没加载的
  Codex 任务照旧是 `not-loaded`。
- 只读命令不清扫过期：还没被任何 bridge 清扫的超时消息，最多晚一个清扫周期（2 秒）才显示为过期。
- 启动脚本写死了 node 路径；node 被移走（比如 nvm 换版本）后脚本会报一句并退出，`doctor` 的 `script-launcher` 会提示，
  重跑 `upgrade --confirm` 即可重写。
- 真实宿主上还没用 launchd 实测，验收时补上。

## [0.8.5] - 2026-10-19

接口 **2.7**（只新增，Spec Guard 0.56.0 或更新照样接受），信箱 schema 仍为 **7**。来自 2026-10-19 转来的报告：发件方先发
请求 A，随后用 `withdraws` 撤回 A 并改发 B；收件方回复 B 时在 `alsoAnswers` 里带上 A，整条答复被拒收（“A 已被撤回，
什么都没发”），用户的答复因此没送到。

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**；schema 不变，插件和运行时先升哪个都行。
- **已关闭的请求跳过，不再拒收整条消息**（`request-closing` 修订，D237–D239）：`alsoAnswers`、`withdraws` 里的请求
  如果已被撤回、已有人答复、投递失败或已过期，就跳过它，消息照常发出；结果里新增 `skipped: [{id, reason, by}]` 逐个
  列出。写错的编号（消息不存在、不是发给你的或不是你发的、不是请求）照旧整条拒收、什么都不存。只有真正关掉的请求才记
  已读、才通知其他发件方；重试同一条消息照旧合并。
- 旧版 bridge（0.8.4 及以前）没有 `skipped`，遇到这种情况仍整条拒收；skill 已写明：拒收理由指向已关闭的请求时，去掉那个
  编号重发。

### 从 0.8.4 升级

schema 不变，插件和运行时先升哪个都行。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.8.5"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 7，不做迁移。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

### 想退回 0.8.4

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.8.4，然后新开会话。schema 相同，只退一边也
能读信箱；退回后，带上已关闭请求的消息又会整条拒收。

### 已知问题

- 升级过程中还在运行的 0.8.4 bridge 仍会整条拒收；所有 bridge 都重启到 0.8.5 后才会跳过。
- 0.8.3 的已知问题第 1、2 条仍然有效。

## [0.8.4] - 2026-10-19

接口仍为 **2.6**，信箱 schema 仍为 **7**，委派库仍为 schema 3。修的是 0.8.3（`codex-approval-presence`）合并后复查发现的
一个低级别问题，并补上验收得到的两点说明。

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**；接口与 schema 都不变。
- **修正**（模块 `codex-approval-presence` 合并后复查发现）：查询 Codex 等待状态时，快照超过 8 MiB（很长的对话）
  会让 bridge 断开连接，最后那次“取消跟随”发不出去。现在超大的帧直接跳过、连接保留，取消跟随照常发出；结果仍是
  `running`。
- **说明**：任务自己向用户提问（`item/tool/requestUserInput`，计划模式里出现）时报 `waiting-input`，但不带 `since`，
  因为这类请求没有开始时间。
- **0.8.3 已知问题第 3 条已核实**（真实宿主验收）：对一个正在等批准的 Codex 任务发信，唤醒会排队，等这一轮结束后
  送达，与 `bridge_send` 提醒的说法一致。

### 从 0.8.3 升级

schema 不变，插件和运行时先升哪个都行。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.8.4"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 7，不做迁移。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

### 想退回 0.8.3

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.8.3，然后新开会话。

### 已知问题

- 0.8.3 的已知问题第 1、2 条仍然有效：真实宿主上已核对命令批准和 `requestUserInput`，改文件、权限申请、MCP 工具提问
  只有单元测试；ChatGPT 刚重启、还没加载的任务照旧报 `not-loaded`。

## [0.8.3] - 2026-10-19

接口 **2.6**（只新增内容，Spec Guard 0.56.0 或更新照样接受），信箱 schema 仍为 **7**，委派库仍为 schema 3。来自
2026-10-19 转来的需求：Codex 任务停在宿主批准框上时，决策收件箱要提醒用户去那个任务里点，但 bridge 以前只能报
Codex 任务 `running`。

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**；schema 不变。
- **Codex 也报等待状态**（模块 `codex-approval-presence`，D232–D236）：ChatGPT 应用已加载的 Codex 任务停在批准框上
  （运行命令、改文件、权限申请）时，`bridge_agents` 的 `presence.state` 报 `waiting-approval`；在等用户回答问题时报
  `waiting-input`，`bridge_send` 的提醒和 `bridge_outbox` 的 `awaitingReply` 同样看得到。bridge 通过应用本机连接跟随
  该任务一次，只读待处理请求的种类和开始时间，读完取消跟随，仍在 2 秒上限内；对话内容不读、不存、不转发，
  也从不替用户回应批准框。协议不符或读不到时照旧报 `running`。

### 从 0.8.2 升级

schema 不变，插件和运行时先升哪个都行。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.8.3"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 7，不做迁移。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

### 想退回 0.8.2

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.8.2，然后新开会话。schema 相同，只退一边也
能读信箱。

### 已知问题

- 真实宿主上只核对过“运行命令”这一种批准；改文件、权限申请、问答（`requestUserInput`、MCP 工具提问）按应用协议里的
  请求名实现，单元测试覆盖，验收时再看。
- ChatGPT 应用刚重启、还没加载某个任务时，照旧报 `not-loaded`，不会报等待状态。
- ~~对一个正在等批准的 Codex 任务发信时，提醒文字沿用 Claude 的说法；Codex 在这期间收到唤醒是排队还是被拒，还没在
  真实宿主上核对。~~ 已核实：会排队，这一轮结束后送达（见 `[Unreleased]`）。

## [0.8.2] - 2026-10-17

接口 **2.5**（只新增内容，Spec Guard 0.56.0 或更新照样接受），信箱 schema 仍为 **7**，委派库仍为 schema 3。来自 2026-10-17
的反馈：升级时 bridge 进程被结束，一个 Codex 任务的信箱连接断开（Transport closed），ChatGPT 应用照样确认“已开始新一轮”，
消息被记为 accepted，却在那一轮里读不到，发件方和巡视看到的一直是“已送达、对方在运行”。

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**；schema 不变，插件和运行时先升哪个都行。
- **新标记：送达存疑**（模块 `accepted-unread-notice`，D228–D230）：Codex 收件方的唤醒 accepted 满 5 分钟（只看最近
  24 小时）仍未读也未 ack，就给用户发一次桌面通知，并由 `bridge` 给发件方发一条自动通知；`bridge_outbox` 和
  `bridge_wake_status` 的 `wake` 带 `doubt`，`bridge_agents` 的 `waiting` 带 `doubtfulIds`，读到或 ack 后消失。
  可能原因有两种：任务的信箱连接已断开（完全退出 ChatGPT 再打开，然后打开那个任务），或任务在新的 bridge 进程里
  重新登记前就读了，读取没被记下。已退役的收件方不算；Claude 收件方不变；不加新状态，accepted 仍是终态。
- **含义澄清**（D231，只改文档）：接口文档写清 `bridge_agents` 的 `lastSeen`／`lastActivity` 不是心跳、
  `presence.state` 的 `running` 不代表信箱连接正常、`waiting` 和 `owesReplies` 各在什么时候清零。

### 从 0.8.1 升级

schema 不变，插件和运行时先升哪个都行。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.8.2"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 7，不做迁移。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

### 想退回 0.8.1

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.8.1，然后新开会话。schema 相同，只退一边也
能读信箱。

### 已知问题

- 升级后、重启 ChatGPT 之前被唤醒的 Codex 任务，正是本版要提示的情况：5 分钟后会收到“送达存疑”通知，照第 3 步
  重启 ChatGPT 即可。
- Codex 任务在新的 bridge 进程里没先重新登记就读信箱，读取不会被记下，5 分钟后同样会被判为存疑；通知里列出了这种
  可能，collab 技能也要求先重新登记再读一次。
- 发件方本身也是信箱连接已断开的 Codex 任务时，它同样收不到 `bridge` 发来的存疑通知。

## [0.8.1] - 2026-10-17

接口 **2.4**（只新增内容，Spec Guard 0.56.0 或更新照样接受），信箱 schema 仍为 **7**，委派库仍为 schema 3。来自 2026-10-17
使用观测剩下的三条低优先级改进，加上 0.8.0 验收时测到的 `bridge_agents` 慢：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**；schema 不变，插件和运行时先升哪个都行。
- **`bridge_agents` 可以分页**（模块 `agents-view-polish`，D223）：带 `includeRetired`、`maxChars` 或 `afterName` 时
  分页，结果带 `hasMore`，有下一页时带 `nextAfterName`，`count` 是本页条数；退役身份只给精简条目。不带参数的调用和
  以前一样，返回全部活跃身份，`count` 是总数。
- **按编号查消息状态谁都能查**（D224）：`bridge_wake_status` 和 `bridge_wait` 的 `messageId` 不再只限收发双方，
  和 `bridge_inbox` 一致；查询不记已读。
- **Claude 在线状态区分空闲和忙碌**（D225）：`running` 时多一个 `activity`（`busy` 正在跑一轮，`idle` 空闲）。
- **不再等十秒**（D226）：`bridge_agents` 和 `bridge_send` 问 ChatGPT 应用最多等 2 秒；没打开的 Codex 任务仍报
  `not-loaded`，所以 `not-loaded` 也可能只是应用 2 秒内没回应，下次会纠正。

### 从 0.8.0 升级

schema 不变，插件和运行时先升哪个都行。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.8.1"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 7，不做迁移。升级时若有会话中途又启动了
   bridge，升级会报“行数变了”并自动回滚，结束 bridge 后再跑一次即可。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

### 想退回 0.8.0

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.8.0，然后新开会话。schema 相同，只退一边也
能读信箱。

### 已知问题

- `not-loaded` 现在也可能只是 ChatGPT 应用 2 秒内没回应（例如应用刚启动、正在加载很多任务），下一次调用会纠正。
- 分页时，本页之后的活跃身份也会被查一次在线状态；因为有 2 秒上限、查询又是并行的，最多多等 2 秒。

## [0.8.0] - 2026-10-17

接口 **2.3**（只新增内容，Spec Guard 0.56.0 或更新照样接受），信箱 schema **7**，委派库仍为 schema 3。来自 2026-10-17
的使用观测：欠回复数只增不减，真实信箱里开着的 53 条请求全部发给同一个审查方，主要是两方各问一次、一份答复只能用
`replyTo` 挂一条，或者答复没带 `replyTo`。

- **bridge 有改动，schema 升到 7，要 `upgrade --confirm` 升级运行时；顺序必须是先插件、后运行时**：0.7.x 的钩子只认
  到 schema 6，遇到 7 会提示更新插件。
- **一份答复关掉多条请求、发送方撤回自己的请求**（模块 `request-closing`，D216–D222）。`bridge_send` 新增
  `alsoAnswers`：除了 `replyTo` 那一条，同时关掉这里列出的、发给自己的请求；新增 `withdraws`：撤回自己发给这个收件方、
  已经不需要的请求，记为“已撤回”，不算对方答复。有一个编号关不掉，整条消息就不发，报错写明是哪一条、为什么。结果里
  的 `closed` 列出实际关掉的请求。另一位发件方的请求被这样关掉时，它会收到一条 bridge 通知，并可按编号读这份答复。
  `bridge_outbox` 的条目多了 `closedBy`，`bridge_wake_status` 的结果可能是 `withdrawn`；`awaitingReply` 和
  `owesReplies` 不再统计已关闭的请求。已经开着的请求不会自动补关，升级后可用新参数清理。
- **升级窗口里的两点**：还在跑的 0.7.x bridge 看不到关闭记录，重启前它的视图仍会统计已关闭的请求；新会话连着旧 bridge
  发 `alsoAnswers` 或 `withdraws` 时，旧 bridge 会悄悄丢掉这两个参数，结果里不会有 `closed`，以此判断什么都没关。
  所以升级前要按惯例结束所有 bridge 进程。

### 从 0.7.2 升级

**顺序不能反：先插件，后运行时。** 0.7.x 的钩子只认到 schema 6，先升运行时的话，doctor、`retire` 和委派会提示更新插件。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.8.0"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。新 bridge 第一次打开信箱时把它从 6 升到 7，升级前自动备份。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

### 想退回 0.7.2

关掉所有会话后 `rollback --confirm` 退回运行时，**并且**把两个宿主的插件退回 v0.7.2，然后新开会话。0.7.2 的 bridge
能以兼容模式打开 schema 7 的信箱，但看不到关闭记录；0.7.2 的钩子读不了 schema 7，所以插件必须一起退，或者用备份恢复
信箱（之后收到的消息会丢失）。

### 已知问题

- 已经开着的请求不会自动关闭，要由收件方用 `alsoAnswers` 或发件方用 `withdraws` 清理。
- 用了新参数后，以结果里的 `closed` 为准；结果里没有 `closed` 说明还连着旧 bridge，什么都没关。

## [0.7.2] - 2026-10-17

接口仍为 **2.2**，信箱 schema 仍为 **6**，委派库仍为 schema 3。来自 2026-10-17 的使用观测：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**，顺序同 0.7.1：先在两个宿主更新插件，再升级运行时。
- **到期通知按真实原因说明**（模块 `expiry-notice-reason`，D215）。Claude 收件方只是会话停了、唤醒重试一小时到期时，
  发件方收到的通知以前会说成“被 Bypass permissions／`crossSessionInbound` 扣下”，引导用户去放宽一项安全设置，却
  解决不了问题。现在通知、`bridge_wake_status` 和发送时的“最近 3 次后台唤醒都没送达”警告统一只认 Claude 自己的
  结果（ping 被 held，或 Claude 回执说它让消息过期）才算扣下；离线到期改说“会话没在运行，消息还在收件箱，请用户
  打开那个会话”。会话回来后被重新唤醒的任务也不再带扣下的说明。`bridge/INSTRUCTIONS.md` 同步改正。

### 从 0.7.1 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.7.2"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 6，不做迁移。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。
   新的说明都由 bridge 给出（通知、发送时警告、`bridge_wake_status`），升级后所有会话都生效；`INSTRUCTIONS.md`
   的新说法要新开的会话才读得到。

### 想退回 0.7.1

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.7.1，然后新开会话。schema 相同，只退插件或
只退运行时都还能读信箱。

### 已知问题

- 升级前已经发出的离线到期通知不会重发，那些旧通知里的“被扣下”说明仍是错的，以对方会话是否在运行为准。
- 真正被 Claude 扣下（会话开着 Bypass permissions）时，说明和以前一样，仍建议调整权限模式或 `crossSessionInbound`。

## [0.7.1] - 2026-10-16

接口 **2.2**（只放宽了按编号读取的规则、加了一个可选字段，Spec Guard 0.56.0 或更新照样接受），信箱 schema 仍为 **6**，
委派库仍为 schema 3。来自对两个宿主 10 月 2 日至 16 日会话记录的使用观测（约 1.1 万次信箱调用、约 100 次失败），用户
2026-10-16 决定修这三条：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**，顺序同 0.7.0：先在两个宿主更新插件（新开会话、⌘Q 重开
  ChatGPT），再升级运行时。schema 不变，所以这次先后顺序反了也不会让旧钩子读不了信箱。
- **Codex 会话丢身份后能自己恢复**（模块 `codex-identity-recovery`，D209、D210）。bridge 认不出调用它的 Codex 任务，
  ChatGPT 重启或任务重新打开后，原来的名字就不再归这个任务，发送和确认会被拒。以前的报错还多说了一句“需要
  takeover、只能由用户批准”，会把会话引去改名或找用户。现在报错直接给出用本任务 `CODEX_THREAD_ID` 重新登记的调用，
  写明自己的名字不需要接管，然后重做被拒的调用；报错不回显记录里的任务编号。技能和服务端说明同步写明；另外，信箱
  调用报 `Transport closed` 时会话会停下，请你 ⌘Q 重开 ChatGPT（Claude Code 新开会话），而不是一直重试。
- **补充自己发出的消息**（模块 `reply-own-message-guidance`，D211）。只有收件人能回复的规则不变；发件人用 `replyTo`
  指向自己的消息时，报错会给出做法：带原消息的 `threadId`、不带 `replyTo` 发新消息；原消息没有线程时，正文开头写
  “Addendum to #N:”。这样不会把自己还在等回复的请求关掉。补充消息本身不标 `expectsReply`，除非它是新问题。
- **按编号读回自己发出的消息**（模块 `read-own-sent`，D212–D214）：`bridge_inbox` 的 `messageId` 也能分段读回自己
  发出的单发消息和广播（包括已过期的），结果带 `direction`（`sent` / `received`），读回不算任何人已读。收发双方都
  不是自己的消息仍读不到，报错写明原因、发件人和收件人，请向他们要原文。

### 从 0.7.0 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.7.1"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。信箱 schema 仍是 6，不做迁移。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。
   bridge 里的新报错和读回规则，对升级后重新连上 bridge 的会话生效（新开的 Claude Code 会话、⌘Q 重开后的 Codex）；
   没重开、报 `Transport closed` 的会话按 D210 重开。技能里的新说明只有新开的会话读得到。

### 想退回 0.7.0

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.7.0，然后新开会话。schema 相同，只退插件或
只退运行时都还能读信箱，但两边版本不一致时，技能说明和 bridge 的报错会对不上。

### 已知问题

- bridge 仍认不出调用它的 Codex 任务，所以 Codex 会话在 ChatGPT 重启或任务重新打开后，第一次信箱调用照样会被拒一次，
  然后按报错重新登记、重做；这一版只是让报错把它引到对的做法上。

## [0.7.0] - 2026-10-16

接口 **2.1**（`interface.json` 2.1，只新增内容，Spec Guard 0.56.0 或更新照样接受），信箱 schema **6**，委派库仍为 schema 3。
这一版加了待回复请求视图，并补齐了文档。升级前先看这一点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时，而且要先更新插件再升级运行时**（见下面“从 0.6.11 升级”）。

- **待回复请求视图**（模块 `awaiting-reply-view`，D201–D208，七项清单第 6 项，用户 2026-10-16 决定）：接口 **2.0 → 2.1**，
  信箱 schema **5 → 6**。
  - 发信时可以标明“这条要回复”：`bridge_send` 的 `expectsReply`。会话经信箱提问或派活时自己会标上；只是告知的消息不标，
    广播不能标，走原生通道的请求也不标（原生的回答不会带 `replyTo`）。
  - 收到标了要回复的消息，处理完必须带 `replyTo` 回复，结论是“不做”也要回复；ack 不算回复。
  - 等待方：`bridge_outbox` 带 `awaitingReply` 列出还没收到回复的请求（对方 ack 过的也算），最老的在前，每条写已等多少秒
    （`waitingSeconds`）和对方的在线状态（`recipientPresence`）；在线状态只查这一页的收件方，Codex 最多等 2 秒，没回应
    记为 `unknown`，说明“多半是这次启动后还没打开过”。普通发件箱的每条消息也会写明 `expectsReply`。
  - 交付方：`bridge_agents` 里每个身份带 `owesReplies: {count, ids, oldestAt}`，即别人在等它回复的请求。字段在接口
    2.x 内只增不改，供上层插件巡视。
  - 只展示：不发通知、不催、不重发，也不提供手动关闭；没人回的请求会挂到它过期为止。
  - Python 钩子能读 schema 6；从这一版起，遇到比自己认识的更新的 schema 时，退役命令和委派都会说明原因并提示更新插件
    （以前退役只报一句“unavailable”，委派则什么都不说）。
  - **已知限制**：过渡期里收件方如果还在跑 0.6.x 的旧 bridge，看不到“用 replyTo 回复”这条说明，可能处理完不回，这条请求
    就会一直挂到过期。`bridge_agents` 查 Codex 在线状态仍可能为每个没打开的会话等满 10 秒，另外排期。
  - 顺带改了之前推迟的三份 bridge 文档：`bridge/INSTRUCTIONS.md` 改为现行规则（默认不绑定唤醒、等待时不自动确认、
    要回复的请求），`bridge/CHANGELOG.md` 的 0.5.0 去掉“(unreleased)” 并加上 0.7.0 一节，删除已过时的
    `bridge/docs/ALTERNATIVES.md` 及其链接。

- **英文 README**：新增 [README.en.md](README.en.md)，内容与中文版一致，两份开头互相链接，默认仍是中文；
  [RELEASING.md](RELEASING.md) 写明发版和改 README 时两份要一起改。

- **安全问题改走私密报告**：仓库已开启 GitHub 的私密漏洞报告，[SECURITY.md](SECURITY.md) 的报告方式改为
  Security → Report a vulnerability，不再让报告人先开公开 Issue。

- **文档核对**（只改文档，bridge 与运行时不变）：README 改正接口版本（2.0）和 Codex 在线状态（多了 `not-loaded`），
  文档列表补上新文档；运行时参考改正安装来源（插件自带的 bridge 副本）和唤醒规则（任何权限模式都能绑定，
  `wake-any-mode`），补上 doctor、升级、回滚、恢复，排障加了 not-loaded 和重新登记两条；验收清单的 A2、B7、D11
  改为 `wake-any-mode` 之后的预期，新增 F 节覆盖 0.6.x 的行为；拆分简报标为历史文档并去掉本机路径。新增
  [RELEASING.md](RELEASING.md)（发版流程）和 [SECURITY.md](SECURITY.md)（防护范围与报告方式）。
  bridge 目录里的过时文档留到了下次 bridge 代码改动时一起改（bridge 里改任何文件都会让运行时显示需要升级），已在上面的
  待回复请求视图里一并改掉。

### 从 0.6.11 升级

**顺序不能反：先更新插件，再升级运行时**（D208）。0.6.11 的钩子读不了 schema 6，先升运行时的话，还没更新的那个宿主上
退役命令和委派会出错。

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.7.0"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
   然后新开 Claude Code 会话，⌘Q 完全退出 ChatGPT 应用再打开。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"` 并带 `next`。新 bridge 第一次打开信箱时把它从 schema 5 升到 6
   （升级前自动备份）。
3. 再新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok），
   `doctor` 的 `mailbox` 应为 ok。升级前就开着的会话即使 bridge 重启、重新加载工具，信箱工具的参数定义仍是旧的，传
   `expectsReply` 会被以 `expected boolean` 拒绝；要用 `expectsReply`、`awaitingReply`，Claude Code 新开会话，Codex
   新开任务（Claude Code 在 0.7.0 升级后实测；Codex 旧任务在重开应用后能否拿到新参数未实测，稳妥起见新开任务）。

### 想退回 0.6.11

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.11，然后新开会话。0.6.11 的 bridge 能以兼容
模式打开 schema 6 的信箱；只退插件、不退运行时的话，0.6.11 的钩子读不了它。

### 已知问题

- 过渡期里收件方还在跑 0.6.x 的旧 bridge 时，看不到“用 replyTo 回复”这条说明，标了要回复的请求可能一直挂到过期。
- 待回复视图不发通知、不催、不能手动关闭；没人回的请求挂到过期为止。
- `bridge_agents` 查一个没打开的 Codex 会话仍要等 10 秒（待回复视图里限制为 2 秒）。
- 上一版列出的已知问题仍然存在。

## [0.6.11] - 2026-10-16

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版只做
一件事：Codex 会话在 ChatGPT 里没打开时，说清楚该怎么做。升级前先看这一点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：不升级运行时就没有变化。

- **Codex 会话在 ChatGPT 里没打开时，说清楚该做什么**（模块 `codex-not-loaded`，D200，会话 spec-guard-monitor 报告、用户
  2026-10-16 决定）：bridge 改动，**要用 `upgrade --confirm` 升级运行时才生效**。
  - ChatGPT 应用重启或会话长时间空闲后，没被重新打开的 Codex 会话不会回应 bridge 的查询。以前这被说成“Codex local
    connection unavailable”，在线状态是 `unknown`，看起来像连接或身份出了问题。
  - 现在唤醒说明改为：ChatGPT 没有回应这个 Codex 会话，通常是这次启动后还没打开过，打开它消息就会送达；如果已经找不到
    这个会话，可能已被删除，需要从新会话重新加入联调。`bridge_agents` 里显示为 `presence: not-loaded`，发送时会提醒，Codex
    离线通知也写明“在 ChatGPT 里打开它”。本机接口真的连不上时仍说连接不可用；重试规则不变。
  - `presence.state` 可能在接口 2.x 内增加新取值，上层遇到不认识的取值按 `unknown` 处理（写进了接口文档）。
  - 没有做的：bridge 认不出是哪个 Codex 会话在调用它（Codex 的 bridge 进程环境里没有会话编号），所以身份失效后仍要会话
    自己用原名重新登记一次；Codex 会话会自己做，技能里写明了。

以上来自模块 `codex-not-loaded` 的 PR #112，spec 与计划见 #111，两个 PR 都经过第二轮联调审查。问题由会话
spec-guard-monitor 报告、经用户同意转交；原因由只读探测查明（没打开的会话对查询不回应，10 秒超时）。

### 从 0.6.10 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.11"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"` 并带 `next`。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。重开后，
   没再打开过的 Codex 会话会显示 `presence: not-loaded`，在 ChatGPT 里打开即可。

信箱和委派库的 schema 都没变，不需要迁移。

### 想退回 0.6.10

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.10，然后新开会话。

### 已知问题

- “没回应”不一定是没打开：已删除或归档的会话、绑错的编号、ChatGPT 本身卡住，看起来都一样，说明里已写明。
- 查询一个没打开的会话要等 10 秒才超时，所以 `bridge_agents` 和给这种会话发消息时会慢 10 秒（和以前一样，只是说明变了）。
- bridge 认不出调用它的 Codex 会话，身份失效后仍要会话自己用原名重新登记。
- 0.6.10 的再唤醒和 0.6.9 的派活走信箱，第二轮联调的验收还在进行；上一版列出的已知问题仍然存在。

## [0.6.10] - 2026-10-16

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版有三项
改动，升级前先看这一点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：三项都在 bridge 里，不升级运行时就没有变化。

- **确认处理的消息同时记为已读**（模块 `ack-records-read`，D197，会话 spec-guard-monitor 的清单第 2 项）：bridge 改动，
  **要用 `upgrade --confirm` 升级运行时才生效**。以前收件方只凭唤醒预览处理、直接 `bridge_ack`，已读时间一直是空的，
  发件方会看到“已确认处理”却“没读”。现在确认时如果还没记过已读，就同时补上；已经记过的不改。已读因此表示“已取到或已处理”，
  不保证真的读过正文（例如一次确认一批积压消息）。
- **所有会话都能看到“有几条消息在等”**（模块 `waiting-list-all-hosts`，D198，清单第 7 项）：bridge 改动，要升级运行时。
  `bridge_agents` 的 `waiting`（未读条数、发件方、最早 20 条的编号）以前只有 Codex 会话有，现在 Claude 会话和没有记录宿主的
  联调身份也有，并多了最早一条的时间 `oldestAt`。和 `presence` 一起看，就能找出“已停止、又有消息在等”的会话，供上层插件
  巡视。这几项字段写进了 `docs/collaboration-interface.md`，在接口 2.x 内只增不改。不返回消息正文。
- **会话回来后，之前没送到的消息再唤醒一次**（模块 `rewake-on-return`，D199，清单第 3 项）：bridge 改动，要升级运行时。
  - 以前收件会话没在运行时，唤醒重试一小时就停了；会话之后恢复，消息仍躺在收件箱里，要你提醒它才去读。
  - 现在两种情况会再唤醒一次：收件方重新登记（登记结果写明“其中 N 条之前唤醒已过期，已重新唤醒”）；或者 bridge 每 30 秒
    检查时，发现 Claude 会话的进程是在唤醒过期之后才启动的。只针对还没读、没确认、消息本身也没过期的；同一次启动只一次。
  - 再唤醒的提示里写明这条消息最早几点发出、为什么现在再提醒，请收件方先确认请求是否还有效。发件方不会收到第二条失败
    通知；如果又离线，同一批消息也不会再给你发第二条离线通知。

以上来自模块 `ack-records-read`、`waiting-list-all-hosts`、`rewake-on-return` 的 PR #108，spec 与计划见 #107，两个 PR 都经过
第二轮联调审查。问题由会话 spec-guard-monitor 报告、经用户同意转交（七项清单中的第 2、3、7 项；第 4 项核对真实信箱后
发现前提不成立，用户决定不做；第 1、5、6 项以后再排）。

### 从 0.6.9 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.10"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`，并带一项 `next` 提醒重开 ChatGPT 应用。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（之后 `doctor` 的 `codex-restart` 应为 ok）。

信箱和委派库的 schema 都没变，不需要迁移；通知沿用原来的权限，不用重新授予。

### 想退回 0.6.9

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.9，然后新开会话。

### 已知问题

- 再唤醒这一版没有在真实宿主上端到端检查（要一个真正被桌面应用停掉的会话，等唤醒过期再打开），待验收时核对：打开后约
  30 秒内收到再唤醒，提示里带首发时间。
- 已读时间表示“已取到或已处理”，一次确认一批积压消息时也会全部记为已读。
- 第二轮联调 0.6.9 的验收（派活走信箱）尚未做完；上一版列出的已知问题仍然存在。

## [0.6.9] - 2026-10-16

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版有两项
改动，升级前先看这一点：

- **只改 hooks 和技能，不用升级运行时**：更新插件、新开会话即可；bridge 与 0.6.8 完全相同。

- **Codex 给 Codex 派活时，请求和回复都走信箱，回复不再丢**（模块 `codex-request-via-mailbox`，D195，会话
  spec-guard-monitor 报告、用户 2026-10-16 决定按方案 A 做）：只改 hooks 和技能，**更新插件、新开会话即可，不需要升级运行时**。
  - 以前 Codex 发给 Codex 一律优先走 Codex 自己的原生消息。原生消息的回复只留在对方会话里，要发起方自己去取；发起方
    派完活先结束这一轮，回复就没人取，整条协作停住，要你提醒才继续。
  - 现在路由选择器多三个可选输入：`exchange`（`ask` 当场等答案、`assign` 派活、`unknown` 拿不准，默认 `unknown`）、
    `originWake`、`targetWake`（是否绑定了唤醒）。Codex 发给 Codex、不是当场问答、双方都加入并允许唤醒时，走信箱
    （`routeReason: codex-work-via-mailbox`），对方用 `replyTo` 回复，回复会把发起方叫醒。
  - 当场问一句等答案的，仍走原生消息。双方没都加入并允许唤醒、或信箱不可用时，也仍走原生，但会告诉你回复可能回不来，
    并给出加入那句话。已经发过一次原生的，一律不再改走信箱，不会发两次。Claude 发给 Claude、跨宿主都不变。
  - 已接受的取舍：对方 Codex 正忙时，信箱消息会排到它空下来再送；原生消息可能当场插进去。
- **升级运行时后提醒你重开 ChatGPT 应用，doctor 也会检查**（模块 `upgrade-codex-restart-check`，D196，同一份报告）：
  只改 hooks，更新插件即可。
  - 升级运行时会断开所有正在运行的 Codex 任务的信箱连接（报“Transport closed”），Codex 不会自己重连。以前只有
    CHANGELOG 里一句说明。
  - 现在 `upgrade --confirm` 升级成功时多输出一项 `next`：⌘Q 完全退出 ChatGPT 桌面版再打开。
  - doctor 新增 `codex-restart`：ChatGPT 应用的进程比最近一次升级（最新的 `runtime.previous-<时间>`）早启动就报 warn，
    重开后为 ok；应用没在运行、没有升级记录或读不出时间时为 ok 并说明。升级时间是 UTC，进程启动时间按 UTC 读出后再比较，
    不会因为本机时区看错。只读，不会去重启或结束应用。
  - 没有做的：终端里运行的 `codex` 会话升级后同样会断开，doctor 看不出来。

以上来自模块 `codex-request-via-mailbox` 和 `upgrade-codex-restart-check` 的 PR #105，spec 与计划见 #104，两个 PR 都经过
第二轮联调审查。问题由会话 spec-guard-monitor 报告、经用户同意转交。

### 从 0.6.8 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.9"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开（新的路由规则在技能里，已经打开的 Codex 任务还用旧技能）。

不需要 `upgrade --confirm`：bridge 与 0.6.8 完全相同（已经在 0.6.8 的不用动；还在更早版本的，按那一版的说明升级运行时）。
信箱和委派库的 schema 都没变，不需要迁移。

### 想退回 0.6.8

把两个宿主的插件退回 v0.6.8，然后新开会话。运行时不用动。

### 已知问题

- 派活走信箱这一版没有做真实宿主的端到端检查（要两个加载了新插件、都加入并允许唤醒的 Codex 任务），待验收时核对：
  派活走信箱、回复叫醒已结束这一轮的发起方；当场问答仍走原生；一方没加入时看到提醒。
- “是派活还是当场问答”由发起的会话按你的说法判断，可能判断错；拿不准时按派活走信箱。
- 如果你给某个多会话项目定过“协调会话和各条线一律走邮箱”的临时规则，可以先保留，验收后再决定是否撤掉。
- 终端里运行的 `codex` 会话升级运行时后同样会断开，`doctor` 看不出来。
- 0.6.8 及更早版本列出的已知问题仍然存在。

## [0.6.8] - 2026-10-15

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版修
0.6.7 补审提出的三处小问题，升级前先看这一点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：这一版全部在 bridge 里，不升级运行时就没有任何变化。

- **会话在运行但连不上时，不再当成离线，也不再发“没在运行”的通知**（模块 `claude-offline-notice-fixes`，D194，第二轮联调
  补审 0.6.7 时发现、用户 2026-10-15 决定）：bridge 改动，**要用 `upgrade --confirm` 升级运行时才生效**。
  - 以前同时有几个活会话认领同一个收件方，或者会话的本机收件箱连不上、身份核验没通过时，待发原因也记成 `offline`，
    满五分钟后会对一个其实开着的会话弹“没在运行”的通知。现在这两种情况记为新原因 `unreachable`（连不上），各有一句
    说明，照常重试、一小时后过期，消息仍在收件箱；不发通知。离线通知只认明确的“离线”结果。
  - 通知发出之后，之后每次重试的说明里都保留“已尝试发桌面通知”这句，发件方能看出你已经被提醒过；仍然只发一条通知。
    Claude 和 Codex 两条路径都这样。
  - `bridge_outbox` 的 `wake.pendingReason` 多一个可能的取值 `unreachable`。

以上来自模块 `claude-offline-notice-fixes` 的 PR #102，spec 与计划见 #101。问题由第二轮联调补审 0.6.7 时提出；这两个 PR
由用户直接合并，没有经过第二轮联调审查。

### 从 0.6.7 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.8"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开。

信箱和委派库的 schema 都没变，不需要迁移；通知沿用原来的权限，不用重新授予。

### 想退回 0.6.7

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.7，然后新开会话。

### 已知问题

- “几个会话同时认领同一个收件方”只在测试里造出来过，真实宿主上没有见过；收件箱连不上的情况也只在测试里验证。
- 连不上（`unreachable`）的会话不会通知你；要不要通知留到以后单独决定。
- 0.6.7 及更早版本列出的已知问题仍然存在。

## [0.6.7] - 2026-10-15

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版只做
一件事：发给没在运行的 Claude 会话的消息送不进去时，告诉你。升级前先看这一点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：这一版全部在 bridge 里，不升级运行时就没有任何变化。

- **Claude 会话没在运行时，送不进去的消息会通知你**（模块 `claude-offline-notice`，D193，会话 spec-guard-monitor 报告、
  用户 2026-10-15 决定）：bridge 改动，**要用 `upgrade --confirm` 升级运行时才生效**。
  - Claude 桌面应用会在会话空闲时停掉它的进程，bridge 只能把消息送进还在运行的会话。以前这类消息只是一直排队重试，直到
    你恰好点开那个会话，没有任何提示，协作就悄悄停住。
  - 现在发给这种会话的消息送不进去满 5 分钟（从最早一条发出算）时，这台 Mac 上弹一条通知：哪个会话（联调名）、几条消息
    送不进去、最早一条几点发出。同一次离线只提醒一次；会话恢复、消息送进去之后，下一次离线再提醒。通知不带消息正文，
    也没有点击动作（进程停了之后分不清是桌面版还是终端会话）。`notify.off` 和 `AGENT_RELAY_NOTIFY=off` 同样关掉它。
  - 发件方用 `bridge_outbox` 能看到每条待发消息的 `wake.pendingReason`（`offline` 或 `busy`）；排在前一条后面、还没轮到
    的消息沿用前一条的原因。Claude 会话没在运行时的说明改成了一句人话。
  - 没有做的：从外部叫醒一个已经停掉的桌面会话。bridge 调不到桌面应用自己的会话工具，记为待定问题。

以上来自模块 `claude-offline-notice` 的 PR #99，spec 与计划见 #98。问题由会话 spec-guard-monitor 报告、经用户同意转交。
这两个 PR 没有经过第二轮联调审查（它的会话已停止），由用户直接合并。

### 从 0.6.6 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.7"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开。

信箱和委派库的 schema 都没变，不需要迁移；通知沿用原来的权限，不用重新授予。

### 想退回 0.6.6

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.6，然后新开会话。

### 已知问题

- 被 Claude 桌面应用真正停掉的会话这一版没有实测（实测用的是绑定到一个不存在进程的会话、并把消息时间调早），待真实
  宿主验收时核对：通知是否在约五分钟后出现、名字和条数是否正确、打开会话后消息是否送进去。
- 屏幕上的真实横幅没有弹过，实测只写了通知日志。
- 已经停掉的桌面会话仍然叫不醒，只能由你打开它。
- 0.6.6 及更早版本列出的已知问题仍然存在。

## [0.6.6] - 2026-10-12

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版只做
一件事：联系一个还没加入联调的会话时，直接给出加入的那句话。升级前先看这一点：

- **只改插件，不用升级运行时**：改动全部在 hooks 和技能说明里，bridge 没有变。更新插件并**新开会话**即生效；已经开着的、
  恢复的会话还用旧的那份（见 README“更新插件”）。

- **联系一个还没加入联调的会话时，直接给出加入的那句话**（模块 `join-hint-on-missing-target`，D192，用户 2026-10-12 提出）：
  只改插件的 hooks 和技能说明，**更新插件并新开会话即生效，不需要 `upgrade --confirm`**。
  - 以前按名字联系一个会话、而对方没加入本机联调时，选路器只返回 `stop` 和原因（`target-missing` 等），流程到此
    结束，不告诉用户下一步。现在这三种停止结果带上 `nextStep`：`target-missing`、`target-not-joined`、
    `native-unavailable-target-not-joined`。其他结果不变。
  - `nextStep` 里是一句让用户粘贴到目标会话的话：“加入本机联调并允许唤醒，名字叫 <名字>”。Claude Code 和 Codex 用
    同一句。`<名字>` 由提问的会话自己起一个联调名换上（只用英文字母、数字和连字符），不照抄用户给的标题。
  - 选路器的输入没有变，不接收名字；这一步不新增任何带用户文字的命令。不会去读宿主的会话列表。
  - 选路器的命令行输出里，这句中文是 JSON 转义形式（`\uXXXX`），在任何终端编码下都能输出，读的一方按 JSON 解析即可。

以上来自模块 `join-hint-on-missing-target` 的 PR #96，spec 与计划见 #95；经第二轮联调审查。

### 从 0.6.5 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.6"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开。

不需要 `upgrade --confirm`：bridge 与 0.6.5 完全相同（已经在 0.6.5 的不用动；还在更早版本的，按那一版的说明升级运行时）。
信箱和委派库的 schema 都没变，不需要迁移。

### 想退回 0.6.5

把两个宿主的插件退回 v0.6.5，然后新开会话。运行时不用动。

### 已知问题

- 这一版没有做真实宿主的端到端检查（要新开加载了新插件的会话），待真实宿主验收时核对：会话转述出来的那句话是否逐字
  正确、起的联调名是否合法。
- 联调名由提问的会话来起，同一个目标在不同会话里可能得到不同的建议名；以用户最终在目标会话里说的为准。
- 0.6.5 及更早版本列出的已知问题仍然存在。

## [0.6.5] - 2026-10-12

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版只修
点击终端会话通知时“落到哪个窗口”的两个问题。升级前先看这一点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：这一版全部在 bridge 里，不升级运行时就没有任何变化。

- **点击通知不再落到已结束的 Terminal 标签页**（模块 `notice-click-live-tab`，D191，第二轮联调对 0.6.4 的真实验收）：bridge
  改动，**要用 `upgrade --confirm` 升级运行时才生效**。
  - Terminal 里一个“进程已完成”的标签页会继续报自己原来的 tty；系统把这个 tty 回收后分给新开的会话，两个标签页就报
    同一个 tty。
    固定脚本以前取第一个 tty 相同的标签页，于是恢复、激活了错的窗口，目标窗口原样不动。现在只认里面还有进程在跑的
    标签页（`tty of t is "/dev/<tty>" and (count of processes of t) > 0`），命令里仍只有 tty，不新增权限。
  - 没有带进程的标签页匹配时，只把 Terminal 带到前台，不会退而选已结束的标签页。
  - 这个问题不是 0.6.4 引入的，0.6.3 的脚本同样会选错。
  - 恢复最小化的窗口后，后面的语句不再落到别的窗口上：脚本里的循环变量指的是“第 N 个窗口”，恢复会改变窗口顺序，
    所以 0.6.4 在窗口有三个以上时可能把另一个窗口提到最前。现在 Terminal 和 iTerm 的固定脚本在匹配后先按窗口 id 固定
    目标（`set x to window id (id of w)`），之后都作用在它上面。这一条是 0.6.4（#91）引入的。

以上来自模块 `notice-click-live-tab` 的 PR #93，spec 与计划见 #92；经第二轮联调审查。

### 从 0.6.4 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.5"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开。

信箱和委派库的 schema 都没变，不需要迁移；“自动化”权限也不用重新授予。

### 想退回 0.6.4

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.4，然后新开会话。

### 已知问题

- iTerm 没有加“必须有进程”的条件：它默认“会话结束即关闭”，不会留下已结束的会话，脚本字典里也没有进程数可查。把这个设置关掉后，留着的
  已结束会话报什么 tty **没有实测**（要改用户的 iTerm 设置才能造出现场）。
- iTerm 开着三个以上窗口时的最小化恢复在这一版没有实测（实测是两个窗口）；Terminal 的几次实测读到的是“目标窗口排到
  第一”，没有在 Terminal 仍在前台时读它是不是活动窗口。待真实宿主验收时核对。
- 0.6.4 及更早版本列出的已知问题仍然存在。

## [0.6.4] - 2026-10-12

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版只修一件事：
点击通知后键盘焦点要落在目标窗口。升级前先看这两点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：这一版全部在 bridge 里，不升级运行时就没有任何变化。
- **通知副标题的顺序变了**：位置排在最前（`Terminal ttys004 · #编号 · …`），因为 macOS 的横幅只显示大约四十个字符。

- **点击通知后键盘焦点落在目标窗口**（模块 `notice-click-focus`，D190，第二轮联调对 0.6.3 的真实验收）：bridge 改动，
  **要用 `upgrade --confirm` 升级运行时才生效**。
  - Terminal 开着多个窗口时，点击通知以前只把目标窗口排到最前，键盘焦点还留在原来的窗口，接着打字会进到别的窗口。
    现在固定脚本在排到最前之后再把它设为活动窗口；iTerm 本来就会这样，没有改。
  - 通知副标题里的位置挪到了最前（`Terminal ttys004 · #编号 · …`、`Codex app · #编号 · …`）：macOS 的横幅只显示大约
    四十个字符，排在末尾时看不到。
  - 目标窗口处于最小化时，点击通知先把它从 Dock 里恢复出来，再设为活动窗口并切到对应的标签页（Terminal 和 iTerm 的固定
    脚本各加一句 `if miniaturized of w then set miniaturized of w to false`，命令里仍只有 tty；#91）。

以上来自模块 `notice-click-focus` 的 PR #89 和 #91，spec 与计划见 #88；经第二轮联调审查。

### 从 0.6.3 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：Claude Code 从 GitHub 装的，先 `claude plugin marketplace update
   agent-relay-marketplace`，再 `claude plugin update --scope user agent-relay@agent-relay-marketplace`；Codex 把
   `~/.codex/config.toml` 里的 `ref` 改成 `"v0.6.4"` 后 `codex plugin marketplace upgrade`、`codex plugin add
   agent-relay@agent-relay-marketplace`；从本地克隆装的先 `git -C <克隆> pull --ff-only`，Codex 再 `codex plugin add`。
2. **升级运行时**：关闭所有使用信箱的会话或只结束 bridge（见 README“升级运行时”），确认 `pgrep -fl
   "agent-relay/runtime/dist/server.js"` 没有输出，再执行 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py
   upgrade --confirm`，输出应为 `"state": "upgraded"`。
3. 新开 Claude Code 会话；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开。

信箱和委派库的 schema 都没变，不需要迁移；“自动化”权限也不用重新授予。

### 想退回 0.6.3

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件退回 v0.6.3，然后新开会话。

### 已知问题

- Terminal“一个窗口两个标签页”的情况在这一版没有重新实测（新加的那句对单窗口等于无操作，0.6.3 开发时这个场景通过过）；
  待真实宿主验收时核对。
- 0.6.3 及更早版本列出的已知问题仍然存在。

## [0.6.3] - 2026-10-10

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版做两件事：
桌面通知写明是哪个会话、在哪里，点击能把对应的窗口带到前台；在 Codex 的默认沙箱里查看委派不再需要写权限。升级前先看这三点：

- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：`notice-location`（通知的文字和点击）升级运行时后才生效；
  `delegation-status-read-only` 在插件的 hooks 里，更新插件并新开会话即生效。
- **更新插件后要新开会话才生效**：已经开着的、关掉应用重开的、恢复的会话都还用旧的那份（见 README“更新插件”）。
- **第一次点击终端会话的通知时，macOS 会弹一次“自动化”授权**：以 terminal-notifier 的名义，请求控制 Terminal 或 iTerm，
  用来切到对应的标签页。不允许的话仍会把终端应用带到前台，只是不自动选中标签页；以后可在“系统设置 → 隐私与安全性 →
  自动化”里改。点击只切换窗口，不批准任何东西，也不向会话输入内容。

- **查看委派不需要写权限**（模块 `delegation-status-read-only`，D189，0.6.2 真实验收的低项）：只改插件的 hooks，更新
  插件并新开会话即生效。
  - 委派状态不可写时（比如 Codex 的默认沙箱），`list`、`status`、`resolve` 和不带 `--confirm` 的 `prune` 以只读方式
    打开委派库并照常回答，输出带 `readOnly: true`，不创建、不迁移、不改动任何文件。以前 `status` 在需要把记录往前推进
    时会报 `state-not-writable`。
  - 只读的 `status` 报的是库里记下的状态，不推进它，并在 `detail` 里说明可能落后；宿主状态只在不写库就能看到时给出。
  - `create`、`continue`、`cancel`、`prune --confirm` 在不可写时一开始就报 `state-not-writable`，不先去碰宿主。
  - 旧版本的库报 `delegation-store-needs-migration`；上次写入被打断、不写就读不了的库报 `state-not-readable`，
    不回答空结果，也不换可能读到半截数据的方式硬读。

- **通知写明会话在哪，点击能过去**（模块 `notice-location`，D188，用户 2026-10-10 提出）：bridge 改动，
  **要用 `upgrade --confirm` 升级运行时才生效**。
  - “等你授权”的通知写明会话名、项目目录名和位置：Claude 桌面应用、终端（应用名和 tty）、后台会话（附
    `claude attach <编号>`）；Codex 的通知只在应用自己确认持有那个线程时写“Codex app”。
  - 用 terminal-notifier 时点击通知会把对应的应用带到前台；Terminal 和 iTerm 会切到那个标签页（第一次点击时 macOS
    以 terminal-notifier 的名义弹一次“自动化”授权，拒绝后仍会把应用带到前台）；其他终端只激活应用；后台会话、
    tmux／ssh 里的会话和位置判断不出来的通知没有点击动作。`osascript` 通道只有文字。
  - 点击只切换窗口，不批准、不输入。点击要执行的命令只由 bridge 核实并按格式校验过的 tty 和 bundle id 拼成，程序路径
    只有 `/usr/bin/open` 和 `/usr/bin/osascript`；会话名、项目路径、消息正文和发件人名字只出现在显示文字里。

- README 新增“用之前：配置清单”：把装一次、每个项目一次、每个会话一句话、用委派时额外需要的、不用提前配的和升级之后
  要做的事列在一处，细节仍在各自的章节里；只改文档，行为不变。

以上来自两个模块的 PR：`notice-location`（#84，低项修正在 #85）、`delegation-status-read-only`（#86），spec 与计划见 #82、
#83、#85；README 配置清单 #81。模块 PR 都经第二轮联调审查。

### 从 0.6.2 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update --scope user agent-relay@agent-relay-marketplace`。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.6.3"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：**先把克隆更新到 v0.6.3**（`git -C <克隆> pull --ff-only`）；Claude 新会话直接读克隆目录，Codex 再执行
     一次 `codex plugin add`。克隆没更新时，下一步的 `upgrade` 会拿旧版 bridge 比较，报 `current` 而什么也不做。
2. **升级运行时**：关闭所有使用信箱的会话（所有 Claude Code 会话和 ChatGPT 应用），或按 README“升级运行时”只结束 bridge；
   在 macOS 自带的“终端”里确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。输出应为 `"state": "upgraded"`。
3. **新开 Claude Code 会话**；Codex 用 ⌘Q 完全退出 ChatGPT 应用再打开。
4. `doctor`：`runtime`、`probe`（10 个工具）、`host-entries`、`claude-plugin`、`notifications` 为 ok。

信箱和委派库的 schema 都没变，不需要迁移。

### 想退回 0.6.2

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件也退回 v0.6.2，然后新开会话。信箱和委派库不需要处理。
授予 terminal-notifier 的“自动化”权限不会自动撤销，不想保留可在系统设置里关掉。

### 已知问题

- 通知的点击动作只在装了 terminal-notifier 时有；`osascript` 通道只有文字。
- 后台会话（`claude --bg`）、tmux／screen／ssh 里的会话和位置判断不出来的通知没有点击动作；后台会话的通知写明
  `claude attach <编号>`。
- 点击 Claude 桌面应用或 Codex 的通知只把应用带到前台，不会跳到那个具体的会话或线程（没有公开的深链接格式，这一版没有做）。
- Codex 的通知只有在应用自己确认持有那个线程时才写“Codex app”并可点击；终端里的 Codex CLI 只写“Codex”。
- 只读的 `status` 报的是库里记下的状态，可能落后于宿主；只有 Claude Code 目标会同时给出当下看到的宿主状态，Codex 目标
  为 `unknown`。
- 以下待真实宿主验收时核对：升级运行时后，会话真的卡在授权上时自动弹出的通知带位置、点击能到对应的窗口或标签页
  （开发时是用新代码直接弹测试通知验证的：桌面应用、iTerm、Terminal、Codex 应用都通过）；在 Codex 的默认沙箱里
  `status` 和 `list` 不用提权就能回答并带 `readOnly: true`。
- 0.6.2 及更早版本列出的已知问题仍然存在，见下方各版本的“已知问题”。

## [0.6.2] - 2026-10-10

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，委派库仍为 schema 3。这一版修复
第二轮联调对 0.6.1 做真实宿主验收时发现的问题：Codex → Claude Code 的委派在真实宿主上续聊走不通、有时拿不到信箱工具；
升级后 Claude 侧实际用的是哪一份插件说不清。升级前先看这三点：

- **更新插件后要新开会话才生效**：Claude Code 会话一直用它启动时那份插件，已经开着的、关掉应用重开的、恢复的会话都还是
  旧的那份（见 README“更新插件”）。
- **bridge 有改动，要 `upgrade --confirm` 升级运行时**：`takeover-wake-rebind` 和 `holder-still-running` 两项升级运行时后
  才生效；其余在插件的 hooks、技能和文档里，更新插件并新开会话即生效。
- **行为收紧**：`bridge_register` 带 `takeover: true` 去接管一个**仍在运行的** Claude 会话的名字，现在会被拒绝并报
  `holder-still-running`；要接管，先关掉那个会话，或者换一个名字。

- **Codex → Claude Code 委派在真实宿主上走通**（模块 `claude-delegation-realhost`，D181–D183，第二轮联调对 0.6.1 的
  真实验收 H1、H2、L1）：只改插件的 hooks，更新插件即生效，不用升级运行时。
  - **已停止的会话能续聊（H1）**：Claude Code 2.1.295 停掉的后台会话在 `claude agents --json --all` 里是
    `state: "done"`，没有 `status` 和 `pid`。以前续聊一律答 `held/target-status-unknown`，0.6.1 修的“续聊带上全部
    限制”在真实宿主上根本走不到。现在这种会话按已停止处理，续聊和补发注册都走 `--resume`。
  - **resume 后改绑新任务**：`claude --bg --resume` 会新开一个后台任务，id 和 sessionId 都换了。以前 adapter 要求
    id 不变，于是记录进了 `unknown`。现在等 resume 打印出来的任务出现在同一项目的列表里，再把记录改绑到它。
  - **委派会话能拿到信箱工具（H2）**：信箱工具是延迟加载的，会话一个工具都没调用就结束这一轮的话，永远拿不到。
    现在启动时的工具白名单加了 `ToolSearch`（它只能加载白名单里本来就允许的工具），首轮和补发注册那一轮的提示词都
    要求：工具还没出现时不要结束这一轮，先读一次允许读的文件，再用 ToolSearch 加载并注册。
  - **续聊后拿回自己的信箱名**：resume 出来的是新会话，原名字还登记在已停止的旧会话上，注册会被拒。只有 resume
    那一轮的信封授权它接管自己这个名字（先 `takeover: true` 加 `wake: null`，审查类再绑 `wake: "auto"`）。
  - 未确认的一轮返回 `hostStatus: "unknown"` 和 `host-result-unknown`（以前把轮次编号填进了 `hostStatus`）；对
    `unknown` 记录续聊报 `delegation-state-unknown`，并说明下一步：先 cancel，再重新 create。
  - `prune --help` 写明 `--confirm ID,...` 只取消列出的 id。
- **说清楚 Claude 实际用的是哪一份插件**（模块 `install-truth`，D184–D185，第二轮联调对 0.6.1 的真实验收 M1、L2、
  L3、L5）：
  - **实测（2026-10-10）**：Claude Code 新会话（桌面应用自带的 2.1.293 和命令行 2.1.295 都一样）加载克隆目录
    （`readFromFolder`），没有它时才用缓存里的 `installPath`；`claude plugin list` 显示的版本号不代表实际加载的那份。
    会话一直用它启动时那份，恢复（resume）的会话也是，所以更新后要**新开会话**。`claude plugin update` 不带
    `--scope` 只更新当前目录那条项目级记录，用户级安装要用
    `claude plugin update --scope user agent-relay@agent-relay-marketplace`。README 新增“更新插件”一节。
  - **doctor 新增 `claude-plugin`**：只读，核对每个启用条目新会话会加载的那份副本的 `plugin.json` 版本，不一致时报 warn
    并给出命令；没被加载的旧缓存副本只顺带列出（含已删除文件夹的项目记录，不替你清理）；没有 `claude` 时 skip。
  - session-routing 列出每个选路字段允许的取值（与代码一致，有守护测试）；collab 给出 Claude 和 Codex 各一条可照抄的
    `bridge_register` 调用；名字被已停止的会话占着时默认建议换名，只有用户要原名才 takeover。
- **takeover 能换掉另一会话的唤醒绑定**（模块 `takeover-wake-rebind`，D186，2026-10-10 实测发现）：bridge 改动，
  **要用 `upgrade --confirm` 升级运行时才生效**（升级前先关掉所有会话，见 README 的升级说明）。
  - 以前名字已经绑定到另一个会话的唤醒时，`bridge_register` 带 `takeover: true` 和新的 `wake`（`"auto"` 或
    `{app, sessionId}`）会通过 takeover 检查，却在绑定那一步报 “Agent is already bound to another session”，注册失败；
    续聊的 Claude Code 委派用 `takeover: true, wake: "auto"` 重新注册自己的名字时就会撞上。现在 takeover 会在一个事务里
    换掉旧绑定，效果等同先 `wake: null` 再绑新会话：旧会话上还没发出的唤醒提醒取消，消息仍在收件箱里未读，注册结果照旧
    给出未读数和 “was taken over” 说明。
  - 不带 `takeover` 的拒绝、`wake: null`、省略 `wake` 与同一会话重复注册都不变；接口仍为 2.0，信箱 schema 仍为 5。
  - 0.6.2 委派信封里“先 `wake: null` 做 takeover，再 `wake: "auto"`”的绕行保留，旧运行时上仍然需要它。
- **takeover 不会抢走仍在运行的 Claude 会话的名字**（模块 `holder-still-running`，D187，第二轮联调审查 #74、#77 时提出）：
  bridge 改动，**要用 `upgrade --confirm` 升级运行时才生效**。
  - `bridge_register` 带 `takeover: true` 时，名字的原持有者（登记的主人，或名字的唤醒绑定所在的会话）如果是会话登记里
    读得到仍在运行的 Claude 会话，就拒绝并报 `holder-still-running`，什么都不改；要接管，先关掉那个会话，或者换名。
    **这收紧了以前的行为**：以前原会话还开着也能接管。
  - 登记里没有它（已停止）时照旧接管。读不到登记，或原持有者是 Codex 会话（查不到它是否存活）时也照旧接管，但结果的
    说明里如实写“未能确认原会话是否仍在运行”，不写成“已停止”。`reactivate` 加 `takeover` 同样适用。
  - 续聊的 Claude Code 委派接管的是自己已停止的旧会话，不受影响。

以上来自四个模块的 PR：`claude-delegation-realhost`（#73）、`takeover-wake-rebind`（#74）、`install-truth`（#77）、
`holder-still-running`（#79），spec 与计划见 #71、#72、#75、#78，收尾 #75、#76、#78；模块 PR 都经第二轮联调审查。

### 从 0.6.1 升级

1. 两个宿主都更新插件（详见 README“更新插件”）：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update --scope user agent-relay@agent-relay-marketplace`（不带 `--scope` 只更新当前目录那条项目级记录）。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.6.2"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：**先把克隆更新到 v0.6.2**（`git -C <克隆> pull --ff-only`）；Claude 新会话直接读克隆目录，Codex 再执行
     一次 `codex plugin add`。克隆没更新时，下一步的 `upgrade` 会拿旧版 bridge 比较，报 `current` 而什么也不做。
2. **升级运行时**：关闭所有使用信箱的会话（所有 Claude Code 会话和 ChatGPT 应用），或按 README“升级运行时”只结束 bridge；
   在 macOS 自带的“终端”里确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`（插件目录见 README“找到插件目录”）。
   输出应为 `"state": "upgraded"`；半路被打断时按 `status` 的提示执行 `recover --confirm`。宿主接入不用重做。
3. **新开 Claude Code 会话**（包括桌面应用的 Code 标签页）；恢复旧会话不算。
4. `doctor`：`runtime`、`probe`（10 个工具）、`host-entries`、`claude-plugin` 为 ok。`claude-plugin` 的说明里列出的
   “not loaded” 旧缓存副本不影响使用。

信箱和委派库的 schema 都没变，不需要迁移。

### 想退回 0.6.1

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件也退回 v0.6.1，然后新开会话。信箱和委派库不需要处理。
在 0.6.2 里续聊过的 Claude Code 委派，记录已经改绑到 resume 出来的新后台任务；退回后这些记录照常能查看和取消。

### 已知问题

- “恢复（resume）的会话仍用它最初那份插件”是协调方观测到的一例，没有在本机另行复现；稳妥的做法是更新后新开会话。
- Claude Code 的项目级插件记录（`scope: local`）可能还指向旧的缓存副本；实测有 `readFromFolder`（本地克隆安装）时它们
  不会被加载，`doctor` 只列出、不清理。
- 续聊的 Claude Code 委派，信封里仍然分两步接管自己的名字（先 `wake: null`，再 `wake: "auto"`），这样在还没升级运行时
  的 bridge 上也能用。
- Codex 持有者查不到是否存活，接管它的名字不会被拒绝，结果里会说明“无法确认”。
- Codex 侧的审查范围仍是软限制（每一轮都重复范围说明，但不能硬性拦截）。
- 以下待真实宿主验收时核对：连续十次 Codex → Claude Code 创建都能注册并回传；创建 → 停止 → 续聊后仍保留权限与范围并
  回传；接管仍在运行的 Claude 会话的名字被拒绝、关掉后成功；按“更新插件”做完后桌面 Code 标签页的新会话加载新版；
  Claude Code 自己是否已在会话等待授权时通知（A2）。
- 0.6.1 及更早版本列出的已知问题仍然存在，见下方各版本的“已知问题”。

## [0.6.1] - 2026-10-10

接口仍为 **2.0**（`interface.json` 不变，Spec Guard 0.56.0 或更新），信箱 schema 仍为 5，**委派库升到 schema 3**。这一版修复
第二轮联调对 0.6.0 的事后审查发现的问题，最要紧的是：已停止的 Claude Code 委派会话续聊时会丢掉创建时的全部限制。
`presence-polish` 和 `install-docs-accuracy` 改了 bridge，要升级运行时才生效；其余在插件的 hooks 和文档里，更新插件即生效。

- **说明与实际一致**（模块 `install-docs-accuracy`，D178–D180，第二轮联调事后审查第 3、4 条和 5c、5d）：
  - `install-codex`（含 `--approve-mailbox-tools`）的输出列出写进 `~/.codex/config.toml` 的每一张审批表
    （`[mcp_servers.agent_relay.tools.<工具>] approval_mode = "approve"`），补的时候只列补上的；行为不变。
  - collab 技能和 README 写明：Bypass permissions 下 Claude Code 会扣住别的会话发来的唤醒提醒（桌面应用里会过期），
    要收到需你自己把 `crossSessionInbound` 设为 `"accept"` 或换模式，agent-relay 不替你改。
  - README 新增“找到插件目录”，命令都改成 `<插件目录>/hooks/…`（以前写的是仓库里的 `plugins/agent-relay/hooks/…`，
    装了插件的人照抄会找不到）；collab 技能运行 `claude-allow-rules` 前先解析插件目录。
  - 改正“agent-relay 从不编辑设置文件”的说法：它不添加放行规则，`uninstall-claude` 只删除 0.4.0 及更早写下的拒绝规则。
  - session-routing：用户给的文字（选路 JSON 和 `resolve --name` 的名字）一律按 `shlex.quote` 规则用单引号引用，
    不用双引号；在 bash 和 zsh 下实测撇号、`$(…)`、反引号、`$HOME` 都原样传过去。
  - bridge（升级运行时后生效）：Housekeeper 清理已结束的审批等待期标记；`bodyOffset` 越界报错里的长度与判断一致。
- **在线状态与审批提醒的小修**（模块 `presence-polish`，D175–D177，第二轮联调事后审查 5a、5b、5e、5k）：bridge 改动，
  升级运行时后生效。
  - Claude Code 没给状态时间时，以前第一次审批提醒之后同一会话再也不会提醒；现在每次进入等待都会提醒一次。起始时间
    记在信箱旁的 `notified/` 下，同一信箱上的多个 bridge 共用，不会重复提醒。
  - 审批检查只看绑定了唤醒的 Claude 会话；会话登记目录读不到时显示“未知”，不再显示“已停止”。
  - `bridge_agents` 不再查询已退役身份的在线状态（列表里照常有 `retiredAt`，没有 `presence`），ChatGPT 卡住时列表
    不会被拖慢。
  - `bridge_inbox` 的 `bodyOffset` 超过正文长度时报错并写明长度；按 id 读已过期的消息仍然可以，返回里标明
    `deliveryState: "expired"`。
- **续聊保留创建时的全部限制**（模块 `delegation-continue-parity`，D171–D174，第二轮联调对 0.6.0 的事后审查）：
  已停止的 Claude Code 委派会话续聊时，以前只执行 `claude --background --resume <会话> <正文>`。实测 `--resume` 只保留
  对话、不保留参数：续聊那一轮会丢掉 `dontAsk`、工具白名单、`--strict-mcp-config` 和审查范围钩子，拿到 Bash、
  Write 和你自己的 MCP，范围外的文件也读得到。现在续聊和创建用同一个函数拼这些限制，每一轮都带上；范围也随
  每一轮重复（Codex 只有这份文字约束）。还在运行的会话照旧走原进程唤醒，限制本来就在。
  - **委派库升到 schema 3**：新增 `scope`（范围）和 `state_reason`（状态原因）两列，打开时原地迁移；迁移前在同一
    目录留一份 `delegation.schema2.sqlite`（0600）。迁移在一个事务里完成，中途失败就保持 schema 2，下次再迁。
    0.6.1 之前创建的只读审查没有记录范围，续聊会报 `scope-unknown`，需要重新创建；开发类委派照常续聊。
    `status` 等输出新增 `stateReason`。
  - **`prune --confirm <短编号,…>`**：只取消预览时列出、现在仍然卡住且宿主不在的记录；预览之后才卡住的不会被顺带
    取消；找不到、有歧义、宿主仍在或无法确认的列在 `skipped` 里并写明原因；不带编号报 `prune-ids-required`。
    （0.6.0 的 `prune --confirm` 不带编号，会取消确认时扫描到的全部记录。）
  - **预检认服务器级规则**：`mcp__agent-relay` 这样的规则覆盖该服务器的全部工具，与 Claude Code 一致。
  - **范围钩子**：Glob 同时检查 `path` 和 `pattern` 实际指向的位置（`../x`、绝对路径）；生成的设置写入
    `"disableAllHooks": false`。实测项目设置 `disableAllHooks: true` 会让钩子失效，命令行设置能盖过它。
  - 删去 host-native 留下的 `plan`/`dontAsk` 分支；未知意图报 `permission-intent-unsupported`。

以上来自三个模块的 PR：`delegation-continue-parity`（#64）、`presence-polish`（#66）、`install-docs-accuracy`（#68），
spec 与计划见 #63、#65、#67，收尾 #69；三个模块 PR 都经第二轮联调审查。

### 从 0.6.0 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.6.1"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：**先把克隆更新到 v0.6.1**（`git -C <克隆> pull --ff-only`），Claude 无需其他操作，Codex 再执行一次
     `codex plugin add`。克隆没更新时，下一步的 `upgrade` 会拿旧版 bridge 比较，报 `current` 而什么也不做。
   - **更正（0.6.2）**：Claude 这边还要**新开会话**才会用上新版，已经开着的、关掉应用重开的、恢复的会话都还用旧的那份；
     从 GitHub 装的，`claude plugin update` 要加 `--scope user`，不加只更新当前目录那条项目级记录。见 README“更新插件”。
2. **升级运行时**：关闭所有使用信箱的会话（所有 Claude Code 会话和 ChatGPT 应用），或按 README“升级运行时”只结束 bridge；
   在 macOS 自带的“终端”里确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`（插件目录见 README“找到插件目录”）。
   输出应为 `"state": "upgraded"`；半路被打断时按 `status` 的提示执行 `recover --confirm`。宿主接入不用重做。
3. `doctor`：`runtime`、`probe`（10 个工具）、`host-entries` 为 ok。
4. 委派库在第一次使用 0.6.1 的委派命令时**自动从 schema 2 升到 3**，升级前在 `~/.agent-relay/delegation/` 留一份
   `delegation.schema2.sqlite`。不需要手动操作。

### 想退回 0.6.0

关掉所有会话后 `rollback --confirm` 退回运行时，并把两个宿主的插件也退回 v0.6.0。**委派库也要退回**：0.6.0 不认 schema 3，
要用升级时留下的 `~/.agent-relay/delegation/delegation.schema2.sqlite` 替换 `delegation.sqlite`（替换前把当前文件另存一份；
此后在 0.6.1 里新建或推进的委派记录不会保留）。信箱 schema 没变，不需要处理。

### 已知问题

- 0.6.1 之前创建的只读审查委派没有记录范围，续聊会报 `scope-unknown`，需要重新创建；开发类委派照常续聊。
- Codex 侧的审查范围仍是软限制（每一轮都重复范围说明，但不能硬性拦截）。
- 以下待真实宿主验收时核对：从 Codex 委派给 Claude Code 的审查续聊后仍保留权限与范围；Claude Code 自己是否已在会话等待授权
  时通知（A2）；auto 模式的 Claude 被唤醒；Codex 第一次创建能否成功（B1）；转义多的长消息分段是否超过宿主输出上限；
  文档里的 `printf … | python3` 能否命中现有放行规则；`--user-environment` 下 `Skill` 是否需要放行规则。
- Codex 等待授权时在会话目录里仍显示为运行中。
- 0.6.0 及更早版本列出的已知问题仍然存在，见下方各版本的“已知问题”。

## [0.6.0] - 2026-10-09

信箱 schema 仍为 5，委派库结构仍为 2。

**接口 2.0（破坏性变更）**：这一批（第二轮联调）改变了对外行为——`bridge_send` 不再回显正文（`long-messages`）、
同宿主委派与 `host-native` 委派意图删除（`delegation-cross-host`）、委派控制器的 `--host-permission` 参数删除、
由 `--user-environment` 取代（`delegation-user-context`）、被唤醒的 Codex 回合不再被强制降权（`wake-any-mode`）。`interface.json` 只改版本号为 `2.0`，`status` 命令和它的 `{ready, setup}` 输出不变；
需要 Spec Guard 0.56.0 或更新（接受 `>=1.0,<3.0`）。

- **委派的范围、名字与清理**（模块 `delegation-hygiene`，D166–D170，第二轮联调 B4、B5）：只读审查可用
  `create --scope <路径>` 限定范围（开发类不支持），结果要求列出读过的文件；Claude Code 会话还用 PreToolUse 钩子硬性
  拒绝范围外的 Read、Grep、Glob（本机实测：`dontAsk` 下只放行 `Read(README.md)` 拦不住，钩子能拦住），Codex 为软限制。
  新增只读的 `resolve --name`，按你起的名字查到委派会话的信箱名；新增 `prune`，先列出一小时以上卡在
  `creating`/`unknown` 的记录，`--confirm` 才标为取消（宿主是否还在无法确认的需加 `--include-unknown-hosts`），
  不删除记录、不碰宿主。
- **委派可选加载用户环境，预检与实际一致**（模块 `delegation-user-context`，D162–D165，第二轮联调 B2、B3）：Codex 创建
  Claude Code 会话时可加 `--user-environment`（默认关），被委派的会话加载用户、项目、本地三层设置和 skill（例如带上
  spec-guard 的阶段上下文），工具白名单只多 `Skill`，权限模式与其他限制不变；Claude Code → Codex 不支持该选项。
  预检读取的设置层与会话实际加载的一致：选了用户环境才读 `~/.claude/settings.json`；默认沙箱缺放行时说明全局 allow
  不生效。`permissions` 输出列出实际读取的文件。原来只有 `host-native` 用的 `--host-permission` 参数由
  `--user-environment` 取代。
- **委派只保留两个跨宿主方向，Codex 第一次就能创建**（模块 `delegation-cross-host`，D158–D161，第二轮联调 B1、B6）：
  委派只做 Claude Code → Codex 与 Codex → Claude Code，同宿主请求以 `same-host-unsupported` 拒绝（旧记录可查、可取消，
  不能继续）；从未生效过的 `host-native` 委派意图删除（**破坏性变更**，属于接口 2.0）。Codex 里运行会写状态的命令时
  一开始就申请沙箱外写入，不再先失败再重试；写不进去时控制器返回 `state-not-writable` 和下一步，不再抛报错堆栈。
  Claude Code 里装了 delegate 插件时，“派给 Codex”交给它，agent-relay 的委派只做后备。
- **信箱的几处小修**（模块 `mailbox-polish`，D154–D157，第二轮联调 A5–A7）：收件箱与等待返回本次读取之后的投递状态，
  收件方用 `replyTo` 回复原消息也算送达证据，送达并回复过的消息不再停在 `unknown`；新增只读命令
  `native_collaboration_adapters.py claude-allow-rules`，打印 Claude Code 一次性放行 10 个信箱工具的精确规则（不改你的
  设置文件），README 提醒 Claude Code 信任弹窗默认选中 “No, exit”；session-routing 改用管道传 JSON，Codex 只读沙箱里
  不再失败。bridge 改动，升级运行时后生效。
- **长消息不再撑爆上下文**（模块 `long-messages`，D150–D153，第二轮联调 A3）：`bridge_send` 的结果只给编号、状态、
  `bodyLength` 和警告，不再回显正文（**破坏性变更**，属于接口 2.0）；分页预算按接近 token 的份数计算（ASCII 算 1、其他
  字符算 4），中文一页约 1.2 万字，不再超过宿主上限；`bridge_inbox` 新增 `messageId` 与 `bodyOffset`，可以一段段读完
  一条长消息，不需要 Bash；任何被截断的正文都附 `nextOffset` 和写明下一次调用的 `continue` 行。bridge 改动，升级运行时后生效。
- **会话目录看得出谁在、谁在等你**（模块 `presence-and-approval`，D146–D149，第二轮联调 A2、A4）：`bridge_agents` 每个
  身份新增 `presence`（运行中、等待授权、等待输入、已停止、未知），Claude 读 Claude Code 自己的会话登记，Codex 问 ChatGPT
  应用这个任务是否打开；给等授权或已停止的会话发消息时，发件方会收到提示；Claude 会话卡在授权弹窗、发给它的消息还没
  处理时，本机通知你一次，只通知、不代批；doctor 与目录用同一套状态词。bridge 改动，升级运行时后生效。
- **任何权限模式都能绑定唤醒，被唤醒的回合按会话自己的设置运行**（模块 `wake-any-mode`，D140–D145，第二轮联调 A1）：
  Claude 的 auto 模式、Codex 的“帮我批准”下都可以加入并绑定唤醒。bridge 不再把被唤醒的 Codex 回合改成“用户审批 +
  只读沙箱”（撤销 codex-gated-wake D65，用户 2026-10-09 确认），连带删除 ChatGPT 26.930 版本门槛、唤醒后读记录核对和
  `codex-gate.off`；旧版本留下的 `codex-gate.off` 不再使用，可以自己删掉。来信仍是不可信内容、不构成授权，会话需要更高
  权限时照常自己向你申请。**风险**：自动审查模式下，被唤醒那一轮的操作不一定经过你本人。bridge 改动，升级运行时后生效。
- **CI 按改动决定跑不跑**（模块 `ci-on-demand`，D135–D139）：只改 `CLAUDE.md`、`AGENTS.md`、`spec/`、`tasks/`、`.agent/` 的 PR
  和推送，四个必需检查直接通过、不跑测试；其余改动照常跑 Python 3.9/3.14 × Node 22/24 全矩阵。判断在每个任务内部做
  （`scripts/ci_scope.py`），不用路径过滤，所以必需检查不会卡在“等待中”；拿不准时一律全量。新增守护测试，测试跑到的代码
  一旦引用这些路径就变红。每周一 03:00 UTC 定时全量跑一次。只改 CI，不影响插件与运行时。
- **升级说明写清楚怎么停 bridge**（模块 `upgrade-restart-note`，D132–D134，0.5.2 E1 验收发现 F2）：README“升级运行时”与
  collaboration-ops 技能写明两种方式——退出应用后重开；或用 `pkill -TERM -f "[a]gent-relay/runtime/dist/server.js"` 只结束
  bridge（方括号让它不会结束执行它的 shell），这时 ChatGPT 应用要 ⌘Q 完全退出再打开，否则已打开的 Codex 线程会一直报
  “Transport closed”。技能要求 agent 只有在用户明确同意这一步后才执行 `pkill`。只改文档。
以上来自第二轮联调这一批的 PR：`wake-any-mode`（#54）、`presence-and-approval`（#55）、`long-messages`（#56）、
`mailbox-polish`（#57）、`delegation-cross-host`（#58）、`delegation-user-context`（#59）、`delegation-hygiene`（#60），
以及之前的 `upgrade-restart-note`（#48）和 `ci-on-demand`（#51–#53）。

### 从 0.5.2 升级

1. **先把 Spec Guard 升到 0.56.0 或更新。** 更早的 Spec Guard 只接受接口 1.x，会把 agent-relay 2.0 报成不可用。
2. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.6.0"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.6.0 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
3. **升级运行时**（这一版改了 bridge）：关闭所有使用信箱的会话（所有 Claude Code 会话和 ChatGPT 应用），或按 README
   “升级运行时”只结束 bridge；在 macOS 自带的“终端”里确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。半路被打断时按 `status` 的提示执行
   `recover --confirm`。宿主接入不用重做。
4. `doctor`：`runtime`、`probe`（10 个工具）、`host-entries` 为 ok。旧版本留下的 `codex-gate.off` 不再使用，可以自己删掉。
5. 想退回 0.5.2：关掉所有会话后 `rollback --confirm`，并把两个宿主的插件也退回 v0.5.2。信箱与委派库的结构
   没变，回退不需要迁移；Spec Guard 0.56.0 也接受 0.5.2 的接口 1.4。

从更早的版本升级：按对应版本的说明做完宿主那边的步骤，把 `ref` 换成 `"v0.6.0"` 更新插件，再做上面第 1、3、4 步。

### 已知问题

- Codex 侧的审查范围（`--scope`）只是软限制：范围写进约束、结果列出读过的文件，但不能硬性拦截。
- 选了 `--user-environment` 的 Claude Code 会话，`Skill` 工具是否还需要单独的放行规则，以及 Codex 在只读沙箱里申请沙箱外
  写入时的具体提示，还要在真实宿主验收时核对。
- 自动审查模式（Claude 的 auto、Codex 的“帮我批准”）下，被唤醒那一轮的操作不一定经过你本人（`wake-any-mode` 的风险说明）。
- 0.5.2 及更早版本列出的已知问题仍然存在，见下方各版本的“已知问题”。

## [0.5.2] - 2026-10-09

接口仍为 **1.4**，信箱 schema 仍为 5，委派库结构仍为 2。这一版收尾 0.4.0 架构审核剩下的发现：状态迁移、委派的并发与
首次建库、确认与唤醒任务的事务。只有 `ack-wake-atomic` 改了 bridge，要升级运行时才生效；其余都在插件的 hooks 里，
更新插件即生效。

- **确认与关闭唤醒任务一起完成**（模块 `ack-wake-atomic`，D130，0.4.0 架构审核）：`bridge_ack`（以及带确认的
  `bridge_wait`）以前先在自动提交里记下确认，再另开事务关闭对应的唤醒任务，多条消息也是逐条提交；中途出错或被杀会留下
  “消息已确认、唤醒任务还待发”，之后可能再提醒一次收件人。现在一次确认的全部消息与它们的唤醒任务在同一个事务里完成，
  要么都成功，要么都不变；返回值、重复确认与只能确认发给自己的消息不变。bridge 改动，升级运行时后生效。
- **多个进程同时首次打开委派库不再报错**（模块 `delegation-store-init`，D127、D128，`delegation-claim` 实测时发现）：以前几个
  进程同时第一次创建 `~/.agent-relay/delegation/` 时，可能报 “state directory could not be created” 或 “delegation database
  schema is incomplete”（主分支代码复现 30 次失败 3 次）；建库进程若在建表前死掉，留下的空库文件以后每次都被拒绝。现在目录被
  别的进程抢先建好时照常检查后使用，每个打开的进程都在写事务里给空库（版本 0 且没有任何表）建表，其他进程等它完成；已有
  内容但结构不对的库照旧拒绝，目录、文件与附属文件的检查不变。委派库结构仍为 2。合并后的审查修正：版本 0 但含有视图、索引或
  触发器的外来库也不算空库、不会被补表；已建好的库打开时不再拿写锁（以前别的进程持有写锁时，打开会等 5 秒后报
  “delegation database is corrupt”）。
- **委派一次只有一个调用能碰到宿主**（模块 `delegation-claim`，D122–D125，0.4.0 架构审核）：以前用同一个启动键并发创建时，
  两个调用都会启动宿主会话（Codex 发两次 `thread/start`），并发追问会发出两轮，后到的那个在宿主已经动了之后才失败。现在
  控制器在调用 Claude/Codex 适配器之前先认领这个委派（`~/.agent-relay/delegation/claims/<id>.lock` 上的 flock，进程死掉
  自动释放）：另一个调用正在处理时返回 `prerequisite: operation-in-progress`，什么都不启动；上一次在半路被杀时，下一次调用
  把记录记为 `unknown` 并返回 `previous-operation-interrupted`，绝不再启动一次。委派库结构不变（仍是 2），插件更新即生效，
  不用升级运行时。session-delegation 技能与接口文档写明这两个结果（D126）。
- **状态迁移一次只跑一个，失败了就换回去**（模块 `state-migration-safety`，D116–D119，0.4.0 架构审核 B6、C11）：
  `state_migration.py migrate --confirm` 以前没有互斥，也不检查 agent-relay 自己的信箱服务，却会删掉目标信箱文件再复制进去；
  中途出错或被杀会留下“目标信箱已有数据、永远不能重试”的半截状态。现在同一时间只允许一次迁移（对 `~/.agent-relay` 目录加
  锁，不留锁文件），agent-relay 的信箱服务在运行时也拒绝；信箱、data 和委派目录先在旁边准备好、核对行数，再整体换上，每一步
  前写 `state-migration.json`；任何一步出错或行数不符都换回原样（以前行数不符时会把复制的数据留在原处），没换成的那份保留为
  `.state-migration-failed-<时间>`，被换下的目录在成功后也保留。同一秒内已有备份时改用 `-1` 后缀。
- **`state_migration.py recover --confirm`**（模块 `state-migration-safety`，D120）：迁移半路被杀时，`detect` 报 `interrupted`、
  `migrate` 拒绝执行，这条命令按记录回到迁移前的样子（只回退、不补完），之后可以再迁移。接口文档 §13、README 与
  collaboration-ops 技能写明这些；`interface.json` 仍为 1.4（D121）。
以上来自五个 PR：`state-migration-safety`（#41）、`delegation-claim`（#42）、`delegation-store-init`（#43、#44）、
`ack-wake-atomic`（#45）。

### 从 0.5.1 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.5.2"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.5.2 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
2. **关闭所有使用信箱的会话**（所有 Claude Code 会话和 ChatGPT 应用），在 macOS 自带的“终端”里确认
   `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。半路被打断时按 `status` 的提示执行
   `recover --confirm`。宿主接入不用重做。
3. `doctor`：`runtime`、`probe`（10 个工具）、`host-entries` 为 ok。
4. 想退回 0.5.1：关掉所有会话后 `rollback --confirm`，并把两个宿主的插件也退回 v0.5.1（只回滚运行时也能用，但 doctor 的
   `runtime` 会一直 warn “bridge is older than this plugin's” 并提示再升级）。

从更早的版本升级：按对应版本的说明做完宿主那边的步骤，把 `ref` 换成 `"v0.5.2"` 更新插件，再做上面第 2–3 步。

### 已知问题

- 查看委派状态（`status`）不拿认领：它与一个正在进行的 `continue` 同时推进同一条记录时，其中一方可能得到
  “invalid-state-transition” 错误；状态转换都在事务里并检查合法性，不会因此重复碰到宿主，再查一次 `status` 即可。
- 0.5.1、0.5.0 列出的已知问题仍然存在，见下方各版本的“已知问题”。

## [0.5.1] - 2026-10-08

接口仍为 **1.4**，信箱 schema 仍为 5。两处修正都来自 0.5.0 的真机复验：bridge 的 CLI 和 MCP 服务在没有指定信箱时，不再退回
上游的默认库 `~/.local/share/claude-codex-bridge/bridge.sqlite`。agent-relay 自己的启动方式（宿主接入、`probe`、Codex 委派、
退役脚本）本来就指定信箱，行为不变。

- **MCP 服务也不再碰上游默认库**（模块 `server-db-guard`，D114）：没有设 `BRIDGE_DB_PATH` 就启动 `dist/server.js` 时，以前会
  打开（不存在就新建）`~/.local/share/claude-codex-bridge/bridge.sqlite`，变成一个只有它自己看得到的信箱，注册和发出的消息
  无人收到；现在在打开任何数据库之前就拒绝启动，以 2 退出，并在日志里说明服务由 `native_collaboration_adapters.py
  install-claude / install-codex` 接入的宿主启动。宿主接入、`probe` 和 Codex 委派本来就传这个变量，不受影响。万一宿主里
  agent-relay 显示连接失败（例如手改过的条目没带这个变量），运行 `doctor`：`host-entries` 会判为 fail（“entry points at another
  runtime”），按提示重新执行 `install-claude` / `install-codex` 即可。
- **CLI 的 `retire` 不再碰上游默认库**（模块 `retire-cli-guard`，D111、D112，0.5.0 真机复验发现 F1）：直接运行
  `node ~/.agent-relay/runtime/dist/cli.js retire <名字>` 而没有设 `BRIDGE_DB_PATH` 时，以前会打开（不存在就新建）
  `~/.local/share/claude-codex-bridge/bridge.sqlite` 并在那里退役，现在在打开任何数据库之前就拒绝，以 2 退出，并提示改用
  `native_collaboration_retire.py --name <名字> --confirm-retire`。`BRIDGE_DB_PATH` 为空白也算没设；经 Python 脚本退役不变，
  帮助里写明这一点。

以上改动都在 bridge 里，要升级运行时才生效（见下）。两个模块：`retire-cli-guard`（#37）、`server-db-guard`（#38）。

### 从 0.5.0 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.5.1"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.5.1 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
2. **关闭所有使用信箱的会话**（所有 Claude Code 会话和 ChatGPT 应用），在 macOS 自带的“终端”里确认
   `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。半路被打断时按 `status` 的提示执行
   `recover --confirm`。宿主接入不用重做。
3. `doctor`：`runtime`、`probe`（10 个工具）、`host-entries` 为 ok。宿主里 agent-relay 若显示连接失败，见上面 `server-db-guard`
   一条。
4. 想退回 0.5.0：关掉所有会话后 `rollback --confirm`，并把两个宿主的插件也退回 v0.5.0。只回滚运行时也能用（两版工具集合
   相同，探针照常列出 10 个工具），但 doctor 的 `runtime` 会一直 warn “bridge is older than this plugin's” 并提示再
   `upgrade --confirm`，`status` 的 `bridge.current` 为 false。

从更早的版本升级：按 0.5.0 的说明做完宿主那边的步骤，把 `ref` 换成 `"v0.5.1"` 更新插件，再做上面第 2–3 步。

### 已知问题

- 0.5.0 列出的已知问题仍然存在（状态迁移工具不在恢复范围内、编排表保留、读取不鉴权等），见下方 0.5.0 的“已知问题”；其中
  退回 0.4.0 时不连插件一起退回，探针会判 fail；退回 0.5.0 时探针能过，但 doctor 的 `runtime` 会 warn（见上面第 4 步）。
- doctor 的 `host-entries` 对缺少 `BRIDGE_DB_PATH` 的条目报的是 “entry points at another runtime”，不会单独点明缺这个变量。

## [0.5.0] - 2026-10-08

接口升到 **1.4**（`interface.json`）：`readRecorded` / `readNote` 以及运行时的 `rollback`、`recover` 命令和 `interrupted` 状态
都是 1.x 内的兼容新增；Spec Guard 的探测范围 `>=1.0,<2.0` 不用改。这一版来自 0.4.0 的架构审核：删掉一直禁用的 Codex
编排器和上游 TS CLI 的控制面，修正“别人读一眼就算已读”，让运行时的升级、重装可以恢复，并新增回滚命令。信箱 schema 仍为 5。

- **升级中断后能恢复**（模块 `upgrade-recovery`，D104、D105、D109）：运行时的切换（升级、重装、回滚）在旁边写一份
  `runtime-swap.json` 记录进行到哪一步。半路停下时 `status` 报 `interrupted`，`install`、`upgrade`、`uninstall` 拒绝执行；新命令
  `recover --confirm` 一律回到切换前的运行时（不往前补完），信箱和数据搬回原处、核对行数，没换成的那份保留为
  `.runtime-<类型>-failed-<时间>` 供查看。
- **升级与重装当场回退**（模块 `upgrade-recovery`，D106、D107）：搬信箱、撤下旧运行时、换上新的、验证，任何一步出错（包括最后一次
  改名）都立刻回到原来的运行时，不再留下没有 `runtime/` 的状态；临时目录名带随机后缀，失败时只删本次自己建的（以前重装失败会按
  “同一秒”的名字删掉别人的目录）。
- **`rollback --confirm`**（模块 `upgrade-recovery`，D108）：一条命令回到最新的 `runtime.previous-*`，信箱和数据一起带过去；先备份信箱、
  记录切换日志、核对行数；当前版本保留为 `runtime.rolled-back-<时间>`，什么都不删。要求运行时就绪、没有 bridge 在跑。升级结果里的
  手工回滚步骤改为指向这条命令；旧版插件只认 schema ≤ 4 的提醒照旧附在结果里。
- **doctor 与文档**（模块 `upgrade-recovery`，D109、D110）：有切换日志时 doctor 的 runtime 检查判为 fail，下一步指向
  `recover --confirm`（以前会叫你重新 install）；日志读不了时也判 fail、不崩溃。README 升级段落、collaboration-ops 技能和接口文档
  §2.3 写明 `rollback`、`recover` 与 `interrupted`，作为 1.4 内的新增。
- **Spec Guard 看到的提示也指向 recover**（模块 `upgrade-recovery`，第二轮联调审查 #34 发现）：`relay_status.py`（`interface.json` 的
  `status` 命令）在切换中断时给出 recover 的指引，不再叫你去安装（安装会被拒绝）；切换记录读不了时也照常回答，提示交给人检查，
  不再报错退出。
- **只有本人读取才算已读**（模块 `inbox-read-receipt`，D99、D100）：`bridge_inbox` 和不确认的 `bridge_wait` 只有在调用方就是该
  身份时才记已读、刷新活跃时间，`bridge_outbox` 同理只在本人查看时刷新活跃时间。以前任何会话读一眼别人的收件箱，消息就变成
  `accepted`，还在等待的唤醒任务也被关掉，真正的收件人从此不会被提醒。读取仍不鉴权；结果新增 `readRecorded`（总是有）和
  `readNote`（为 false 时说明原因；bridge 重启后的 Codex 会话读自己的身份时会看到它，按提示重新注册即可）。
- **接口 1.4**（模块 `inbox-read-receipt`，D101）：`interface.json` 升到 1.4，`readRecorded` / `readNote` 是 1.x 内的兼容新增，接口文档
  §2.1 与“Message read”一行写明只有本人读取才算；Spec Guard 的探测范围 `>=1.0,<2.0` 不用改。
- **bridge 的 TS CLI 只留 `retire` 和 `help`**（模块 `legacy-cli-cleanup`，D95）：上游的 setup、doctor、status、demo、prune、backup、
  rollback、uninstall 都删了——安装、升级、体检和卸载只认 agent-relay 的 Python 运行时（这个 CLI 本来就不在 PATH 上，唯一的
  调用方是身份退役脚本）。命令写错时打印用法并以 2 退出；`retire` 的输出和退出码不变。
- **名字统一为 agent-relay**（模块 `legacy-cli-cleanup`，D96）：信箱服务在 MCP 握手里自报 `agent-relay`，日志前缀 `[agent-relay]`；
  bridge 的 npm 包改名 `agent-relay-bridge`，只留一个 bin。发给 Claude/Codex 应用接口的 `clientType` 和默认数据目录名
  （agent-relay 总是指定信箱路径，用不到它）保持原样。
- **doctor 去掉 `--claude-settings`**（模块 `legacy-cli-cleanup`，D97）：上个模块起 doctor 已不读 Claude 设置文件；卸载用的同名
  选项在 adapters 里，照旧保留。
- **bridge 文档跟上**（模块 `legacy-cli-cleanup`，D98）：bridge 的 README、INSTRUCTIONS、BACKGROUND-WAKE 的安装、维护、存储与日常
  维护改为 agent-relay 的 Python 命令和 `~/.agent-relay/runtime`；README 里残留的 Codex worker 斜杠命令一节（上个模块漏删）一并
  去掉；channel 启动参数改为 `server:agent-relay`。
- **删除 Codex 编排器**（模块 `orchestrator-removal`，D90、D91、D93）：bridge 不再注册 `ask_codex`、`review_with_codex`、
  `bridge_orchestrate_codex`、`bridge_continue_codex`、`bridge_orchestration_wait`、`bridge_orchestration_status` 和
  `bridge_retire`，MCP 服务只提供十个信箱工具。这七个工具在所有宿主上本来就是禁用的；委托 Codex 改由 delegate 插件负责。
  身份退役仍用 CLI 的 `retire`。`orchestrator.ts`、`simple-tools.ts`、`process-info.ts` 及其测试一并删除，tag `v0.4.0`
  保留最后一份。信箱里的编排表原样保留、不再读写；doctor 不再检查 Codex CLI，`status` 和 doctor 不再统计 Codex runs，
  `BRIDGE_WORKTREE_ROOT` 与 `smoke:orchestrator` 脚本一并去掉。
- **工具集合由运行时探针强制**（模块 `orchestrator-removal`，D91、D92）：`probe` 要求 MCP 服务提供的工具与十个信箱工具
  完全一致，多一个或少一个都判为 invalid 并写明是哪个。`install-claude` 不再往 Claude 设置里写拒绝规则（已没有可拒绝的
  工具），也不再改动设置文件；0.4.0 写下的七条规则升级后留着无害，`uninstall-claude` 照旧识别并移除，doctor 不再要求它们。
  Codex 那边“始终允许”留下的任何审批子表，卸载时照旧一并清掉。
- **文档**（模块 `orchestrator-removal`，D94）：bridge 的 README、INSTRUCTIONS、CHANGELOG，接口文档 §2.2，collaboration-ops 与
  session-delegation 技能，以及本 README 的卸载说明，都改为“编排工具已删除”；旧名字只留在删除说明和历史里。

以上 bridge 改动都要升级运行时才生效（见下）。四个模块：`orchestrator-removal`（#31）、`legacy-cli-cleanup`（#32）、
`inbox-read-receipt`（#33）、`upgrade-recovery`（#34）。

### 从 0.4.0 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：把 `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.5.0"`（自己改，改前留一份
     副本），再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.5.0 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
2. **关闭所有使用信箱的会话**：所有 Claude Code 会话，以及 ChatGPT 应用（Codex 的 bridge 由它启动）。在 macOS 自带的
   “终端”里（不要在会话里）确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。这次升级已经由 0.5.0 的代码执行：写切换记录、
   出错当场回退；万一半路被打断，`status` 会报 `interrupted`，按提示执行 `recover --confirm`。信箱先备份，schema 不变。
3. 宿主接入不用重做：信箱工具的预先批准不变；0.4.0 写进 Claude 设置的 7 条禁用规则留着无害（它们禁用的工具已经不存在），
   卸载时照旧移除。
4. `doctor`：`runtime` 和 `probe` 为 ok，`probe` 列出 10 个工具；不再有 Codex CLI 一项。preflight 显示
   `runtime bridge current`、各插件副本 `current`。
5. 升级后的行为：
   - 重开会话后各自重新注册一次名字。Codex 会话在 bridge 重启后读自己的收件箱，若结果里 `readRecorded` 为 false，按
     `readNote` 的提示用同一个名字再注册一次。
   - 读别人的收件箱不再把消息记为已读，收件人仍会被提醒。
   - 想退回 0.4.0：关掉所有会话后 `rollback --confirm`，并把两个宿主的插件也退回 v0.4.0（见“已知问题”）。

从更早的版本升级：先按各版本的说明做完宿主那边的步骤（从 0.2.x 来的要做 0.3.0 说明里的第 2 步），把 `ref` 换成
`"v0.5.0"` 更新插件，再做上面第 2–5 步（一次 `upgrade --confirm` 即可）。

### 已知问题

- `rollback --confirm` 只换运行时，不换插件：0.5.0 插件的探针要求恰好 10 个工具，回到 0.4.0 的运行时后 doctor 的 `probe`
  会判 fail，要把插件一起退回 v0.4.0。
- 一次性的状态迁移工具（`state_migration.py`）不在这次的恢复范围里：它仍然不是独占执行，中途失败也不会自动回退。
- 信箱里的编排表原样保留、不再读写；以后是否清理另行决定。
- 读取收件箱仍不鉴权：身份按“同一用户、同一台 Mac”的威胁模型处理，Codex 自报的线程编号不作为凭证。
- 0.4.0 列出的已知问题仍然存在（通知横幅、专注模式等），见下方 0.4.0 的“已知问题”。

## [0.4.0] - 2026-10-08

接口升到 **1.3**（`interface.json`）：`bridge_register` 的 `host`、`bridge_agents` 的 `waiting` 与 `host.verified` 都是
1.x 内的兼容新增；Spec Guard 的探测范围 `>=1.0,<2.0` 不用改。其他通知渠道的评估（Codex App 自己的提示、弹窗、
terminal-notifier）见 `spec/acceptance-030-gaps.md` D79；其中“terminal-notifier 未安装”一条已由 `notify-channel` 修正：
装了就用它（见下）。等待列表仍是一定看得到的地方。

- **doctor 按实际通道判断通知**（模块 `notify-channel`，D87）：找到合格的 terminal-notifier 时看它在通知中心的授权，否则看
  脚本编辑器；脚本编辑器无法被允许（它从不申请），所以提示改为“装 terminal-notifier（你决定）或用等待列表”，不再让你去
  设置里找它。`--test-notification` 走同一通道并写明用的哪个。
- **通知改用 terminal-notifier（如果装了）**（模块 `notify-channel`，D83、D84、D86，E2 的根治）：脚本编辑器从未申请通知权限，
  连“系统设置 → 通知”的列表里都没有它，`osascript` 发出的通知全被丢掉。现在只在 Homebrew 的固定路径（`/opt/homebrew/bin`、
  `/usr/local/bin`，从不按 PATH 找）找到合格的 terminal-notifier 时用它：参数只有 `-title`、`-subtitle`、`-group`，正文走
  标准输入，对端写的名字和内容都不会成为选项；2.0.0 与 3.1.0 实测一致。找不到时照旧用 `osascript`，失败也不补发第二条。
- **通知说清是什么事**（模块 `notify-channel`，D89、D89a，用户确认推翻 D67 的“不含正文”）：标题 `agent-relay · <发件会话> →
  Codex`，副标题 `#<编号> · <收件身份> · <原因>`（原因保留“该做什么”，最长 80 字），正文是消息开头最多 60 字的单行预览
  （控制字符与换行变空格，超长加 `…`）。信箱目录放 `notify-preview.off` 恢复旧样式（不含正文）。预览会出现在锁屏和共享
  屏幕上。
- **CI**（模块 `ci-macos`，D80）：GitHub Actions 在 `macos-15` 上为每个 PR 和 `main` 跑 `scripts/validate.sh`（含 bridge 的
  `npm run check`，不允许跳过），Python 3.9（苹果命令行工具自带）/ 3.14 × Node 22 / 24 四个组合；actions 按 SHA 固定，令牌
  只读。是否设为必需检查由维护者决定（README“开发与 CI”）。
- **`validate.sh` 在 Node 22 上也数对 bridge 测试**（模块 `ci-macos`，CI 首跑发现）：Node 22 在非终端下把汇总打印成
  TAP（`# tests 154`），原来只认 Node 24 的 `ℹ tests 154`，于是显示 `?`、总数少 154；现在两种都认。CI 也要求 bridge
  检查后面有测试数，不再接受 `?`。
- **doctor 写明用的是哪个 Python 和 Node**（模块 `ci-macos`，D81）：新增 `toolchain` 检查，无论是否装了运行时都给出 Python
  路径与版本、Node 路径、版本与来源；找不到可用的 Node 时 warn。
- **发给收不到提醒的身份时，发件方会得到警告**（模块 `acceptance-030-gaps`，D72，0.3.0 验收发现 E1）：收件方既没绑定唤醒、
  bridge 也不知道它在哪个宿主（例如以 `wake: null` 注册的 Codex 任务）时，`bridge_send` 的结果加一条警告，说明对方要自己查
  收件箱才会看到。广播、重复发送和 `wake: false` 不提示；不弹桌面通知，投递不变。
- **Codex 不绑唤醒也能登记自己的宿主**（模块 `acceptance-030-gaps`，D75、D75a）：`bridge_register` 新增可选 `host:
  {app: "codex", sessionId: <CODEX_THREAD_ID>}`，只记录宿主、不绑定唤醒；发给它的消息会尝试通知用户，并进入等待列表。
  这只是任务自报，不授予任何权限：不建立绑定、不代替接管、不证明发件身份；从 Claude 会话、与 `wake` 不一致或别的 app 时拒绝。
  `bridge_agents` 的 `host` 与 whoami 的 `recordedHost` 新增 `verified`（只有 Claude 宿主为 true）。collab skill 让 Codex
  不绑唤醒时带上 `host`。
- **升级不再因同一秒的备份撞名而失败**（模块 `acceptance-030-gaps`，D74）：`install-codex --approve-mailbox-tools` 后一秒内
  执行 `upgrade --confirm`，原来会报 “an upgrade with this timestamp already exists; retry in a second”；现在和宿主配置备份一样
  依次改用 `<时间>-1`、`<时间>-2`……，备份、暂存和 `runtime.previous-` 目录共用同一个后缀。
- **doctor 检查通知权限**（模块 `acceptance-030-gaps`，D78）：新增 `notifications` 检查，读取通知中心设置（只读）里
  “脚本编辑器”那一项：从未登记、看起来没允许、读不到都 warn，并写明到“系统设置 → 通知 → 脚本编辑器”打开；看起来已允许
  则 ok（专注模式仍可能挡住，doctor 看不到）。`doctor --test-notification` 按 bridge 的方式弹一条固定内容的测试通知，只在
  带这个参数时弹。判断依据是本机实测的未公开格式，所以只说“看起来”。
- **等 Codex 处理的消息有了一定看得到的地方**（模块 `acceptance-030-gaps`，D77）：`bridge_agents` 给宿主为 Codex 的身份加
  `waiting: {count, from, ids}`（未确认、未失败或过期，最多 20 个编号，不含正文）；collab skill 在你问“有哪些等 Codex 处理的
  消息”时照此回答；doctor 新增 `codex-waiting` 检查，有消息等了超过 10 分钟就 warn，并提示打开那个 Codex 任务。
- **“已通知”改为“已尝试通知”**（模块 `acceptance-030-gaps`，D76，0.3.0 验收发现 E2）：真机上 `osascript` 返回成功但 macOS
  没显示横幅（脚本编辑器从未获准通知），bridge 却告诉发件方 “The user was notified”。现在 wake 详情与发件警告写 “A desktop
  notification was attempted on this Mac; macOS may not show it …”，并指向等待列表与 doctor。
- **README 写明通知权限**（模块 `acceptance-030-gaps`，D73）：bridge 的桌面通知由 `osascript` 发出，macOS 记在“脚本编辑器”
  名下（本机实测 `com.apple.ScriptEditor2`）；看不到横幅时到“系统设置 → 通知 → 脚本编辑器”打开。
- **委派库不再因并发提交偶发报错**（模块 `delegation-sidecar-race`，D71）：检查 SQLite 附属文件时，另一个连接 COMMIT
  删掉了 `-journal`，原来会抛出 `FileNotFoundError`；现在按不存在处理。不安全的附属文件（符号链接、非普通文件、属主或
  权限不对）照旧拒绝。

以上 bridge 改动都要升级运行时才生效（见下）。四个模块：`acceptance-030-gaps`（0.3.0 验收发现的 E1、E2 与升级撞名）、
`delegation-sidecar-race`、`ci-macos`、`notify-channel`。

### 从 0.3.0 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：marketplace 钉在 `--ref v0.3.0`（或更早的 tag），直接 `codex plugin add` 拿到的仍是旧版。先把
     `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.4.0"`（自己改，改前留一份副本），
     再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.4.0 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
2. **关闭所有使用信箱的会话**：所有 Claude Code 会话，以及 ChatGPT 应用（Codex 的 bridge 由它启动）。在 macOS 自带的
   “终端”里（不要在会话里）确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。信箱先备份，历史保留，schema 仍为 5；
   同一秒里已有别的备份时自动改用 `-1` 后缀，不再要求重试。信箱工具的预先批准没有变化，不用重做。
3. `doctor`：`runtime` 为 ok；新的 `toolchain` 写明用的 Python 与 Node；`codex-waiting` 列出等 Codex 处理的消息；
   `notifications` 看实际通道：装了 terminal-notifier 且已允许为 ok，否则 warn 并说明出路。preflight 显示
   `runtime bridge current`、各插件副本 `current`。
4. 想在 macOS 上看到通知横幅：`brew install terminal-notifier`（是否安装由你决定；脚本编辑器那条路在多数 Mac 上走不通），
   第一次弹出时允许它，再跑 `doctor --test-notification` 确认。不装也行：在任一会话里问“有哪些等 Codex 处理的消息”，
   或看 doctor 的 `codex-waiting`。
5. 升级后的行为：
   - 通知默认带消息开头 60 字的预览（锁屏、共享屏幕时也会显示）；不要预览就在 `~/.agent-relay/runtime/mailbox/` 放
     `notify-preview.off`，完全不要通知放 `notify.off`。
   - 重开会话后各自重新注册一次名字。Codex 不绑唤醒时 collab skill 会带上 `host`（本任务的 `CODEX_THREAD_ID`），之后发给
     它的消息会尝试通知并进入等待列表；没带的，发件方会收到“对方要自己查收件箱”的警告。

从更早的版本升级：先按各版本的说明把 `ref` 换成 `"v0.4.0"` 更新插件；从 0.2.x 来的还要先做 0.3.0 说明里的第 2 步
（信箱工具的预先批准），再做上面第 2–5 步（一次 `upgrade --confirm` 即可）。

### 已知问题

- 专注模式可能挡住通知横幅，doctor 看不到专注模式；`notifications` 读的是未公开的通知中心设置格式，只能说“看起来”。
- 不装 terminal-notifier 时，`osascript` 的通知在多数 Mac 上会被系统丢掉（脚本编辑器从不申请通知权限）；以等待列表为准。
- 没带 `host` 注册、也没绑定唤醒的 Codex 身份，bridge 不知道它属于 Codex：发件方只收到警告，不会通知，也不进等待列表。
- 0.2.0 列出的已知问题仍然存在，见下方 0.2.0 的“已知问题”。

## [0.3.0] - 2026-10-08

接口升到 **1.2**（`interface.json`）：自动审批（“帮我批准”）的 Codex 会话现在可以绑定唤醒，属于 1.x 内的兼容变化；
Spec Guard 的探测范围 `>=1.0,<2.0` 不用改。

- **被唤醒的 Codex 回合要用户批准才能动手**（模块 `codex-gated-wake`，D65）：不论审批模式，bridge 唤醒 Codex 的那一轮
  都单独设为用户审批、on-request、只读沙箱且不联网；写文件、执行会改东西的命令、联网都会弹审批卡。用户自己的下一轮
  恢复原设置，`config.toml` 不改。
- **自动审批不再让协作无声卡住**（D66）：取代原来的“拒绝绑定、挂起唤醒”。门控只在确认能生效时使用：**真正挡住老版本
  的是事前的版本门槛**（ChatGPT 应用 26.930 或更新，否则挂起并通知用户）；唤醒后读该线程这一轮的 `turn_context`
  核对只是兜底（每 0.5 秒读一次、最多 10 秒），不符就写 `mailbox/codex-gate.off`、停用门控唤醒并通知用户。
- **Codex 收不到时通知用户**（D67）：不在线、挂起、未绑定唤醒时立即，忙则 10 分钟后仍未送达才通知；macOS 通知，写明
  发件会话和消息编号、不含正文，每条消息最多一次，信箱目录放 `notify.off` 可关闭。
- **doctor 的 `codex-approval` 说法改准**（D68）：App 的审批选择器按轮生效、不写进 `config.toml`；只有 ChatGPT 应用过旧
  或门控被停用时才 warn。
- **信箱工具对 Codex 预先批准**（D70）：`install-codex` 给 10 个信箱工具写 `approval_mode = "approve"`，读信、回复、确认
  不弹卡；已安装的运行 `native_collaboration_adapters.py install-codex --approve-mailbox-tools`（先备份，只补缺的）。
  不写 `~/.codex/rules`。

- **注册被拒时说明名字已退役**（模块 `register-retired-hint`，0.2.1 验收观察 O1）：另一个会话带 `reactivate: true` 注册
  一个已退役的名字时，拒绝信息除了归属冲突，还写明退役时间和退役人，并说明恢复需要同时带 `reactivate: true` 和
  `takeover: true`。只改提示文字，行为不变。

以上 bridge 改动都要升级运行时才生效（见下）。真实 App 上的端到端验收（审批卡、拒绝 / 允许一次、用户下一轮恢复原设置）
在发版后进行。

### 从 0.2.1 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：marketplace 钉在 `--ref v0.2.1`（或更早的 tag），直接 `codex plugin add` 拿到的仍是旧版。先把
     `~/.codex/config.toml` 里 `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.3.0"`（自己改，改前留一份副本），
     再 `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.3.0 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
2. 已接入 Codex 的，补上信箱工具的预先批准（会写 `~/.codex/config.toml`，先自动备份，只补缺的子表）：
   `python3 -B <插件目录>/hooks/native_collaboration_adapters.py install-codex --approve-mailbox-tools`。不补也能用，只是
   被唤醒的那一轮每次读信、回复、确认都会弹卡。
3. **关闭所有使用信箱的会话**：所有 Claude Code 会话，以及 ChatGPT 应用（Codex 的 bridge 由它启动）。在 macOS 自带的
   “终端”里（不要在会话里）确认 `pgrep -fl "agent-relay/runtime/dist/server.js"` 没有输出，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`。信箱先备份，历史保留，schema 仍为 5。
4. `doctor`：`runtime` 为 ok；`codex-approval` 在 ChatGPT 应用 26.930 或更新时为 ok。preflight 显示
   `runtime bridge current`、各插件副本 `current`。
5. 升级后的行为：“帮我批准”的 Codex 会话也可以绑定唤醒。被叫醒的那一轮是只读的，读信、回复不弹卡（做过第 2 步），
   写文件、执行会改东西的命令、联网都会弹审批卡等你点；你自己的下一轮恢复原设置。消息送不到时会弹 macOS 通知；
   不想要通知，就在 `~/.agent-relay/runtime/mailbox/` 放一个空的 `notify.off` 文件。
6. 如果 doctor 报 “gated Codex wake is off”（同目录出现 `codex-gate.off`）：说明有一轮唤醒没显示出门控。先在 Codex 里
   看那一轮（文件里写着线程和轮次），确认没问题后删掉 `codex-gate.off`，门控唤醒就恢复。

从 0.2.0 升级：先按 0.2.1 的说明把 `ref` 换成 `"v0.3.0"` 更新插件，再做上面第 2–6 步（一次 `upgrade --confirm` 即可）。

### 已知问题

- 门控唤醒需要 `/Applications/ChatGPT.app` 26.930 或更新；读不到版本时 Codex 唤醒一律挂起并通知用户。
- 以 `wake: null` 注册、从未绑定过唤醒的 Codex 身份，bridge 记录不到它属于 Codex，发给它的消息送不到时不会通知。
- 0.2.0 列出的已知问题仍然存在，见下方 0.2.0 的“已知问题”。

## [0.2.1] - 2026-10-08

修复版本：接口升到 **1.1**（`interface.json`）——`bridge_register` 对已退役的名字默认拒绝，需要显式 `reactivate: true`，
属于 1.x 内向后兼容的收紧；Spec Guard 的探测范围 `>=1.0,<2.0` 不用改。补上清理 0.2.0 测试遗留时发现的三个缺口
（模块 `cleanup-gaps`，规格 [spec/cleanup-gaps.md](spec/cleanup-gaps.md)）。真实宿主上已验证 D59、D60。

- **D59 退役不再被过期消息挡住**：`native_collaboration_retire.py` 按 bridge 的未读规则计数，已过期的消息不算；仍挡住
  退役的消息在拒绝信息里列出编号和投递状态（最多 10 个，不含正文）。
- **D60 宿主拒绝、从未发出过一轮的 Codex 委派可以取消**：线程拿到了 id、却在发出第一轮之前就启动失败，宿主又拒绝该线程时，
  `cancel` 直接收尾为 `cancelled`，附 `host-thread-absent`；其他 `unknown` 照旧不自动收尾。
- **D61 已退役的名字不会被悄悄恢复**：`bridge_register`（含 `takeover`）遇到已退役的名字时拒绝，只有带
  `reactivate: true`（需用户同意）才恢复，结果写明 `reactivated: true`。改动在随插件附带的 bridge 里（记录见
  `bridge/UPSTREAM.md`），**要升级运行时才生效**。
- **D62 接口 1.1**：`interface.json` 从 1.0 升到 1.1。
- **D63 Codex 委派的身份已被退役时，追问返回 `held/identity-retired`**，不再发出（否则重新注册会被拒、结果回不来）。
- **preflight** 多一行 `runtime bridge`：已装运行时的 bridge 是否与本检出一致；只更新了插件、没有升级运行时会显示
  `OLDER`。

### 从 0.2.0 升级

1. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace`，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：marketplace 钉在 `--ref v0.2.0`，直接 `codex plugin add` 拿到的仍是 0.2.0。先把 `~/.codex/config.toml` 里
     `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.2.1"`（自己改，改前留一份副本），再
     `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.2.1 后，Claude 无需其他操作，Codex 再执行一次 `codex plugin add`。
2. 到这一步插件已是 0.2.1，但运行时里的 bridge 还是旧的：`doctor` 的 `runtime` 为 warn（bridge is older），
   `scripts/acceptance/preflight.sh` 显示 `runtime bridge OLDER`，D61 尚未生效。
3. **关闭所有使用信箱的会话，退出 Codex**，再执行
   `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`（有 bridge 在运行时它会拒绝）。它先把信箱
   备份到 `~/.agent-relay/backups/<时间>/`，再换上新 bridge；信箱历史保留，schema 不变（仍为 5）。
4. `doctor` 的 `runtime` 为 ok，preflight 显示 `runtime bridge current`、各插件副本 `current`。
5. 之后对已退役的名字 `bridge_register` 会被拒：换一个新名字，或经用户同意后带 `reactivate: true`。

### 已知问题

- 0.2.0 列出的已知问题仍然存在，见下方 0.2.0 的“已知问题”。

## [0.2.0] - 2026-10-08

加固版本：接口仍为 1.0（`interface.json`），Spec Guard 的探测范围 `>=1.0,<2.0` 不用改。经过两轮真实宿主联调与
定向复跑，记录见 [第二轮](docs/acceptance/2026-10-07-round2.md)、[第二轮定向复跑](docs/acceptance/2026-10-07-round2-rerun.md)、
[验收工具与适配器验收](docs/acceptance/2026-10-08-acceptance-kit-round2.md)。

### 加固模块

- **delegation-fixes**：等待前置条件的 create 不再让之后的同名会话产生歧义，从未启动的记录能干净取消；git worktree
  里的 Claude 目标创建后能找到，第二轮 `continue` 可用（基线发现 3、4，第一轮联调发现 7）。
- **test-isolation**：`AGENT_RELAY_HOME` 把整个状态根（运行时、委派库、迁移备份）整体迁到别处；所有测试在临时状态根里
  运行，不碰真实的 `~/.agent-relay`。
- **bridge-vendoring**：上游 bridge（固定提交 8f12c88，MIT）收进仓库并按 `UPSTREAM.sha256` 核对，运行时从仓内副本
  安装，不再 git clone。
- **delivery-state-machine**：投递状态机（queued → sending → accepted / failed / unknown；queued → expired），有歧义的
  提交标为 unknown 且绝不自动重放，超时过期。
- **durable-ordering**：先持久化再提交；按接收方保证顺序，一个接收方卡住不影响其他；每个接收方的待投递数量有上限。
- **idempotency**：同一重试 key 只对应一份内容；回复带上被回复消息的编号，同样的回复只存一次。
- **identity-check**：发件人必须是本会话证明过的身份；只有收件人能回复；名字不能被别的宿主会话改绑（需显式接管）；
  Codex 自动审批（`approvals_reviewer = "guardian_subagent"` 或 `approval_policy = "never"`）时拒绝唤醒绑定、ping 暂存。
- **ops-commands**：`doctor`（运行时、探测、信箱、宿主接入、Codex 审批、唤醒绑定、旧 bridge 全面只读体检）、whoami、
  按消息编号查状态与等待、正文从文件读入，`--expires-at` 接受 ISO 8601 或 epoch 秒。
- **safe-uninstall**：`uninstall-codex` 连同 Codex 的“始终允许”审批子表一并移除，其他差异逐行指出；每次写宿主配置
  前先备份（目录 0700、文件 0600）；`native_collaboration_runtime.py uninstall --confirm` 删除构建、保留消息历史；
  写明完整卸载流程。
- **round2-fixes**：被委派的 Claude 目标先注册、等信箱工具就绪再作答，结果必定回传；委派控制器和 doctor 用宿主条目
  固定的 node；迁移和卸载后重装在 macOS 自带 Python 3.9 下可用；有 Claude 会话开着时保留 7 条拒绝规则。
- **acceptance-kit-round2**：preflight 比对各宿主实际加载的副本（`current`／`STALE` 加刷新命令），打印 base／routing
  两套允许清单（`--design`）和提示词在前的启动命令；skill 用宿主代入的 `${CLAUDE_PLUGIN_ROOT}` 找自己的代码；
  install／upgrade／退役用固定的 node，npm 也跑在它上面；`cleanup.sh` 在 Python 3.9 下可读信箱。
- **adapter-node**：宿主适配器（`install-claude`／`install-codex` 及打印配置）写入宿主条目固定的 node，node 过旧时在
  写任何东西之前拒绝；`uninstall-codex` 始终可用。

### 已修复的 0.1.0 已知问题

- Codex → Claude Code 委派的第二轮可用（delegation-fixes、round2-fixes）。
- 授权检查进入 bridge：Codex `guardian_subagent` 识别为自动批准，回复校验发件人与收件人（identity-check）。
- 完整的投递状态机、幂等键与过期处理（delivery-state-machine、durable-ordering、idempotency）。
- 选过“始终允许”后 `uninstall-codex` 也能删除受管条目（safe-uninstall）。

### 第二轮联调发现

- R2-1 doctor 用 PATH 的 node 探测；R2-7 委派控制器用 PATH 的 node：改用宿主条目固定的 node（round2-fixes）。
- R2-6 被委派的 Claude 目标在信箱工具连上前作答、结果不回传：已修复（round2-fixes）。
- R2-9 迁移和卸载后重装在 macOS `/usr/bin/python3` 3.9 下失败：已修复，支持 Python 3.9 到 3.14（round2-fixes）。
- R2-10 卸载 Claude 时仍开着的会话看到上游 worker 工具：有会话开着时保留拒绝规则（round2-fixes）。
- R2-3 启动命令吞掉提示词；R2-5 Codex 跑旧副本；R2-8 测试会话允许清单不全；R2-11 skill 可能选中旧缓存；
  R2-12 重装、退役、清理脚本在旧 node 与 Python 3.9 下失败：已修复（acceptance-kit-round2）。
- R2-13 宿主适配器写入 PATH 的 node：已修复（adapter-node）。
- R2-2 Codex App 的审批选择器不写 `config.toml`；R2-4 验收中出现两个来历不明的“始终允许”子表：宿主行为，见已知问题。

### 从 0.1.0 升级

1. 关闭所有使用信箱的会话，退出 Codex。
2. `python3 -B <插件目录>/hooks/native_collaboration_runtime.py upgrade --confirm`：先把信箱备份到
   `~/.agent-relay/backups/<时间>/`，再换上新版运行时，信箱从 schema 2 升到 5。0.1.0 插件不认 schema 5：要回滚就连插件一起回滚，或用备份恢复信箱（之后的消息会丢失）。
3. 两个宿主都更新插件：
   - Claude Code（从 GitHub 装的）：先 `claude plugin marketplace update agent-relay-marketplace` 拉到新目录，再
     `claude plugin update agent-relay@agent-relay-marketplace`。
   - Codex：0.1.0 的安装方式把 marketplace 钉在 `--ref v0.1.0`，直接 `codex plugin add` 拿到的仍是 0.1.0，而
     `codex plugin marketplace add --ref` 遇到同名 marketplace 会拒绝。所以先把 `~/.codex/config.toml` 里
     `[marketplaces.agent-relay-marketplace]` 的 `ref` 改成 `"v0.2.0"`（自己改，改前留一份副本），再
     `codex plugin marketplace upgrade`，最后 `codex plugin add agent-relay@agent-relay-marketplace`。
   - 从本地克隆装的：把克隆更新到 v0.2.0 后，Claude 无需其他操作（直接读源目录），Codex 再执行一次 `codex plugin add`。
   - 可用 `scripts/acceptance/preflight.sh` 确认各副本都是 `current`。
4. `python3 -B <插件目录>/hooks/native_collaboration_runtime.py doctor`，看到 `ok` 即可。
5. 之后每个会话重新注册一次身份（`bridge_register`），以记录它所在的宿主会话。
6. Codex 设为 AI 自动审批（`approvals_reviewer = "guardian_subagent"`）时，唤醒绑定会被拒、ping 会暂存；需要唤醒
   Codex 时请在 App 里把审批切到“请求批准”。

### 已知问题

- 在 PATH 首位是旧 node（例如 v12）的 shell 里，codex CLI 本身无法启动，preflight 的 Codex 一栏显示 `unknown`。
- 在保留历史上重装运行时、卸载运行时，都要求先关闭所有使用信箱的会话（有 bridge 在运行时会拒绝）。
- Codex App 的审批选择器不会写入 `config.toml`（R2-2）：doctor 按文件判断，以文件为准。
- schema 3 之前的旧消息状态显示为 `queued`；多个 Codex 线程共用同一个 bridge 进程时会共享已证明的身份名。

## [0.1.0] - 2026-10-07

首个版本：平移版本，行为与拆分前 Spec Guard 0.49.0 的协作能力一致（见
[docs/collaboration-interface.md](docs/collaboration-interface.md) 的“现状”栏）。代码连同逐文件历史从
Spec Guard 迁入，旧记录在 `docs/history/spec-guard/`。

### 新增

- **协作信箱**：同一台 Mac 上 Claude Code 与 Codex 会话互相发消息、回复、按需唤醒；`collab` skill 与
  `/agent-relay:collaboration` 命令。信箱运行时是固定提交的上游 bridge（MIT），装在 `~/.agent-relay/runtime/`。
- **会话路由**：按会话名字联系另一个会话；同宿主走宿主自带通信，跨宿主走信箱；同名时给出短编号让用户选
  （`session-routing` skill）。
- **跨宿主会话委派**：一句话创建 Codex 审查或 Claude Code 开发会话，有限授权、结果回传到发起会话
  （`session-delegation` skill）。
- **运行时管理**：只读检查，经用户同意后安装运行时、接入或移除宿主配置、退役身份（`collaboration-ops` skill）。
- **从 Spec Guard 迁移**：`state_migration.py detect / migrate --confirm` 先备份、只复制、逐表核对条数，不改
  `~/.spec-guard/`；有未结束的旧委派或仍在运行的旧 bridge 时拒绝迁移。
- **接口声明** `interface.json`（接口 1.0）与 `relay_status.py`，供 Spec Guard 0.50.0 检测本插件。
- 真实宿主验收清单 `docs/acceptance/checklist.md` 与第一轮接入联调记录 `docs/acceptance/2026-10-07-round1.md`。

### 已知问题

均记录在接口文档“现状”栏，计划在加固版本处理：

- Codex → Claude Code 委派的第二轮不可用：0.1.0 在 Claude Code 2.1.291 上创建后报 `state=unknown`，随后
  `continue` 被拒（第一轮联调发现 7；早先宿主上的表现是空闲时报 `target-busy`）。
- 授权检查只在 skill 规则里：Codex `approvals_reviewer = "guardian_subagent"` 不被识别为自动批准；回复不校验
  发件人身份。
- 投递状态只有入箱与唤醒结果，没有完整的送达状态机、幂等键与过期处理。
- 在 Codex 里对信箱工具选过“始终允许”后，`uninstall-codex` 会把受管条目视为已被用户修改而拒绝删除，需要手工删除
  （第一轮联调发现 6）。
