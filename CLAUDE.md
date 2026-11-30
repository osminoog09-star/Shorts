@AGENTS.md

# Вход для Claude — M1lash Studio (обновлено 30.11.2026)

Передача от GPT принята 06.11 (голос Qwen3 1.7B ICL утверждён Денисом, run `42101115487` SUCCESS). Повторно её не принимать.

**С чего начинать:** `AGENTS.md` (приоритет над всем) → раздел **Claude** в `tasks/NOW.md` → верх `HANDOFF.md` → `skills/m1lash-studio/SKILL.md` (чек-лист «Уроков»).

## Раскладка на ПК (с 30.11.2026)

- **Репозиторий (код, скилы, задачи):** `C:\Users\osmin\Desktop\youtube` — свежий клон `osminoog09-star/Shorts`.
- **Данные остаются в `C:\M1lash`:** `models`, `venv`, `private` (образец голоса), `Работа`, `Готово`. Скрипты `scripts/pc/*` берут код из своего репо, данные — из `M1LASH_ROOT` (по умолчанию `C:\M1lash`), переносить ничего не нужно.
- Старый клон `C:\M1lash\Shorts` не удалять: в нём незапушенные локальные правки (8 коммитов publish/скилы, изменённые AGENTS/HANDOFF/NOW, `jobs/voice/ai_*.json`).
- **Скилы на Windows:** git кладёт симлинки как текстовые файлы. После каждого clone/pull запускать `powershell -ExecutionPolicy Bypass -File scripts/pc/fix_skill_links.ps1` (junction + skip-worktree, git остаётся чистым).
- **VideoSpawner** (`tools/VideoSpawner`, не в git): живые черновики кодовых видео и заметки на кадрах → Claude. Хаб `http://127.0.0.1:7790`, фильмы в `films/` (не в git), MCP `videospawner` (инструменты `hub_*`). Рендер — только по просьбе.
- **Разбор видео:** скил `watch` (`skills/ext/watch`), экономно: `--no-whisper --max-frames 40`.

Приватные WAV/embedding/секреты/фильмы — не публиковать. PAUSED мультпроекты не возобновлять. YouTube без «ок» Дениса не трогать (кроме режима `autonomy: full`, см. AGENTS §6).
