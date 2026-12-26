# agent-relay 协作细节与运维手册（按需查阅）

本手册承接日常 [collab Skill](../skills/collab/SKILL.md) 之外的长细则、运行时运维命令与各宿主具体规则，仅在需要时按需读取，不常驻会话上下文。

---

## 1. 解析插件根目录（执行钩子脚本前运行）

在运行下方任何 `$ROOT/hooks/...` 命令前，在同一 shell 中执行本块定位当前宿主加载的插件目录（Claude 替换 `CLAUDE_PLUGIN_ROOT`，Codex 读取已启用条目的 `source.path`，AGY 读取 `PLUGIN_ROOT` 或 `agy plugin list --json`；绝不猜缓存目录或读取任何宿主内部缓存清单文件）：

<!-- agent-relay-root -->
```bash
ROOT="${CLAUDE_PLUGIN_ROOT}"
if [ ! -f "$ROOT/hooks/native_collaboration_runtime.py" ] && [ -n "${PLUGIN_ROOT:-}" ]; then
  ROOT="${PLUGIN_ROOT}"
fi
AGY_CHECKED=0
if [ ! -f "$ROOT/hooks/native_collaboration_runtime.py" ] && [ -n "${ANTIGRAVITY_CONVERSATION_ID:-}${ANTIGRAVITY_LS_ADDRESS:-}" ]; then
  AGY_CHECKED=1
  ROOT="$(agy plugin list --json 2>/dev/null </dev/null | python3 -c '
import json, sys
try:
    plugins = json.load(sys.stdin)
except ValueError:
    plugins = []
if not isinstance(plugins, list):
    plugins = []
print(next((p["path"] for p in plugins if isinstance(p, dict) and p.get("name") == "agent-relay"
            and p.get("enabled") and isinstance(p.get("path"), str)), ""))')"
fi
if [ ! -f "$ROOT/hooks/native_collaboration_runtime.py" ]; then
  ROOT="$(codex plugin list --json 2>/dev/null </dev/null | python3 -c '
import json, sys
try:
    plugins = json.load(sys.stdin).get("installed", [])
except (AttributeError, ValueError):
    plugins = []
print(next((p["source"]["path"] for p in plugins if isinstance(p, dict) and p.get("name") == "agent-relay"
            and p.get("enabled") and isinstance(p.get("source"), dict) and p["source"].get("path")), ""))')"
fi
if [ ! -f "$ROOT/hooks/native_collaboration_runtime.py" ] && [ "$AGY_CHECKED" -eq 0 ]; then
  ROOT="$(agy plugin list --json 2>/dev/null </dev/null | python3 -c '
import json, sys
try:
    plugins = json.load(sys.stdin)
except ValueError:
    plugins = []
if not isinstance(plugins, list):
    plugins = []
print(next((p["path"] for p in plugins if isinstance(p, dict) and p.get("name") == "agent-relay"
            and p.get("enabled") and isinstance(p.get("path"), str)), ""))')"
fi
[ -f "$ROOT/hooks/native_collaboration_runtime.py" ] || { echo "cannot locate the agent-relay plugin root: Claude did not fill in CLAUDE_PLUGIN_ROOT and neither codex nor agy plugin list names an enabled agent-relay" >&2; exit 2; }
```
<!-- /agent-relay-root -->

---

## 2. 运行时管理与体检（只读优先 · 改动先问）

1. **查看状态与体检（纯只读）**：
   ```bash
   python3 -B "$ROOT/hooks/native_collaboration_runtime.py" status
   python3 -B "$ROOT/hooks/native_collaboration_runtime.py" doctor
   ```
   - `claude-plugin` 标明实际加载版本，不以 `claude plugin list` 的旧记录标签为准；`node-too-old` 表示低于 `22.5.0`。
   - 需要验证桌面通知弹窗时，仅在用户要求下才追加 `--test-notification`。
2. **安装与接入宿主（仅在用户明确授权后执行）**：
   ```bash
   python3 -B "$ROOT/hooks/native_collaboration_runtime.py" install
   python3 -B "$ROOT/hooks/native_collaboration_adapters.py" claude
   python3 -B "$ROOT/hooks/native_collaboration_adapters.py" codex
   python3 -B "$ROOT/hooks/native_collaboration_adapters.py" install-claude
   python3 -B "$ROOT/hooks/native_collaboration_adapters.py" install-codex
   ```
   - `install-codex` 与 `--approve-mailbox-tools` 执行时都 `prints every approval table it writes`（写入 `[mcp_servers.agent_relay.tools.<tool>]`），供用户核对。
   - Claude 会话首次加入可运行 `python3 -B "$ROOT/hooks/native_collaboration_adapters.py" claude-allow-rules` 打印 `claude-allow-rules` 规则；加不加由用户决定，不要替用户修改 `~/.claude/settings.json` 或 `~/.codex/config.toml`。
3. **升级、回滚、恢复与卸载（先关闭所有使用信箱的会话）**：
   - `upgrade --confirm`、`rollback --confirm`、`recover --confirm` 均通过 `native_collaboration_runtime.py` 执行，不要手工移动或删 `runtime.previous-*` / `backups/`。
   - 宿主移除使用 `uninstall-claude --confirm-uninstall` / `uninstall-codex --confirm-uninstall`，运行时移除使用 `native_collaboration_runtime.py uninstall --confirm`（保留 `mailbox/` 与 `data/`）。
