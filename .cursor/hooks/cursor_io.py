# -*- coding: utf-8 -*-
"""Общий разбор stdin/stdout хуков Cursor.

События разрешения (beforeShellExecution, subagentStart) при пустом
или невалидном JSON блокируют действие. Поэтому «пропустить» — это явный
{"permission":"allow"}, а не тишина.
"""
from __future__ import annotations

import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
try:
    sys.stdin.reconfigure(encoding="utf-8")
except Exception:
    pass


def load() -> dict:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def tool_input(payload: dict) -> dict:
    raw = payload.get("tool_input")
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            return {}
    return raw if isinstance(raw, dict) else {}


def edited_path(payload: dict) -> str:
    """Путь файла из postToolUse. Cursor пишет path, Claude Code — file_path."""
    inp = tool_input(payload)
    return inp.get("path") or inp.get("file_path") or payload.get("file_path") or ""


def emit(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def allow() -> None:
    emit({"permission": "allow"})


def deny(reason: str) -> None:
    emit({
        "permission": "deny",
        "user_message": reason,
        "agent_message": reason,
    })


def ask(reason: str) -> None:
    emit({
        "permission": "ask",
        "user_message": reason,
        "agent_message": reason,
    })


def note(text: str) -> None:
    emit({"additional_context": text})
