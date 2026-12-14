# Capability Map: agent-relay

> 由 `/spec` 的 Phase 0 产出。**必须经人工评审后才能往下走。**
> Addy 原文：把图搞错代价很大，评审十行不算什么。

## 目标

agent-relay 是从 Spec Guard 拆出的独立插件，让同一台 Mac 上的 Claude Code 与 Codex 会话互相发消息、按名字找到对方并在有限授权内委派会话，
不需要安装 Spec Guard 的工作流。先平移：每个模块的行为与拆分前基线（`docs/baselines/collaboration-pre-split.md`）一致，以
`docs/collaboration-interface.md` 的现状栏为准；平移版本通过第一轮接入联调后，再按加固目标栏逐项加固。

<!-- 这一段是 Proposal 评审的目标指纹底本（`spec-digest.py` 计算）。
     改写目标会让已发布的 Proposal 被判为过期，所以改了先人工评审；追加模块不需要改这里。
     标题必须是 `## 目标`（或 `## Goal`）—— 指纹脚本按标题定位这一节。 -->

## 模块

| Module id | Responsibility | Depends on |
|---|---|---|
| acceptance-kit | 建立本仓库的测试运行入口与可复用的真实宿主验收脚本和清单，供平移、加固与两轮联调共用；修正迁出时读 Spec Guard 文件的 4 个测试，使迁入代码的测试全绿。 | — |
| mailbox-core | 平移协作信箱与 native 传输：固定上游 bridge 的运行时、宿主适配器与身份退役，按决策 D1 改用 `agent-relay` MCP 服务名与 `~/.agent-relay/` 状态根，行为与基线一致。 | acceptance-kit |
| session-routing | 平移统一会话路由：Claude↔Claude 走 ListAgents/SendMessage、Codex↔Codex 走 Codex App task/thread、Claude↔Codex 走信箱，回退规则与基线一致。 | mailbox-core |
| cross-host-delegation | 平移跨宿主会话委派：授权意图、生命周期、结果回传与同名消歧，控制器与基线一致，基线记录的已知缺陷保持原样。 | mailbox-core, session-routing |
| packaging | 双端插件清单与 marketplace、`interface.json`（接口 1.0）、README、安装与卸载说明，并在 Claude Code 与 Codex 上实装验证。 | mailbox-core, session-routing, cross-host-delegation |
| state-migration | 检测 Spec Guard 时期的协作状态（`~/.spec-guard/native-collaboration/`、`session-delegation/` 与宿主中的旧 MCP 条目和权限规则），先备份再迁移到新名字并核验，不静默删除。 | mailbox-core, packaging |
| delegation-fixes | 修复基线发现 3、4 与第一轮联调发现 7：等待前置条件的 create 不再让之后的同名会话产生歧义，从未启动的记录能干净取消；git worktree 里的 Claude 目标创建后能找到，列表对不上时下一次调用补绑而不是一直停在 unknown；空闲 Claude 目标第二轮不再误报 target-busy。在平移版本通过第一轮联调后、加固模块之前构建。 | cross-host-delegation, state-migration |
| test-isolation | 用一个环境变量把整个 agent-relay 状态根（信箱运行时、委派库、迁移备份）整体迁到别处，控制器、迁移与验收脚本都遵守；所有测试在临时状态根里运行，不读写真实的 ~/.agent-relay。加固模块中最先做，后续加固的测试都依赖它。 | mailbox-core, cross-host-delegation, state-migration |
| bridge-vendoring | 把固定提交 8f12c88 的上游 bridge（TS 源码）收进 agent-relay 仓库，保留 MIT 署名与来源说明；运行时改为从仓内副本安装，不再 git clone 上游。只改来源和安装路径，行为与 8f12c88 完全一致；之后修改 bridge 的加固模块都依赖它。 | mailbox-core, test-isolation |
| delivery-state-machine | 给信箱消息补上投递状态机（queued → sending → accepted、failed 或 unknown；queued → expired）：有歧义的提交标为 unknown 且绝不自动重放；排队超时后标为 expired、默认不再读出也不再送达，超时可配置并给出默认值建议；ack 让对应唤醒任务结束（发现 5）。同时实现 bridge-vendoring D26 规定的已装运行时升级命令。 | mailbox-core, bridge-vendoring |
| durable-ordering | 先持久化再提交（以崩溃注入测试证明）；按接收方保证投递顺序，一个接收方卡住不阻塞其他接收方；每个接收方的待投递数量有上限，上限可配置并给出默认值建议。 | delivery-state-machine |
| idempotency | 同一发送方的重试 key 只对应一份内容：内容相同返回原消息，内容不同拒绝；回复带上被回复消息的 id，对同一条消息的相同回复去重。 | durable-ordering |
| identity-check | 发送方 from 必须与调用方宿主会话绑定的身份一致，不一致拒绝；只有原消息的收件人能回复它；名字不能被另一个宿主会话改绑；身份缺失时返回明确指引；自动批准的会话（含 Codex guardian_subagent）不能绑定唤醒（发现 1）；并修正 bridge 打开信箱时 busy_timeout 设置晚于 journal_mode 的问题。 | idempotency |
| ops-commands | 运维命令：doctor（运行时、宿主接入、信箱与会话健康检查，含后台会话可能卡在权限提示的情况，基线发现 6）、whoami（本会话的身份、宿主、会话与项目）、按消息 id 查询状态与等待；消息正文可从文件读入并原样送达；委派的 --expires-at 接受并写明一种时间格式（基线发现 2）。 | identity-check |
| safe-uninstall | 卸载更稳妥：uninstall-codex 识别 Codex 在用户选“始终允许”时写入的工具审批子表并一并移除，其他差异逐行指出（第一轮联调发现 6）；任何宿主配置写入（安装与卸载）前先备份；提供并写明完整卸载流程，消息历史默认保留。 | ops-commands |
| round2-fixes | 修复第二轮联调发现的发布阻断问题：被委托的 Claude 目标等信箱工具就绪后再作答，结果必定回传（R2-6）；委托控制器与 doctor 使用宿主条目固定的 node，或在动宿主前以 Node 版本过旧拒绝（R2-7、R2-1）；state_migration 与卸载后重装在 macOS 自带 Python 3.9 下可用，写明支持的 Python 版本并在 3.9、3.10、3.14 上验证全绿（R2-9）；卸载 Claude 时不让仍开着的会话看到被禁的上游 worker 工具（R2-10）。 | safe-uninstall |
| acceptance-kit-round2 | 补上第二轮联调暴露的验收与安装路径缺口：preflight 打印的后台会话启动命令把提示词放在选项之前，不再被 --allowedTools 吞掉（R2-3）；preflight 比对各宿主实际加载的插件与登记的安装路径、缓存和源码，旧副本直接报出，skill 解析插件根目录时不会选中旧缓存（R2-5、R2-11）；A4 测试会话的允许清单覆盖被测 skill 所需的会话路由选择器命令与 D9 跨项目读取规则，或由清单写明需额外添加的规则（R2-8）；在 PATH 首个 node 过旧、python3 为系统 3.9 的 shell 里，在保留历史上重装运行时（npm 用选中的 node 启动）、身份退役与验收清理脚本都能完成，沿用 D50 的 node 选择与 D51 的只读打开（R2-12）。 | acceptance-kit, round2-fixes |
| adapter-node | 宿主适配器 install-codex、install-claude 及打印配置的 codex、claude 按 D50 的顺序选 node（--node → Claude 条目 → Codex 表 → PATH），低于 22.5.0 时在写宿主配置之前拒绝，PATH 首个 node 过旧时写入的仍是宿主条目固定的 node（R2-13）。 | acceptance-kit-round2 |
| cleanup-gaps | 补上 0.2.0 清理测试遗留时发现的三个缺口：已过期的消息不再挡住身份退役，或拒绝时列出卡住的消息编号与状态；宿主明确拒绝（host-request-rejected）且线程从未建立的委派，cancel 在本地收尾为 cancelled，其他 unknown 仍不自动处理；register（含 takeover）遇到已退役的名字时拒绝，只有显式要求恢复时才重新启用，并在结果里写明原先已退役。 | delivery-state-machine, identity-check, delegation-fixes |
| register-retired-hint | bridge_register 因名字属于另一个会话而拒绝时，若该名字已退役，拒绝信息同时写明退役时间与退役人，并说明恢复需要同时带 reactivate: true 和 takeover: true（0.2.1 验收观察 O1）；其他拒绝与成功路径不变。 | cleanup-gaps |
| codex-gated-wake | Codex 处于自动审批（帮我批准 / approval_policy never）时协作不再无声卡住：消息到达时让用户看得见是哪个会话给 Codex 派了活；唤醒照常发出，但被唤醒的那一轮按轮改为用户审批、on-request、只读沙箱，任何执行都须用户批准，用户自己的对话设置不变；对端消息永远不能在无人批准时触发执行；唤醒只按绑定的 sessionId 精确定位线程；doctor 的 codex-approval 提示改为准确说法。 | identity-check, delivery-state-machine, ops-commands |
| delegation-sidecar-race | 委派库检查 SQLite 附属文件时，另一连接 COMMIT 删除 -journal 不再抛出 FileNotFoundError：附属文件消失视为不存在，不安全的附属文件（符号链接、非普通文件、属主或权限不对）仍拒绝；以确定性测试复现该时序，并在 Python 3.9、3.10、3.14 上验证。 | cross-host-delegation |
| acceptance-030-gaps | 补上 0.3.0 验收与升级时发现的缺口：发给既没绑定唤醒、宿主也未知的收件方时，发件结果警告对方要自己查收件箱才会看到（E1，Claude 与 Codex 收件方都适用，不发桌面通知）；README 写明横幅不出现时给“脚本编辑器”开通知权限；runtime upgrade 的备份目录与前一次备份同一秒撞名时不再报错要求重试。 | mailbox-core, codex-gated-wake |
| ci-macos | 在 GitHub Actions 的 macOS 上为每个 PR 和 main 跑 scripts/validate.sh（含 bridge 的 npm run check），覆盖 Python 3.9/3.14 与 Node 22/24 的代表组合；doctor 打印实际使用的 python 与 node 的路径和版本；是否设为 main 的必需检查留给用户在跑绿后决定。 | bridge-vendoring, ops-commands |
| notify-channel | bridge 的桌面通知在 terminal-notifier 已安装（只认固定路径）时优先用它，否则退回 osascript；以参数数组调用、只用 -title/-subtitle/-group，正文走标准输入，对端可控的名字以“-”开头或含换行也不会被当成选项；通知默认显示消息开头的简短预览（notify-preview.off 关闭）；doctor 的 notifications 按实际会用的通道判断是否获准。 | codex-gated-wake, acceptance-030-gaps |
| orchestrator-removal | 删除 bridge 里的 Codex 编排器（6 个编排工具、orchestrator.ts、bridge_retire 的 MCP 工具，与 delegate 插件重叠且在所有宿主禁用）；server 只注册 10 个信箱工具，探针改为工具集合精确相等，旧的拒绝规则与审批子表只用于卸载清理；schema 与编排表不动，interface 保持 1.3。 | bridge-vendoring, safe-uninstall, codex-gated-wake |
| legacy-cli-cleanup | 清理 bridge 里上游遗留的 TS CLI 控制面：删除 setup、uninstall、rollback 等与 Python 运行时重复的安装命令（安装、升级、卸载只认 Python 运行时），保留用户手动用的只读命令与 retire；用户可见的 claude-codex-bridge 名称统一为 agent-relay，不丢已有数据、不改宿主协议里的标识；doctor 去掉已无用途的 --claude-settings。 | orchestrator-removal, safe-uninstall, ops-commands |
| inbox-read-receipt | 只有调用方是该身份本人时，bridge_inbox、bridge_wait（不确认时）和 bridge_outbox 才记已读、刷新活跃时间；旁观者读取不改变投递状态、不停止对真正收件人的唤醒，结果里新增可选字段写明这次读取未记为已读（接口升到 1.4）；不加读取鉴权，威胁模型不变。 | identity-check, delivery-state-machine, legacy-cli-cleanup |
| upgrade-recovery | 运行时 upgrade 与 reinstall 的目录切换可恢复：最后一步切换纳入回滚保护，进程中断后再次运行能识别半途状态并完成或回滚、数据不丢；reinstall 的临时目录唯一且只清理自己建的；新增 rollback --confirm 把运行时换回上一份并带走信箱与数据，同样要求会话全部关闭。状态迁移工具不在本模块。 | delivery-state-machine, acceptance-030-gaps, legacy-cli-cleanup |
| retire-cli-guard | bridge 的 TS CLI（dist/cli.js retire）在没有 BRIDGE_DB_PATH 时拒绝执行并指向 native_collaboration_retire.py，不再退回上游默认库 claude-codex-bridge/bridge.sqlite、不打开或改动它；经 Python 脚本退役的行为、输出与退出码不变。 | legacy-cli-cleanup |
| server-db-guard | bridge 的 MCP 服务（dist/server.js）在没有 BRIDGE_DB_PATH 时拒绝启动并说明要由 agent-relay 的宿主接入启动，不再退回上游默认库 claude-codex-bridge/bridge.sqlite、不打开或新建它；宿主接入、探针与委派照常显式传入路径，行为不变。 | retire-cli-guard |
| state-migration-safety | 一次性状态迁移（state_migration.py migrate --confirm）独占执行且可恢复：同一时间只允许一次迁移，agent-relay 自己的 bridge 在跑时也拒绝；写入先在旁边准备好、核对行数后再换上，任何一步失败或进程中断都回到迁移前的样子，不留下“目标已有数据、无法重试”的半截状态；旧的 Spec Guard 目录照旧只读不动。 | state-migration, upgrade-recovery |
| delegation-claim | 委派的创建与继续在对宿主产生任何外部效果（启动 Claude/Codex 会话、开始新一轮）之前，先在委派库里原子地认领这一次操作：同一委派同一时间只有一个调用能启动宿主，并发的另一个调用直接得到“正在进行”而不再启动；认领后若宿主明确未启动则释放，结果不确定时照旧记为 unknown；Claude 与 Codex 两个适配器同样处理。 | cross-host-delegation, delegation-fixes |
| delegation-store-init | 多个进程同时首次创建委派库时不再报错：状态目录被别的进程抢先建好时照常校验后使用，空库的建表在一个写事务里做并在事务内复查，其他进程等它完成后看到完整的库；已有内容但结构不对的库照旧拒绝，私有目录与 0600 文件的检查不放松。 | cross-host-delegation, delegation-sidecar-race |
| ack-wake-atomic | bridge_ack 记下确认与关闭对应唤醒任务在同一个事务里完成，一次确认多条消息也整体成功或整体不变：不再出现消息已确认、唤醒任务仍待发而再次提醒收件人的状态；确认的返回值、幂等与只能确认投递给自己的消息这些规则不变。 | delivery-state-machine |
| upgrade-restart-note | 升级说明与 collaboration-ops 技能写明停 bridge 的两种方式及其后果：退出应用后重开即可；若用 pkill 结束 bridge，已打开的 Codex 线程会一直报 Transport closed，升级完成后要完全退出并重开 ChatGPT（Claude Code 会话重开即可），并给出不会匹配到自身的 pkill 写法；只改文档。 | upgrade-recovery |
| ci-on-demand | CI 按改动决定是否跑测试：只改流程与记录文件（CLAUDE.md、AGENTS.md、spec/、tasks/、.agent/）时 4 个必需检查快速通过而不跑 validate；守护测试保证免检路径不被任何测试引用；每周定时全量运行一次，及早发现 runner 镜像漂移。 | ci-macos |
| wake-any-mode | 任何权限模式下都能绑定唤醒：Claude 不再因自动批准拒绝绑定，Codex 被唤醒的回合不再由 bridge 改成用户审批与只读沙箱，按会话自身设置运行；撤销 D65 及连带的 D66a 版本门槛与 D66b 事后核验（codex-gate.off）；来信仍不可信、不构成授权，会话需要更高权限时照常自己向用户申请。 | identity-check, codex-gated-wake |
| presence-and-approval | 会话目录如实显示每个身份是运行中、已停止还是在等用户授权（读不到时显示未知）；发现会话卡在授权弹窗时提醒用户“某会话在等你授权”，只通知、不代为授权，同一次等待只提醒一次；是否另发 macOS 通知取决于宿主自身是否已提醒（实测后定）。 | wake-any-mode |
| long-messages | 长消息不再撑爆上下文：bridge_send 的结果只返回 id、状态、正文长度与警告，不回显正文；收件箱与线程可按消息 id 分段读取单条长消息，不需要 Bash 读转存文件。 | durable-ordering |
| mailbox-polish | 信箱的小修：离线消息送达后 deliveryState 不再停在 unknown；首次使用时给出一次性放行 bridge_* 工具的全局配置写法（只提示不代改）并在文档提醒信任弹窗默认选 No, exit；session-routing 技能把 heredoc 传 JSON 改成在 Codex 只读沙箱里也能用的管道写法。 | delivery-state-machine, session-routing |
| delegation-cross-host | 委派只保留 Claude Code → Codex 与 Codex → Claude Code 两个方向：同宿主委派明确拒绝并删除 host-native 意图与同宿主路线，存量记录仍可查可取消；Codex 侧第一次 create 就走所需授权路径，不再先失败再重试；装了 delegate 插件时让给它，没装时由 agent-relay 接手，两个方向都能一句话创建并拿到回传结果。 | cross-host-delegation |
| delegation-user-context | 委派创建时可选加载用户环境（用户级设置、插件与 skill），默认仍是只读沙箱；预检读取的设置来源与委派会话实际加载的一致：选中时读全局加项目，默认只读项目并说明全局 allow 对默认沙箱不生效。 | delegation-cross-host |
| delegation-hygiene | 委派的范围与名字：创建时把审查范围写进约束并在结果里列出读过的文件，Claude 侧能做成按路径的硬限制时就做（Codex 侧保持软限制）；用户给的名字可作精确别名；提供清理卡在 creating/unknown 的旧记录的入口，先预览后确认。 | delegation-cross-host |
| delegation-continue-parity | 委派续聊保留创建时的全部限制（权限模式、工具白名单、MCP、设置来源、审查范围钩子），委派库升到 schema 3 记录范围与状态原因；prune 只取消预览时列出的 id；预检认服务器级规则，范围钩子补齐 Glob 检查。 | delegation-hygiene |
| presence-polish | 审批提醒每个等待期提醒一次；只检查绑定唤醒的 Claude 会话，会话登记读不到时报未知；bodyOffset 越界报错、按 id 读到的过期消息标明已过期；已退役身份不再查在线状态。 | presence-and-approval |
| install-docs-accuracy | 安装时列出写入 Codex 的 10 条审批规则；写明 Bypass 模式下消息会被扣住；README 改用安装后的实际路径；改正“从不编辑设置”的说法；JSON 一律按单引号规则引用；CHANGELOG 补上 --host-permission 与 0.6.1。 | delegation-continue-parity, presence-polish |
| takeover-wake-rebind | bridge_register 带 takeover: true 并给出新的 wake 时，新绑定取代该名字在另一会话上的唤醒绑定，不再报“already bound to another session”；不带 takeover 的拒绝、wake: null 解绑与同会话重复注册的行为不变。 | identity-check |
| claude-delegation-realhost | Codex → Claude Code 委派在真实宿主上走通：done 状态视为已停止以便续聊走到 --resume，委派会话的工具白名单加 ToolSearch 以加载信箱工具，注册缺失时由补发注册接住而不卡在 unknown，prune --help 文字更正。 | delegation-continue-parity |
| install-truth | 说明与宿主实际一致：升级步骤写明 Claude 侧更新插件与重启会话，doctor 核对 Claude 实际加载的每份插件副本版本，session-routing 列出选路字段合法取值，collab 给出 bridge_register 调用示例并默认建议换名。 | install-docs-accuracy |
| holder-still-running | bridge_register 带 takeover 时，原持有者是仍在运行的 Claude 会话就拒绝并报 holder-still-running；Codex 持有者或存活无法确认时照常放行，提示如实写明未能确认；0.6.2 委派接管自己已停止的旧会话不受影响。 | takeover-wake-rebind |
| notice-location | 桌面通知写明是哪个会话、哪个项目、在哪里（Claude 桌面应用、终端 tty、后台会话、Codex 应用），点击通知把对应的应用或终端标签页带到前台；点击只切换窗口，不批准、不输入，命令和 URL 只用 bridge 核实过的值拼成。 | notify-channel, presence-and-approval |
| delegation-status-read-only | 委派库不可写时（如 Codex 默认沙箱），只读的 status、list、resolve 和不带 --confirm 的 prune 用只读方式打开委派库并照常回答，不再报 state-not-writable；需要写入的命令、需要迁移或读不了的库仍如实报错。 | delegation-cross-host |
| notice-click-focus | 点击终端会话的通知后，目标窗口不仅排到最前，还成为活动窗口（键盘焦点落在它上面），Terminal 与 iTerm 开着多个窗口时都成立；通知副标题里的位置在横幅上看得到。 | notice-location |
| notice-click-live-tab | Terminal 里一个进程已结束的标签页报出和活动会话相同的 tty 时，点击通知落到仍有进程在跑的那个标签页，不再操作错的窗口；命令里仍只带校验过的 tty。 | notice-click-focus |
| join-hint-on-missing-target | 按名字联系一个会话而对方还没加入本机联调时，路由选择器的停止结果带上下一步：一句可以直接复制到目标会话里的加入的话；联调名由当前会话按规则来起，这一步不新增任何带用户文字的命令。 | session-routing |
| claude-offline-notice | 收件的 Claude 会话没有在运行（桌面应用可能在空闲时把它停了）、消息送不进去超过五分钟时，给用户发一条桌面通知，写明哪个会话、几条消息、最早一条何时发出；发件方查待处理消息能看到离线原因。 | notify-channel, presence-and-approval |
| claude-offline-notice-fixes | 会话在运行但连不上（多个会话同时匹配、收件箱连不上或身份核验失败）时，待发原因标为连不上，不再当成离线、不再触发离线通知；已通知过的消息在之后的重试里保留“已尝试发桌面通知”的说明。 | claude-offline-notice |
| codex-request-via-mailbox | Codex 会话给另一个 Codex 会话派活、双方都已加入联调时，请求与回复统一走信箱（回复用 replyTo 推回并唤醒发起方），不再优先原生消息；当场问答仍走原生，拿不准默认走信箱，一方没加入时走原生并提醒用户回复可能没人取。 | session-routing |
| upgrade-codex-restart-check | 升级运行时后提醒并检查 Codex 是否已重启：upgrade --confirm 的输出写明要完全退出并重开 ChatGPT 桌面版；doctor 发现 ChatGPT 进程早于最近一次运行时升级启动时报警告，说明它的联调连接已断、需要重开。 | upgrade-restart-note, ops-commands |
| ack-records-read | 收件方用 bridge_ack 确认处理一条还没记过已读的消息时，同时补记已读时间，发件方不再把“已确认处理”看成“没读”；已记过的不改。 | inbox-read-receipt, ack-wake-atomic |
| waiting-list-all-hosts | bridge_agents 的 waiting（未读条数、发件方、消息编号）不再只给 Codex，Claude 会话也有，并加上最早一条的时间 oldestAt；字段写进接口文档，接口 2.x 内只加不改，供上层插件巡视已停止且有消息在等的会话。 | codex-gated-wake, presence-and-approval |
| rewake-on-return | 收件方重新登记，或 Claude 会话进程在唤醒过期之后才启动时，把唤醒已过期、消息本身未过期的未读消息重新唤醒一次（同一次启动只一次），登记结果写明其中几条之前唤醒已过期。 | durable-ordering, claude-offline-notice-fixes |
| codex-not-loaded | Codex 应用对某个会话 10 秒不回应（会话在应用里还没加载）时，唤醒说明改为“未加载，在 ChatGPT 里点开它就能收到”，bridge_agents 的 presence 标为 not-loaded，离线通知写明点开哪个会话；文档写明 bridge 认不出调用它的 Codex 会话，身份失效后由会话用原名重新登记。 | codex-gated-wake, presence-and-approval |
| awaiting-reply-view | 待回复请求视图：bridge_send 可选 expectsReply 标明这条要回复；bridge_outbox 的 awaitingReply 列出标了要回复、还没收到 replyTo 回复的请求（含对方已 ack 的）与已等时长，bridge_agents 每个身份加 owesReplies（别人在等它回复的请求）；只展示，不通知、不催、不重发；信箱 schema 6，接口 2.1。 | idempotency, waiting-list-all-hosts, codex-request-via-mailbox |
| codex-identity-recovery | Codex 会话在 bridge 重启后丢失信箱身份时能自己恢复：bridge_send、bridge_ack 等对名字记在 Codex 任务名下、调用方又无法核实会话的情况，报错给出可照抄的重新登记调用并写明自己的名字不需要 takeover，去掉误导的接管说明；技能遇到该报错先重新登记再重试，遇到 Transport closed 停止重试并请用户完全退出重开 ChatGPT。 | identity-check, upgrade-codex-restart-check |
| reply-own-message-guidance | 发件人用 replyTo 指向自己发出的消息时规则不变（只有收件人能回复），报错改为给出可照抄的续写方式：原消息有线程时带该 threadId、不带 replyTo 发新消息，没有线程时发新消息并在正文写明补充 #N；threadId 与原消息线程不一致的报错同样给出原线程名。 | identity-check, awaiting-reply-view |
| read-own-sent | bridge_inbox 的 messageId 也能分段读回调用方自己发出的消息正文（不加新参数，旁观读取规则与已读记录不变）；收发双方都不是调用方时，报错说明这一点并建议向发件人或收件人要原文；接口 2.2。 | long-messages, inbox-read-receipt |
| expiry-notice-reason | 唤醒到期通知与 bridge_wake_status 的说明按真实原因给出：Claude 收件方离线到期时说会话没在运行、请用户打开那个会话，不再误报为被 Bypass permissions／crossSessionInbound 扣下；只有 Claude 回执确为 held 时才给扣下说明。 | claude-offline-notice |
| request-closing | 一份答复可以同时关掉发给自己的多条请求（bridge_send 的 alsoAnswers），发件人可以撤回自己的请求（withdraws，单独记为已撤回，不算答复）；awaitingReply、owesReplies 与消息状态据此不再误算；技能与服务端说明要求每条 expectsReply 都用 replyTo 作答；信箱 schema 7，接口 2.3。 | awaiting-reply-view, reply-own-message-guidance |
| agents-view-polish | bridge_agents 的结果可分页（maxChars、afterName），退役身份只给精简条目；bridge_wake_status 按编号查询不再限收发双方，与 bridge_inbox 一致；Claude 在线状态加 activity（busy／idle）；向 Codex 应用问在线状态最多等 2 秒，无回答仍报 not-loaded；接口 2.4，schema 不变。 | awaiting-reply-view, presence-polish, codex-not-loaded, request-closing |
| accepted-unread-notice | Codex 收件方的唤醒已 accepted 但满 5 分钟仍未读也未 ack 时，把送达标为存疑：桌面通知用户（每条消息一次，沿用现有开关），发件方的 bridge_outbox／bridge_wake_status 与 bridge_agents 等待信息带存疑标记，并由 bridge 给发件方发一条自动通知；不加投递或唤醒状态，accepted 仍是终态，Claude 收件方不变；同时在接口文档写清 bridge_agents 的 lastSeen／lastActivity、presence running 与 waiting／owesReplies 清零条件；接口 2.5，schema 7 不变。 | codex-gated-wake, delivery-state-machine, claude-offline-notice, codex-not-loaded, agents-view-polish |
| codex-approval-presence | bridge_agents 的 presence 对 ChatGPT 应用已加载的 Codex 任务也能报 waiting-approval（命令或改文件等用户批准）与 waiting-input（等用户回答），信号取自应用本机 IPC 跟随推送里的待处理请求列表；只读请求、不存不转对话正文、绝不代为批准，查询限时、协议不符或读不到时退回 running，not-loaded 照旧；接口 2.6，只新增。 | presence-and-approval, codex-not-loaded, agents-view-polish |
| script-access | 运行时自带 ~/.agent-relay/bin/agent-relay 启动脚本（写死 node 与运行时绝对路径），供 launchd 等脚本只读调用 agents／outbox／sessions（与 MCP 同一份输出，只读打开信箱）并以用户确认登记的脚本身份发信（send，正文走文件或标准输入，发后即投递一次唤醒）；interface.json 登记四条命令，接口 2.8。 | identity-check, ops-commands, agents-view-polish, request-closing, codex-approval-presence |
| claude-plugin-label | doctor 的 claude-plugin 检查在 Claude 插件记录的版本标签与实际加载副本的版本不一致时给出 warn 和逐项清理建议（只提示、不动手），README 与技能写明以 doctor 而非 claude plugin list 的版本为准。 | install-truth |
| runtime-mark-scope | 运行时是否最新只按 bridge 里会被构建或运行的文件判断：只改测试或文档不再让 status 的 bridge.current 变 false、doctor 不再报运行时过期并建议 upgrade --confirm；UPSTREAM.sha256 逐文件完整性校验照旧，已装运行时不改 manifest 即可按新规则判断；接口不变。 | bridge-vendoring, delivery-state-machine, ops-commands |
| post-090-bridge | session 发给 script 身份时 bridge_send 与 CLI send 提示它不会被唤醒；bridge 版本号改为最近一次改动运行时的发版（本次 0.9.3），--version 与 MCP 显示它；D238 修订：重复重试也列出已在别处关掉的 skipped；closeRequests 缺 closure 行时报可读错误；接口 2.9、schema 7 不变，要升级运行时。 | script-access, request-closing, runtime-mark-scope |
| post-090-docs | 只动 hooks、测试与文档的一批小修：request-closing 的 spec 措辞与测试改名、补断言；doctor claude-plugin 清理建议细化（路径加引号、目录已删记录的说明与删法、project scope 只说明不给命令、next 按 scope 分组）；从本地克隆安装的升级说明补刷新标签两步；接口不变，不用升级运行时。 | request-closing, claude-plugin-label |
| delivery-robustness | 0.9.4 补丁：Claude 回执 held 持续 90 秒未放行才告警，告警与提示改为「按权限模式对等扣住」；bridge_send 提交后的写库失败不再报错而是返回已存编号加警告；expireDue 走索引、claim 无事不开写事务；幂等重试比对前先清扫过期消息；接口 2.10、schema 7 不变，要升级运行时。 | expiry-notice-reason, delivery-state-machine, idempotency, request-closing, post-090-bridge |
| script-inbox-ack | 运行时 CLI 新增 inbox 与 ack，只代表 script 身份读收件箱（读到即记已读，含长消息分段）并确认直发与群发，会话身份一律拒绝；改写 D251 发给 script 身份的提示；README 退役与已知问题、接口文档 §2.4 更新；接口 2.11，schema 7 不变，要升级运行时。 | script-access, post-090-bridge, inbox-read-receipt, long-messages |
| release-commands | 维护者发版命令 scripts/release.py：check、prepare 只读与本机准备，publish、install、upgrade 默认只预览、--confirm 才执行（不停 bridge、不自动回滚），smoke 跑 doctor，evidence 出摘要；每步最后一行 JSON；供 autopilot「插件」模板调用，发布上限 prepare；RELEASING.md 改为调用命令；插件行为与接口不变。 | runtime-mark-scope, post-090-docs |
| paused-session-link | 收件的 Claude 会话被桌面版暂停或已关闭时，发送警告、待处理说明、离线通知与过期通知都明确请用户点开它，并附一句可直接转告用户的话；Claude 桌面会话登记时可带上自己的 claude:// 会话链接与标题（可选字段，只记录、不作证明），离线通知点击即打开该会话、提示里带标题；提示还说明发送方若是 Claude 桌面会话，可应用户要求用桌面版会话消息工具手动叫醒，bridge 不自动叫醒；接口 2.12，schema 8。 | claude-offline-notice, notice-click-focus, expiry-notice-reason |
| outbox-stale-filter | bridge_outbox 默认不再列出已过期或收件方已退役的消息，结果用 hiddenStale 写明隐藏了几条，新增可选参数 includeStale 把它们列回来；collab 技能看发件箱时报隐藏条数；运行时 CLI 不加参数；只改查询、不删消息、不自动退役；接口 2.13，schema 8 不变。 | awaiting-reply-view, expiry-notice-reason, script-access |
| idle-wake-batching | 不需要回复且发送方未显式要求唤醒的消息，在 Claude 收件会话空闲超过阈值（默认 60 分钟，BRIDGE_IDLE_HOLD_MS 可配，0 关闭）时不单独唤醒，提醒以单独状态攒住、不挡后面的提醒；收件会话活过来、有照常唤醒的消息或某条临近过期 1 小时时放出；唤醒原因新增 idle 并写明已攒住未唤醒；CLI 加 --wake；Codex 收件方不变；接口 2.14。 | durable-ordering, presence-and-approval, rewake-on-return, paused-session-link |
| agy-inbox-watch | 纯 AGY 适配层按需只读后台监听（hooks/agy_inbox_watch.py + collab 规则与文档）：利用 AGY 后台任务退出自动唤醒机制监听未读直发与注册后广播，不修改共享 bridge/ runtime 与 schema，含防未 ack 死循环、防重复挂起与单次超时上限护栏。 | mailbox-core |

