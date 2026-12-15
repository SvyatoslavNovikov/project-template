# -*- coding: utf-8 -*-
"""sessionStart: если на машине нет CLAUDE.local.md, один раз кладёт в контекст
просьбу предложить создать его по .claude/claude-local.template.md.

Файл личный и в git не входит. Есть файл — хук молчит.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cursor_io import emit, load  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    load()
    if (ROOT / "CLAUDE.local.md").is_file():
        emit({})
        return 0
    emit({
        "additional_context": (
            "На этой машине нет CLAUDE.local.md (личные правила, в git не попадает). "
            "В начале ответа одной строкой предложи пользователю создать его по шаблону "
            ".claude/claude-local.template.md: спроси недостающее (роль, как к нему обращаться, "
            "что можно делать без вопроса) и ничего не придумывай. Если откажется — не напоминай."
        )
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