4. **身份退役与脚本身份**：
   - `python3 -B "$ROOT/hooks/native_collaboration_retire.py" --name '<exact-name>' --confirm-retire`（仅在用户明确批准且无未确认投递时）。
   - 脚本身份预览与注册：`~/.agent-relay/bin/agent-relay register-script-identity '<name>' [--confirm]`。

---

## 3. 注册、唤醒、消息与备忘录细则

1. **Desktop 会话联动（paused-session-link）**：
   - Claude 桌面应用中的会话如有桌面应用的 `get_session` 工具，注册时先以 `"self"` 调用它，并将返回的 `link` 与可选 `title` 作为 `desktop: {link, title}` 传给 `bridge_register`；终端 Claude Code 省略 `desktop`。绝不传另一个会话的 link（never another session's link）。
2. **Claude Bypass 与唤醒边界**：
   - 只有用户明确要求才绑定唤醒（`wake: "auto"` 或 `{app: "codex", sessionId}`），任何权限模式都可绑定；但 Claude 处于 **Bypass permissions** 时，`crossSessionInbound` 会扣住对端提醒直到过期（见 bridge `docs/BACKGROUND-WAKE.md`），需用户自行设定，不替用户改设置。
   - `bridge_send` 成功仅证明入箱。用 `bridge_wake_status` 按原 `messageId` 查询，遇到 `unknown` 不重发。`wake.state: accepted` 表示宿主接受唤醒。收件方取信也能使 `deliveryState` 变为 `accepted`，仅凭该状态不能判断已读或接手。
   - 空闲攒批说明（interface 2.14）：**要对方回答的消息用 `expectsReply: true`**，**纯通知两者都不写**，**只有对方空闲也必须马上叫醒（例如用户在等）时才写 `wake: true`**；当用户询问为何未收到提醒而**唤醒显示 `idle`** 时，说明**提醒被攒住了，等收件方下次醒来一起送到，消息没有丢**。
3. **待回复、过期过滤与长消息**：
   - 等新来信时用 `bridge_wait` 加 `acknowledge: false`，避免自动确认。指定 `messageId` 时只等原消息结果，可能先返回 `acknowledged`。ACK 不证明已回复、接手或完成。
   - 等业务答复时，用 `bridge_outbox` 加 `awaitingReply: true` 查 `expectsReply` 请求。已确认的请求仍可能待回复。撤回（`withdraws`）、失败、过期或收件方退役也会让请求离开列表，不能凭列表为空断定已回复。
   - 答复用 `replyTo` 指向原请求。合并答复的其他请求填 `alsoAnswers`，只认发送结果 `closed` 中标为 `answered` 的项。`skipped` 不算本次答复。同一 `threadId` 不足以确认回复。
   - 用原消息状态的 `replies` 找到答复编号，再用 `bridge_inbox` 读正文。拒绝也算 `replied`。接手看明确承诺，完成看可核验的交付结果和验收证据。
   - 调用 `bridge_outbox` 若返回 `hiddenStale`（`outbox-stale-filter`），向用户补充：`「另有 N 条已过期或收件方已退役，未列出」`；要查旧消息传 `includeStale: true`，绝不擅自确认或删消息。
   - 收件人只取一页也可能返回 `readRecorded: true`，ACK 或关联回复也可补记读取，均不能证明已读完全文。用 `bridge_inbox` 传原 `messageId`，将 `nextOffset` 作为下次 `bodyOffset`，分段读完（不用 Bash）并处理后才 `bridge_ack`。
   - 发件人用 `bridge_inbox(messageId)` 回看原文或旁观者查信均不记读。以本人身份收信仍见 `readRecorded: false` 时，先重新 `bridge_register` 再读一次。如报 `Transport closed` 请完全退出 ChatGPT 应用或重开 Claude 会话后用原名重新登记。
4. **本地备忘录 CLI 详情（已弃用，仅作历史兼容保留）**：
   - 日常跨项目分诊备忘统一记入 `~/.agent-memos/<project>.md`；以下 `~/.agent-relay/bin/agent-relay memo` 原语已弃用，仅作历史兼容保留（需要安装好的运行时提供 `BRIDGE_DB_PATH`）：
     - `memo add <title> [--project P] [--high] [--from-session S] [--note TEXT] [--json]`
     - `memo list [--project P] [--all-projects] [--all | --done] [--limit N] [--json]`
     - `memo note <id> <text> [--json]` / `memo close <id> [--note TEXT] [--json]`
     - `memo from-msg <msg_id> [--title T] [--project P] [--high] [--json]`（直接关联原消息并幂等去重）

---

## 4. Antigravity（AGY）按需实时接听

仅在用户明确要求“开启接听 / 实时唤醒 / 继续接听”时，在 `$ROOT` 下挂起只读监听脚本：
`"$ROOT/hooks/agy_inbox_watch.py" --agent <名字> --timeout <秒>`（默认 `1800`，上限 `7200`；可加 `--thread <id>` 或 `AGENT_RELAY_AGY_WATCH_TIMEOUT`）。
- 已有同身份任务在跑直接复用；切后台后立刻结束当前轮，绝不轮询；
- 收到 `event: "message"` 后通过 `bridge_inbox` 读全正文并处理，仅当全部已读并 `bridge_ack`（`remainingUnread == 0`）才自动重挂；超时或用户喊停则停止。

详情底层规范亦见 [collaboration-runtime.md](collaboration-runtime.md)。
