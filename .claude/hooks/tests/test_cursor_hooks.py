# -*- coding: utf-8 -*-
"""Хуки Cursor: протокол permission и мост к проверкам Claude Code.

Запуск из корня: python -m unittest discover -s .claude/hooks/tests -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CURSOR = ROOT / ".cursor" / "hooks"


def run_hook(name: str, payload: dict) -> dict:
    proc = subprocess.run(
        [sys.executable, str(CURSOR / name)],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
    )
    text = (proc.stdout or "").strip()
    if not text:
        raise AssertionError(f"{name} молчит (код {proc.returncode}): {proc.stderr}")
    return json.loads(text)


class SecretGuardTest(unittest.TestCase):
    def test_allows_plain_command(self):
        result = run_hook("secret_guard.py", {"command": "python -c \"print(1)\""})
        self.assertEqual(result.get("permission"), "allow")

    def test_denies_token_literal(self):
        result = run_hook("secret_guard.py", {"command": "set JIRA_TOKEN=abcdefghij123456"})
        self.assertEqual(result.get("permission"), "deny")
        self.assertIn("токен", result.get("agent_message", "").lower())

    def test_claude_script_speaks_cursor_when_command_is_top_level(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / ".claude" / "hooks" / "secret_guard.py")],
            input=json.dumps({"command": "git status"}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=str(ROOT),
        )
        self.assertEqual(json.loads(proc.stdout).get("permission"), "allow")


class AgentModelGuardTest(unittest.TestCase):
    def test_allows_project_agent(self):
        result = run_hook("agent_model_guard.py", {"subagent_type": "req-writer", "subagent_model": "sonnet"})
        self.assertEqual(result.get("permission"), "allow")

    def test_denies_general_purpose_on_sonnet(self):
        result = run_hook("agent_model_guard.py", {"subagent_type": "generalPurpose", "subagent_model": "sonnet"})
        self.assertEqual(result.get("permission"), "deny")

    def test_allows_general_purpose_on_grok(self):
        result = run_hook(
            "agent_model_guard.py",
            {"subagent_type": "generalPurpose", "subagent_model": "grok-4.7-medium"},
        )
        self.assertEqual(result.get("permission"), "allow")


class ContextReminderTest(unittest.TestCase):
    def test_silent_below_threshold(self):
        result = run_hook("context_size_reminder.py", {"context_usage_percent": 10, "conversation_id": "test"})
        self.assertEqual(result, {})


if __name__ == "__main__":
    unittest.main()
