# -*- coding: utf-8 -*-
"""preCompact: когда контекст уже уплотняется, один раз за сессию показывает
пользователю, что пора сделать handoff.

В Cursor перед отправкой сообщения нельзя дописать контекст агенту, поэтому
напоминание идёт сюда, а не в ответ модели. Порог — 70% окна. Ступень помнится
по conversation_id во временном каталоге, чтобы не повторять на каждом сжатии.
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cursor_io import emit, load  # noqa: E402

THRESHOLD = 70
STATE_DIR = Path(os.environ.get("CONTEXT_REMINDER_STATE_DIR") or Path(tempfile.gettempdir()) / "cursor-context-reminder")


def main() -> int:
    data = load()
    percent = data.get("context_usage_percent")
    if not isinstance(percent, (int, float)) or percent < THRESHOLD:
        emit({})
        return 0
    sid = str(data.get("conversation_id") or data.get("session_id") or "unknown")
    state = STATE_DIR / f"{sid}.txt"
    try:
        if state.is_file():
            emit({})
            return 0
    except OSError:
        pass
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        state.write_text(str(int(percent)), encoding="utf-8")
    except OSError:
        pass
    tokens = data.get("context_tokens")
    window = data.get("context_window_size")
    size = ""
    if isinstance(tokens, int) and isinstance(window, int) and window:
        size = f", {tokens // 1000}K из {window // 1000}K"
    emit({
        "user_message": (
            f"Контекст сессии заполнен на {int(percent)}%{size}. "
            "Имеет смысл зафиксировать handoff и продолжить в новой сессии."
        )
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
