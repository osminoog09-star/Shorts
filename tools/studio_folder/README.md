# 2D M1lash Studio

Всё про мультики M1lash в одной папке: движок, скилы, голоса, аналитика и аудит. Это копия для работы и просмотра. Главные файлы живут в репозитории `C:\Users\osmin\Desktop\youtube`, данные в `C:\M1lash`. Обновить папку:

```
powershell -ExecutionPolicy Bypass -File C:\Users\osmin\Desktop\youtube\tools\studio_folder\update_desktop.ps1
```

## Что где лежит

| папка | что внутри |
|---|---|
| `1_Движок\2d-video` | движок рендера (canvas, плеер, рендер покадрово, звук). Проекты в копию не входят, они в `youtube\2d-video\projects` |
| `1_Движок\tools_mult` | конвейер мультика: new.py, plates.py, layout.py, rhythm.py, build.py, audit.py, набор `kit\mult.js`, риг героя |
| `1_Движок\tools_qc` | аудитор качества `auditor.py` |
| `1_Движок\tools_research` | разбор похожих каналов (выборка и история роликов) |
| `2_Скилы` | m1lash-auditor (аудитор), m1lash-human-touch (ролик без следов конвейера), m1lash-studio (правила студии, §2к мультики), prevent-script-from-ai-slop (сценарий), m1lash-story-editor, watch (разбор видео со звуком) |
| `3_Голоса` | 5 образцов Fish от Дениса и таблица, какой голос кому (`voices.md`). Приватно, никуда не выкладывать |
| `4_Аналитика` | аудит движка 12.12, база знаний `learnings.md`, журнал роликов `videos.csv`, исследования конкурентов, свежий снимок YouTube API |

## Мультик за 7 шагов

Все команды из папки `C:\Users\osmin\Desktop\youtube`.

1. Проект: `python -X utf8 tools/mult/new.py <slug> "Название"`.
2. Сценарий: реплики, хук, вопрос зрителю в `story/plan.json`, сценарий проверить скилом prevent-script-from-ai-slop.
3. Голоса: задание `jobs/voice/<slug>.json` (DEN = `voice_fn`, героиня = `voice_ff`), `python -I scripts/studio_voice_tts.py --job jobs/voice/<slug>.json --out <папка>`.
4. Фоны: `story/plates.json`, затем `python -X utf8 tools/mult/plates.py <slug>` (SDXL на видеокарте, около 40 с на фон).
5. Раскладка: `python -X utf8 tools/mult/layout.py 2d-video/projects/<slug>`. Печатает `RHYTHM_PASS` или WARN по правилам ритма.
6. Сцены: код в `scenes/shots/*.js`, героев рисовать через `actor()` (губы по голосу). Пробный лист: `node render.mjs --project projects/<slug> --sheet` в папке 2d-video.
7. Сборка: `python -X utf8 tools/mult/build.py <slug>` (тест без выдачи: `--draft`). Готовый `_up.mp4` меньше 10 МБ и копия в `C:\M1lash\Готово\<дата>_2d`.

## Правила ритма (аудит 12.12)

- средняя склейка ≤ 2,2 с, самая длинная ≤ 3,5 с (длинную реплику резать `"split": "auto"`);
- новое событие в 3–5 с: там главный отток зрителей;
- первое слово ≤ 0,5 с или звук события на 0 с;
- губы двигаются по голосу, вопрос не закрывает лицо.

## Перед заливкой

```
python -X utf8 tools/qc/auditor.py <final.mp4> --project 2d-video/projects/<slug>
```

Аудитор меряет файл, звук, совпадение речи со сценарием, чёрные и замершие кадры, ритм и делает листы кадров. Потом агент смотрит листы и слушает ролик по чек-листу `2_Скилы\m1lash-auditor` и правит признаки из `2_Скилы\m1lash-human-touch`. Ролик с FAIL не заливать.

## Голоса

Таблица в `3_Голоса\voices.md`. Решение Дениса 12.12: голоса Fish «Энергичный рассказчик» (DEN), «Приятный женский» (героиня), «Опытный диктор» (документальные), запасные «Кубик» и «Лера».

## Аналитика

- `4_Аналитика\аудит_движка\2026-12-12_2d_engine_audit.md`: цифры по нашим мультикам, что держит зрителя;
- `4_Аналитика\learnings.md`: выводы с уверенностью, читать перед новым роликом;
- `4_Аналитика\исследования`: доноры и разбор похожих каналов.
