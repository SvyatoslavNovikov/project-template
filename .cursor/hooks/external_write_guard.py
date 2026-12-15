# -*- coding: utf-8 -*-
"""beforeShellExecution: та же проверка, что .claude/hooks/external_write_guard.py.

Запись во внешние системы не блокируется, а спрашивает подтверждение (permission ask).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from claude_bridge import permission_hook  # noqa: E402
from cursor_io import load  # noqa: E402


def main() -> int:
    payload = load()
    return permission_hook(
        "external_write_guard.py",
        {"command": payload.get("command") or ""},
        {"cwd": payload.get("cwd") or ""},
    )


if __name__ == "__main__":
    sys.exit(main())
