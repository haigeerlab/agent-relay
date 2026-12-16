# agent-relay 常见问题与已知问题

[English](troubleshooting.en.md) | 简体中文

遇到任何异常先跑一次 `python3 -B <插件目录>/hooks/native_collaboration_runtime.py doctor`，每一项都会给出明确下一步；更细的排查顺序见[运行时说明](../plugins/agent-relay/references/collaboration-runtime.md)“Troubleshooting order”。常见运维与卸载步骤见 [运维与进阶参考](operations.md)。

## 常见问题与故障处理

**信箱工具报 `Transport closed`**
这个会话和信箱的连接断了，通常是运行时刚升级或 bridge 进程被结束，重试不会好转。Codex：用 ⌘Q 完全退出 ChatGPT 应用再打开；Claude Code：新开一个会话。连上之后先用原名重新登记一次再继续。

**消息一直是 `unknown`**
唤醒结果说不清时就标为 `unknown`，bridge **绝不自动重发**，你也不要重发。发给 Claude 会话时，对方没被扣住时 Claude Code 通常不给回执，消息会一直是 `unknown`，直到对方读到才变成 `accepted`，这是正常情况。想知道进展，问“刚才那条消息怎么样了”或“等它回复”。

**发送报错**
`bridge_send` 报错就说明这条没有存下。存下之后的步骤失败（例如数据库忙）时不报错，而是返回已存的编号并附警告 “Saved as #编号; … Do not send it again.”，唤醒由后台稍后重试。

**发给 Claude 会话的提醒被扣（held）、最后过期**
对方处于 Bypass permissions 时，Claude Code 会把提醒扣下等你批准，桌面应用里没有批准入口。见 [README 授权与安全](../README.md#授权与安全)。会话刚启动时 Claude Code 也会把提醒扣住几秒再自动放行，这不是 Bypass；bridge 要扣满 90 秒才通知发信方，扣住期间不要重发。

**Codex 会话显示 `not-loaded`**
ChatGPT 应用这次启动后还没打开过这个任务。在 ChatGPT 里点开它，消息就会送达；这不是连接或身份故障。ChatGPT 刚启动、正在加载很多任务时，2 秒内没回应也会暂时显示为 `not-loaded`，下一次调用会纠正。

**发送或 ack 被拒，说名字不是本会话注册的、或记在一个 Codex 任务名下**
bridge 重启后（Codex 还包括 ChatGPT 重启或长时间闲置的任务重新打开后），会话要用原名重新登记一次，再重做刚才那一步。不需要接管（takeover）。

**Claude 会话没在运行，消息送不进去**
Claude 桌面应用会在会话空闲时停掉它的进程。消息照旧排队，满 5 分钟会通知你；打开那个会话后消息就会送进去。发件方用 `bridge_outbox` 能看到 `pendingReason` 是 `offline`。
补救有两种：打开那个会话；或者在桌面应用里另一个 Claude 会话中说“给 `<那个会话的标题>` 发一句：查看联调消息，处理完确认”，桌面应用的跨会话消息（`SendMessage`）会把停掉的会话重新拉起来，它读完信箱就会处理。两个会话的权限模式不同时，这条消息可能被扣下等你批准。信箱消息本身叫不醒它，Codex 会话也没有这条路，只能打开那个会话。

**会话在等你授权**
通讯录里会写明。Claude 会话卡在授权弹窗上时，这台 Mac 会弹一条通知；Codex 任务（ChatGPT 已加载的）在批准框或等你回答时，通讯录报 `waiting-approval` 或 `waiting-input`，但不弹通知，要到 ChatGPT 应用里处理。

**升级后传新参数被拒（`expected boolean`）**
已经开着的会话拿到的还是旧的工具定义。Claude Code 新开会话，Codex 新开任务。

**没看到通知**
多数 Mac 上 `osascript` 的通知会被悄悄丢掉。装上 `terminal-notifier` 并在第一次弹出时允许它；`doctor --test-notification` 会弹一条测试通知。详见[通知与投递细节](notifications.md)。

**其他情况**
先跑 `doctor`，它对每一项都给出下一步。更细的排查顺序见[运行时说明](../plugins/agent-relay/references/collaboration-runtime.md)“Troubleshooting order”。

## 已知问题

只列现在仍有效的；各版本当时的说明见 [CHANGELOG.md](../CHANGELOG.md)。

- **发给 Claude 会话的消息常停在 `unknown`**（0.9.4 验收）：对方没被扣住时 Claude Code 通常不给回执，直到对方读到才变成 `accepted`。不要因此重发。
- **停掉的 Claude 会话，信箱叫不醒**（0.9.0）：Claude 桌面应用停掉的会话，信箱消息叫不醒，消息排队并在 5 分钟后通知你。打开它，或从另一个 Claude 桌面会话用跨会话消息叫醒它（见上文）。
- **Codex 任务在 ChatGPT 重启后第一次信箱调用会被拒一次**（0.7.1）：bridge 认不出调用它的 Codex 任务，会话按报错用原名重新登记后重做即可。
- **ChatGPT 刚重启、还没打开的任务报 `not-loaded`**（0.8.3），不会报等待状态。
- **Codex 的等待状态只在真实宿主上核对过运行命令批准和提问**（0.8.4）：改文件、权限申请、MCP 工具提问只有单元测试。
- **已经开着的请求不会自动关闭**（0.8.0）：要由收件方用 `alsoAnswers` 或发件方用 `withdraws` 清理；以结果里的 `closed` 为准。
- **Antigravity（AGY）只能通过“按需挂起只读监听”实现实时唤醒**：其他会话在 `bridge_agents` 中看到的 AGY 身份 `host` 为 `null`、`presence.state` 为 `unknown`、`wake` 为 `null`，给 AGY 发信时仍会看到“对方未绑定唤醒”的提示（若对方已开启实时接听属正常，**不要重发**）；未开启接听或监听超时/已休眠的 AGY 会话无法从外部冷启动唤醒，需切到该会话说“继续接听”或“查看联调消息”（见[宿主差异](host-differences.md) `H28`）。
- **还没在真实宿主上用 launchd 实测**（0.9.0）。
