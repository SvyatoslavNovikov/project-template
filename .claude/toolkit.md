# Инструментарий Claude Code и Cursor

Что шаблон даёт Claude Code и Cursor и как настроить под проект. Правила работы — в [`CLAUDE.md`](../CLAUDE.md).

## Скиллы (`.claude/skills/`)

| Скилл | Когда |
|---|---|
| `handoff` | Граница фаз, контекст больше ~200K, пауза дольше часа: состояние в `docs/handoff/`, работа продолжается в новой сессии |
| `bug-report` | Описано сломанное поведение или прогон дал `failed`/`blocked`: баг в `docs/requirements/bugs/`, `defects` на требование, `defect` в строке прогона |
| `regression-report` | Прогон в `docs/tests/runs/`: состав из сьюита, статусы, `revision`, `outcome`, разбор падений. Массовые CI-результаты в git не идут |
| `meeting-notes` | После встречи по требованиям: конспект в `docs/meetings/`, решения — правками в затронутые эпики и стори после подтверждения пользователя |

## Агенты (`.claude/agents/`)

| Агент | Модель | Когда |
|---|---|---|
| `req-writer` | sonnet | Оформить принятые решения в эпик, стори, SR, NFR по шаблонам: ID по реестру, `parent`/`children`/`links`. Пакет стори — параллельно, ID выдаёт основной поток |
| `req-reviewer` | opus | Проверка требований и кейсов перед показом и перед `review`/`approved`: трассировка, инварианты, противоречия, глоссарий. Только чтение |
| `test-case-author` | sonnet | Кейсы в `docs/tests/cases/` из approved SR и NFR и критериев приёмки стори: ID по реестру тестов, `verifies`, без дублей. Пакет требований — параллельно, ID выдаёт основной поток |
| `app-developer` | sonnet | Код приложения (репозиторий кода рядом, см. `CLAUDE.md`, «Разработка и решения») по утверждённым SR, NFR и кейсам: тесты с ID кейсов, ADR по указанию. Общается только с основным потоком, мелкие решения реализации принимает сам, решения уровня SR возвращает готовыми с опорой на стори. Не коммитит. Поправки — тому же агенту через `SendMessage` |
| `code-reviewer` | opus | Независимое ревью кода после `app-developer`: корректность, безопасность, SR, NFR, ADR, проверяют ли тесты то, что в кейсе. Получает diff и требования, но не отчёт разработчика. Только чтение и запуск тестов |
| `playwright-runner` | sonnet | Прогон Playwright-тестов по кейсам `docs/tests` (приёмка, регресс, проверка бага), заведение раннера и автотестов по кейсам. Сырой отчёт — в `tmp/agents/playwright/`, прогон в `docs/tests/runs/` — только по просьбе |

Новый агент — файл `.claude/agents/<имя>.md` с заголовком `name`, `description`, `model` (и при необходимости `tools`, `effort`, `maxTurns`); `name` совпадает с именем файла. Префикс ID в тексте агента не прописывать: брать его из `docs/requirements/_registry.md` и `docs/tests/_registry.md`.

## Хуки (`.claude/hooks/` + `.claude/settings.json`)

| Хук | Событие | Что делает |
|---|---|---|
| `local_rules_check.py` | SessionStart | Нет `CLAUDE.local.md` — предлагает создать по `.claude/claude-local.template.md` |
| `secret_guard.py` | PreToolUse (Bash, PowerShell) | Запрещает литералы токенов в команде и `git add` каталогов сырых выгрузок |
| `external_write_guard.py` | PreToolUse (Bash, PowerShell) | Спрашивает подтверждение на запись во внешние системы; чтение и `--dry-run` пропускает |
| `frontmatter_lint.py` | PostToolUse (Write, Edit) | Проверяет заголовок агентов и скиллов: с ошибкой в YAML приложение молча их не регистрирует |
| `docs_lint.py` | PostToolUse (Write, Edit) | Механика `docs/requirements` и `docs/tests`: имена и ID, дерево и `children`, связи, справочники, `level` и `mode`, `severity` бага, кейсы (`verifies`, заполненные «Шаги» и «Ожидаемый результат» с `review`), сьюиты, прогоны, инварианты, реестры. Показывает замечания по изменённому файлу и реестру его пространства |

`command_parse.py` — общий разбор команд для хуков: отличает запуск скрипта от упоминания в `git add`, `grep` или тексте коммита. `hook_config.py` читает настройки.

### Настройка под проект: `.claude/hooks/config.json`

По умолчанию списки пустые: хуки проверяют только литералы токенов (имена на `_TOKEN`, `_SECRET`, `_PASSWORD`, `_API_KEY` и заголовки `Bearer …`). Когда у проекта появляется внешняя система, её описывают здесь:

