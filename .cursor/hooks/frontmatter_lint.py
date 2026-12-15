# -*- coding: utf-8 -*-
"""postToolUse(Write|StrReplace): та же проверка, что .claude/hooks/frontmatter_lint.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from claude_bridge import context_hook  # noqa: E402
from cursor_io import edited_path, load  # noqa: E402


def main() -> int:
    return context_hook("frontmatter_lint.py", {"file_path": edited_path(load())})


if __name__ == "__main__":
    sys.exit(main())
