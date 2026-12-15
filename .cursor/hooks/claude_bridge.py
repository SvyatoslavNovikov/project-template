# -*- coding: utf-8 -*-
"""Запуск хука из .claude/hooks с его JSON и перевод ответа в протокол Cursor.

Логика проверок живёт в хуках Claude Code (и покрыта их тестами). Здесь только
форма входа и выхода: Cursor кладёт команду в корень события и ждёт permission,
Claude Code — tool_input и hookSpecificOutput.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_HOOKS = ROOT / ".claude" / "hooks"

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cursor_io import allow, ask, deny, note  # noqa: E402


def _run(script: str, payload: dict, args: list[str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLAUDE_HOOKS / script), *(args or [])],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
    )


def _parsed(stdout: str) -> tuple[str | None, str]:
    text = (stdout or "").strip()
    if not text:
        return None, ""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, text
    specific = data.get("hookSpecificOutput") or {}
    decision = specific.get("permissionDecision") or data.get("permission")
    reason = (
        specific.get("permissionDecisionReason")
        or specific.get("additionalContext")
        or data.get("systemMessage")
        or data.get("agent_message")
        or data.get("user_message")
        or ""
    )
    return decision, reason


def permission_hook(script: str, tool_input: dict, extra: dict | None = None) -> int:
    payload: dict = {"tool_input": tool_input}
    if extra:
        payload.update(extra)
    proc = _run(script, payload)
    decision, reason = _parsed(proc.stdout)
    if decision == "deny":
        deny(reason or "команда отклонена хуком")
    elif decision == "ask":
        ask(reason or "нужно подтверждение")
    elif proc.returncode not in (0, None):
        deny((proc.stderr or "").strip() or f"{script} завершился с кодом {proc.returncode}")
    else:
        allow()
    return 0


def context_hook(script: str, tool_input: dict) -> int:
    proc = _run(script, {"tool_input": tool_input}, ["--hook"])
    _, reason = _parsed(proc.stdout)
    if reason:
        note(reason)
    return 0
