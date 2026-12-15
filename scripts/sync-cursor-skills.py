# -*- coding: utf-8 -*-
"""Синхронизирует .claude/skills/ -> .cursor/skills/ (односторонне).

.claude/skills — источник правды (пишутся и поддерживаются для Claude Code).
Cursor читает скиллы из .cursor/skills/. Скрипт зеркалирует содержимое: копирует
новые и изменённые файлы, удаляет из .cursor-копии файлы, которых больше нет
в .claude-версии.

Ничего не пишет в обратную сторону и не трогает папки в .cursor/skills/,
которых нет в .claude/skills/ (считаем их специфичными для Cursor).

При копировании применяется короткий список замен: то, что в Claude Code
называется иначе, чем в Cursor (модель общего агента). Остальной текст
копируется как есть.

Использование:
    python scripts/sync-cursor-skills.py            # синхронизировать
    python scripts/sync-cursor-skills.py --dry-run   # только показать, что изменится
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / ".claude" / "skills"
DEST_DIR = REPO_ROOT / ".cursor" / "skills"

# Замены при копировании. Источник в .claude остаётся для Claude Code.
TEXT_FIXES = (
    ("`general-purpose` с `model: sonnet`", "`generalPurpose` с `model: grok-4.7-medium`"),
)

# Маркеры инфраструктуры Claude Code — только предупреждение, текст всё равно синкается.
CLAUDE_ONLY_MARKERS = (
    ".claude/hooks",
    ".claude/agents",
    "SendMessage",
    "general-purpose",
    "model: sonnet",
    "model: opus",
)


def iter_skill_files(skill_dir: Path) -> list[Path]:
    return sorted(p for p in skill_dir.rglob("*") if p.is_file())


def for_cursor(src: Path) -> bytes:
    if src.suffix.lower() not in {".md", ".txt"}:
        return src.read_bytes()
    text = src.read_text(encoding="utf-8")
    for old, new in TEXT_FIXES:
        text = text.replace(old, new)
    return text.replace("\r\n", "\n").encode("utf-8")


def sync_skill(src_dir: Path, dst_dir: Path, dry_run: bool) -> tuple[list[str], list[str], list[str]]:
    created, updated, removed = [], [], []
    src_files = {p.relative_to(src_dir): p for p in iter_skill_files(src_dir)}
    dst_files = {p.relative_to(dst_dir): p for p in iter_skill_files(dst_dir)} if dst_dir.exists() else {}

    for rel, src_path in src_files.items():
        dst_path = dst_dir / rel
        src_bytes = for_cursor(src_path)
        if not dst_path.exists():
            if not dry_run:
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                dst_path.write_bytes(src_bytes)
            created.append(str(rel))
        elif dst_path.read_bytes().replace(b"\r\n", b"\n") != src_bytes:
            if not dry_run:
                dst_path.write_bytes(src_bytes)
            updated.append(str(rel))

    for rel in dst_files:
        if rel not in src_files:
            if not dry_run:
                (dst_dir / rel).unlink()
            removed.append(str(rel))

    return created, updated, removed


def find_warnings(text: str) -> list[str]:
    lower = text.lower()
    return [marker for marker in CLAUDE_ONLY_MARKERS if marker.lower() in lower]


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="только показать изменения, ничего не писать")
    args = parser.parse_args()

    if not SOURCE_DIR.exists():
        print(f"Нет каталога {SOURCE_DIR}", file=sys.stderr)
        return 1

    total_created = total_updated = total_removed = 0
    all_warnings: list[tuple[str, list[str]]] = []

    for skill_dir in sorted(p for p in SOURCE_DIR.iterdir() if p.is_dir()):
        name = skill_dir.name
        dst_dir = DEST_DIR / name
        created, updated, removed = sync_skill(skill_dir, dst_dir, args.dry_run)

        if created or updated or removed:
            parts = []
            if created:
                parts.append(f"+{len(created)} новых")
            if updated:
                parts.append(f"~{len(updated)} изменено")
            if removed:
                parts.append(f"-{len(removed)} удалено")
            prefix = "[dry-run] " if args.dry_run else ""
            print(f"{prefix}{name}: {', '.join(parts)}")
            for rel in created:
                print(f"    + {rel}")
            for rel in updated:
                print(f"    ~ {rel}")
            for rel in removed:
                print(f"    - {rel}")
        else:
            print(f"{name}: без изменений")

        total_created += len(created)
        total_updated += len(updated)
        total_removed += len(removed)

        skill_md = skill_dir / "SKILL.md"
        if skill_md.exists():
            warnings = find_warnings(for_cursor(skill_md).decode("utf-8"))
            if warnings:
                all_warnings.append((name, warnings))

    extra_in_cursor = []
    if DEST_DIR.exists():
        source_names = {p.name for p in SOURCE_DIR.iterdir() if p.is_dir()}
        extra_in_cursor = sorted(
            p.name for p in DEST_DIR.iterdir() if p.is_dir() and p.name not in source_names
        )

    print()
    print(f"Итого: +{total_created} / ~{total_updated} / -{total_removed}")

    if all_warnings:
        print()
        print("Скиллы, где после замен ещё упоминается инфраструктура Claude Code")
        print("(содержимое всё равно синкается; проверьте, что формулировка годится для Cursor):")
        for name, warnings in all_warnings:
            print(f"  - {name}: {', '.join(sorted(set(warnings)))}")

    if extra_in_cursor:
        print()
        print("В .cursor/skills есть папки, которых нет в .claude/skills (не трогаю, считаю Cursor-специфичными):")
        for name in extra_in_cursor:
            print(f"  - {name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
