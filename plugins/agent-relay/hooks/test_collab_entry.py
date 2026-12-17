#!/usr/bin/env python3
"""Contract tests for the human-facing native collaboration entry."""
from pathlib import Path
import unittest


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILL = PLUGIN_ROOT / "skills" / "collab" / "SKILL.md"
GUIDE = PLUGIN_ROOT / "references" / "collaboration-guide.md"
OPS_COMMAND = PLUGIN_ROOT / "commands" / "collaboration.md"
REFERENCE = PLUGIN_ROOT / "references" / "collaboration-runtime.md"
VALIDATE = PLUGIN_ROOT.parents[1] / "scripts" / "validate.sh"


class CollabEntryContractTest(unittest.TestCase):
    def skill_text(self) -> str:
        self.assertTrue(SKILL.is_file())
        return SKILL.read_text(encoding="utf-8")

    def test_short_natural_language_entry_and_scope(self):
        text = self.skill_text()
        self.assertLessEqual(len(text.encode("utf-8")), 2500)
        for retired in ("collaboration-ops", "session-delegation", "session-routing"):
            self.assertFalse((PLUGIN_ROOT / "skills" / retired).exists())
            self.assertNotIn(retired, text)
        for phrase in (
            "name: collab",
            "加入本机",
            "~/.agent-memos/<project>.md",
            "已弃用",
            "references/collaboration-guide.md",
        ):
            self.assertIn(phrase, text)
        guide = GUIDE.read_text(encoding="utf-8")
        for phrase in (
            "已弃用",
            "~/.agent-memos/<project>.md",
            "memo add",
            "memo list",
            "memo note",
            "memo close",
            "memo from-msg",
        ):
            self.assertIn(phrase, guide)

    def test_native_join_is_lazy_private_and_current_session_only(self):
        text = self.skill_text()
        for phrase in (
            "bridge_register", "bridge_sessions", "thisSession", "CODEX_THREAD_ID",
            "短随机后缀", "不能替另一个会话注册",
        ):
            self.assertIn(phrase, text)

    def test_wake_requires_opt_in_and_binds_in_any_permission_mode(self):
        text = self.skill_text()
        self.assertLess(text.index("默认 `wake: null`"), text.index("明确要求"))
        self.assertNotIn("未开启自动批准", text)
        for phrase in ('wake: "auto"', "任何权限模式"):
            self.assertIn(phrase, text)
        guide = GUIDE.read_text(encoding="utf-8")
        for phrase in ("Bypass", "crossSessionInbound", "BACKGROUND-WAKE.md", "不替用户改设置"):
            self.assertIn(phrase, guide)
        readme = (PLUGIN_ROOT.parents[1] / "README.md").read_text(encoding="utf-8")
        for phrase in ("Bypass", "crossSessionInbound", "BACKGROUND-WAKE.md"):
            self.assertIn(phrase, readme)

    def test_directory_and_name_resolution_are_truthful(self):
        text = self.skill_text()
        for phrase in (
            "唯一匹配", "零匹配", "多匹配", "`unknown` 保持未知",
        ):
            self.assertIn(phrase, text)
        guide = GUIDE.read_text(encoding="utf-8")
        for phrase in (
            "nextOffset", "bodyOffset", "不用 Bash", "claude-allow-rules",
            "不要替用户修改",
        ):
            self.assertIn(phrase, guide)

    def test_send_ack_wait_and_unknown_are_independent(self):
        text = self.skill_text()
        for phrase in (
            "bridge_send", "bridge_inbox", "bridge_ack", "bridge_wait",
            "bridge_wake_status", "bridge_outbox",
            "acknowledge: false", "`unknown` 保持未知",
        ):
            self.assertIn(phrase, text)

    def test_unavailable_native_runtime_has_no_alternate_transport(self):
        text = self.skill_text()
        for phrase in (
            "不尝试第二条传输", "无 `bridge_*` 工具",
        ):
            self.assertIn(phrase, text)

    def test_installing_codex_says_which_approvals_it_writes(self):
        guide = GUIDE.read_text(encoding="utf-8")
        self.assertIn("prints every approval table it writes", guide)
        readme = (PLUGIN_ROOT.parents[1] / "README.md").read_text(encoding="utf-8")
        self.assertIn("执行时会列出写进 `~/.codex/config.toml` 的这 10 张审批表", readme)

    def test_readme_commands_use_the_installed_plugin_directory(self):
        readme = (PLUGIN_ROOT.parents[1] / "README.md").read_text(encoding="utf-8")
        user_part = readme.split("## 许可与致谢", 1)[0]
        self.assertNotIn("plugins/agent-relay/hooks/", user_part)
        self.assertNotIn("<插件目录>/hooks/state_migration.py", user_part)
        self.assertIn("### 找到插件目录", user_part)
        self.assertIn("claude plugin list --json", user_part)
        self.assertIn("codex plugin list --json", user_part)

    def test_operator_surfaces_are_explicit_and_history_preserving(self):
        for path in (GUIDE, OPS_COMMAND):
            text = path.read_text(encoding="utf-8")
            self.assertIn("collab", text)
            self.assertIn("native_collaboration_runtime.py", text)
            self.assertIn("native_collaboration_adapters.py", text)
        reference = REFERENCE.read_text(encoding="utf-8")
        self.assertIn("A fresh plugin", reference)
        self.assertIn("keeping backlog", reference)

    def test_repository_validation_runs_the_entry_contract(self):
        self.assertIn(
            'TESTS_GLOB="plugins/agent-relay/hooks/test_*.py"',
            VALIDATE.read_text(encoding="utf-8"),
        )


if __name__ == "__main__":
    unittest.main()