Build order: acceptance-kit → mailbox-core → session-routing → cross-host-delegation → packaging → state-migration → delegation-fixes → test-isolation → bridge-vendoring → delivery-state-machine → durable-ordering → idempotency → identity-check → ops-commands → safe-uninstall → round2-fixes → acceptance-kit-round2 → adapter-node → cleanup-gaps → register-retired-hint → codex-gated-wake → delegation-sidecar-race → acceptance-030-gaps → ci-macos → notify-channel → orchestrator-removal → legacy-cli-cleanup → inbox-read-receipt → upgrade-recovery → retire-cli-guard → server-db-guard → state-migration-safety → delegation-claim → delegation-store-init → ack-wake-atomic → upgrade-restart-note → ci-on-demand → wake-any-mode → presence-and-approval → long-messages → mailbox-polish → delegation-cross-host → delegation-user-context → delegation-hygiene → delegation-continue-parity → presence-polish → install-docs-accuracy → takeover-wake-rebind → claude-delegation-realhost → install-truth → holder-still-running → notice-location → delegation-status-read-only → notice-click-focus → notice-click-live-tab → join-hint-on-missing-target → claude-offline-notice → claude-offline-notice-fixes → codex-request-via-mailbox → upgrade-codex-restart-check → ack-records-read → waiting-list-all-hosts → rewake-on-return → codex-not-loaded → awaiting-reply-view → codex-identity-recovery → reply-own-message-guidance → read-own-sent → expiry-notice-reason → request-closing → agents-view-polish → accepted-unread-notice → codex-approval-presence → script-access → claude-plugin-label → runtime-mark-scope → post-090-bridge → post-090-docs → delivery-robustness → script-inbox-ack → release-commands → paused-session-link → outbox-stale-filter → idle-wake-batching → agy-inbox-watch

<!-- Spec Guard 按严格串行推进。为兼容上游格式，逗号分组会按左到右顺序展开为单模块步骤，不代表并行授权。 -->
<!-- 加固模块（test-isolation、delivery-state-machine、durable-ordering、idempotency、identity-check、ops-commands、
     safe-uninstall）在第一轮联调通过后用 add-module 逐个插入，不在本次评审范围内。 -->

---

## 评审记录

- [x] 模块边界确认（砍掉或替换一个模块，不需要重写其他模块的需求）
- [x] 依赖方向单向无环（互相依赖 = 它们本来就是一个模块）
- [x] module id 已定稿（kebab-case，之后绝不改名 —— 同一个 id 同时是
      `spec/<id>.md`、`tasks/<id>/`、`.agent/state.json` 的 `activeModule` 和 Proposal 中的模块名，
      已发布的 Proposal 改不动）
- [x] 构建顺序符合依赖拓扑

评审人：用户（delegation-fixes 在第一轮联调通过后、加固之前构建；D7 测试归 acceptance-kit；D1 改名归 mailbox-core）
日期：2026-10-07