```json
{
  "secret_env": ["JIRA_TOKEN"],
  "export_dirs": ["jira-export/"],
  "write_hosts": ["jira\\.example\\.com"],
  "client_files": ["scripts/lib/jira_client.py"],
  "apply_scripts": ["scripts/jira.py"]
}
```

- `secret_env` — имена переменных с токенами, которые не ловятся общим правилом.
- `export_dirs` — каталоги сырых выгрузок; их же добавить в `.gitignore`.
- `write_hosts` — регулярные выражения хостов: запись на них только с подтверждением.
- `client_files` — Python-клиенты API: методы с `_post`/`_put`/`_delete` считаются записью.
- `apply_scripts` — скрипты, которые без `--apply` работают в dry-run.

### Проверки

```bash
python -m unittest discover -s .claude/hooks/tests -v
```

```bash
python .claude/hooks/frontmatter_lint.py
```

```bash
python .claude/hooks/docs_lint.py docs
```

`docs_lint.py` без аргументов проверяет всё, с путями — показывает замечания только по ним; код выхода 1 при ошибках, предупреждения (`warn`) его не меняют. Нужен PyYAML (`pip install pyyaml`): без него хук молчит, CLI завершается с кодом 2. Смысл требований линтер не проверяет: это `req-reviewer`.

Тесты хуков работают на временном репозитории со своим конфигом и не зависят от `config.json` проекта. После правки хуков прогнать их.

## Cursor (`.cursor/`)

Те же скиллы и агенты, что в таблицах выше, в виде, в котором их читает Cursor. Сделано по образцу lk-context: отдельные файлы, модели Grok, протокол хуков Cursor. Процессы конкретного продукта (Jira, Test IT, Confluence) сюда не входят — они в `optional/`.

| | Claude Code | Cursor |
|---|---|---|
| Агенты | `.claude/agents/` | `.cursor/agents/` |
| Скиллы | `.claude/skills/` | `.cursor/skills/` |
| Хуки | `.claude/settings.json` | `.cursor/hooks.json` |

Скиллы: источник правды — `.claude/skills/`. Копия для Cursor обновляется скриптом (он же подставляет модель общего агента: в Claude Code `sonnet`, в Cursor `grok-4.7-medium`):

```bash
python scripts/sync-cursor-skills.py
```

Агенты правятся в обоих местах: текст один, отличаются модель и то, как зовут инструменты. В Cursor нет `SendMessage` — поправки `app-developer` это повторный запуск того же агента.

| Агент | Модель в Cursor |
|---|---|
| `req-writer`, `test-case-author` | `grok-4.7-medium` |
| `app-developer` | `grok-4.7[reasoning_effort=medium,fast=false]` |
| `playwright-runner` | `grok-4.7[reasoning_effort=low,fast=false]` |
| `req-reviewer`, `code-reviewer` | `grok-4.7[reasoning_effort=high,fast=false]` |

`generalPurpose` без модели Grok или Composer хук `agent_model_guard` не пускает: Sonnet и Opus оплачиваются отдельно. Для механики указывайте `grok-4.7-medium`.

Хуки Cursor вызывают те же проверки, что `.claude/hooks/` (токены, запись наружу, заголовок, `docs_lint`, `local_rules_check` на `sessionStart`). Свои у Cursor: `context_size_reminder` на `preCompact` (порог 70% окна — пора сделать handoff) и `agent_model_guard` на `subagentStart`. Запись во внешнюю систему по-прежнему спрашивает подтверждение, а не блокирует молча.

Модуль `optional/figma` написан под Claude in Chrome. В Cursor макет читается встроенным браузером (`cursor-ide-browser`); агента подключают отдельно, когда модуль копируют в проект.

## Дополнительные модули (`optional/`)

Интеграции и инструменты не для каждого проекта: подключаются копированием по `README.md` модуля, список — [`optional/README.md`](../optional/README.md). Подключённый агент или скилл добавить в таблицы выше.

| Модуль | Что даёт |
|---|---|
| `figma` | Агент `figma-reader` и рецепт `docs/figma-reading.md`: макеты Figma по node-id через Claude in Chrome |
| `common` | Основа интеграций: `http_client.py` (dry-run по умолчанию), `artifacts.py` (артефакты и `external`) |
| `jira`, `confluence`, `testit` | CLI с `--apply`, скилл и фрагмент `config.json` для хуков; ключи внешних объектов — в `external` |

## Обновления шаблона

Проекты копируют шаблон, а не ссылаются на него. Изменения в `.claude/` и `CLAUDE.md` записывать в [`CHANGELOG.md`](CHANGELOG.md), чтобы в проекте было видно, что уже перенесено.
