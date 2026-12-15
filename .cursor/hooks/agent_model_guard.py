# -*- coding: utf-8 -*-
"""subagentStart(generalPurpose): не пускать общий агент на стороннюю модель.

Агенты проекта берут модель из своего заголовка, этот хук их не смотрит.
generalPurpose без модели наследует модель чата. Sonnet, Opus и другие
сторонние модели оплачиваются отдельно от Grok. Разрешены Grok и Composer.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cursor_io import allow, deny, load  # noqa: E402

INCLUDED = re.compile(r"(grok|composer)", re.IGNORECASE)
REASON = (
    "generalPurpose запущен без модели Grok или Composer либо на сторонней модели "
    "(Sonnet, Opus и другие оплачиваются отдельно). Укажите model grok-4.7-medium."
)


def main() -> int:
    data = load()
    agent = data.get("subagent_type") or ""
    if agent not in ("generalPurpose", "general-purpose"):
        allow()
        return 0
    model = str(data.get("subagent_model") or "").strip()
    if model and INCLUDED.search(model):
        allow()
        return 0
    deny(REASON)
    return 0


if __name__ == "__main__":
    sys.exit(main())
