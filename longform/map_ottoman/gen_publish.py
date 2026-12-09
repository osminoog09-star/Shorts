"""Паспорт публикации «Османы на карте»: главы по реальным таймингам (audio/cues.json) → PUBLISH.md + publishing/queue/map_ottoman.json.
python -I longform/map_ottoman/gen_publish.py <film_dir> [publish_at ISO]"""
import json, sys
from pathlib import Path

film = Path(sys.argv[1]); publish_at = sys.argv[2] if len(sys.argv) > 2 else None
root = Path(__file__).resolve().parents[2]
cues = json.loads((film / 'audio/cues.json').read_text(encoding='utf-8'))
T = lambda i: cues['lines'][i - 1]['t0']
CH = [(0, 'Империя на пике: 1683'), (T(9) - 1, 'Глава 1. Граница должна двигаться'), (T(27), 'Галлиполи: первый шаг в Европу'),
      (T(36), 'Косово и Никополь'), (T(43) - 1, 'Глава 2. Анкара: султан в плену'), (T(52), 'Осада Константинополя, 1453'),
      (T(66), 'Селим I: Персия, Египет, Мекка'), (T(71), 'Сулейман Великолепный'), (T(82) - 1, 'Глава 3. Граница поворачивает назад'),
      (T(90), 'Вена, 1683'), (T(102), 'Россия и Балканы'), (T(111), 'Первая мировая'), (T(116), 'Конец султаната'), (T(120), 'Ответы на три вопроса')]
fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
chapters = '\n'.join(f"{fmt(max(0, t))} {n}" for t, n in CH)
title = 'Османская империя на карте: как пограничное княжество взяло Константинополь и продержалось 600 лет'
desc = f"""Как маленький бейлик на краю Византии за полтора века дошёл до Константинополя, почему империя продержалась больше шести веков и почему она всё-таки развалилась. Вся история на карте, год за годом.

А как думаешь ты: что сильнее всего добило империю, проигранные войны или ушедшая торговля? Пиши в комментариях.

Главы:
{chapters}

Источники фактов и спорные места (даты основания, число кораблей, площадь на пике — оценки историков) — в закреплённом комментарии.

Карты: historical-basemaps, A. Ourednik, GPL-3.0 (https://github.com/aourednik/historical-basemaps); Natural Earth (public domain). Отдельные границы ранних лет дорисованы приблизительно и показаны пунктиром.
Иллюстрации созданы ИИ (Stable Diffusion XL), подписаны в кадре как «Иллюстрация».
Озвучка: синтезированный голос студии M1lash.

Музыка:
"Echoes of Time v2", "Gathering Darkness", "Lightless Dawn" Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0 License
http://creativecommons.org/licenses/by/4.0/

#история #османскаяимперия #карта"""
tags = ['Османская империя', 'история на карте', 'падение Константинополя', 'Сулейман Великолепный', 'история Турции',
        'осада Вены 1683', 'исторические карты', 'история', 'M1lash', 'документальный']
pin = """Источники и спорные места:
• Дата основания 1299 условная, хроники об Османе написаны через ~100 лет.
• Галлиполи 1354: город заняли после землетрясения; детали в источниках расходятся.
• Адрианополь взят между 1361 и 1371, чаще называют ~1369.
• Битва при Анкаре: 20 или 28 июля 1402.
• Волок кораблей 1453: 70 или 80 судов по разным источникам.
• Площадь на пике ~5,2 млн км² — оценка.
А ты как думаешь: что сильнее добило империю, войны или ушедшая торговля?"""
man = {'channel': 'ru', 'metadata': {'type': 'long', 'title': title, 'description': desc, 'tags': tags, 'category_id': '27',
       'made_for_kids': False, 'contains_synthetic_media': True, 'playlist': 'История на карте', 'pinned_comment': pin,
       'thumbnail': 'films/films/map_ottoman/thumb.jpg'}}
if publish_at: man['publish_at'] = publish_at
assert len(title) <= 100, len(title)
(root / 'publishing/queue/map_ottoman.json').write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
md = f"# PUBLISH — Османы на карте\n\n**Название ({len(title)}):** {title}\n\n**Описание:**\n\n```\n{desc}\n```\n\n**Теги:** {', '.join(tags)}\n\n**Закреп:**\n\n```\n{pin}\n```\n\n**Категория:** Образование (27) · не для детей · синтетический контент: да · плейлист «История на карте» · обложка `films/films/map_ottoman/thumb.jpg`\n"
(root / 'longform/map_ottoman/PUBLISH.md').write_text(md, encoding='utf-8', newline='\n')
print(chapters)
