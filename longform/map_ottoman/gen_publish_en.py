"""EN-паспорт «Ottoman Empire on a map» для M1lash93eng: главы по timeline_en (audio/cues_en.json) → publishing/queue/en_map_ottoman.json.
python -I longform/map_ottoman/gen_publish_en.py <film_dir> [publish_at]"""
import json, sys
from pathlib import Path
film = Path(sys.argv[1]); publish_at = sys.argv[2] if len(sys.argv) > 2 else None
root = Path(__file__).resolve().parents[2]
cues = json.loads((film / 'audio/cues_en.json').read_text(encoding='utf-8'))
T = lambda i: cues['lines'][i - 1]['t0']
CH = [(0, 'The empire at its peak: 1683'), (T(9) - 1, 'Chapter 1. The border must move'), (T(27), 'Gallipoli: the first step into Europe'),
      (T(36), 'Kosovo and Nicopolis'), (T(43) - 1, 'Chapter 2. Ankara: a sultan in captivity'), (T(52), 'The siege of Constantinople, 1453'),
      (T(66), 'Selim I: Persia, Egypt, Mecca'), (T(71), 'Suleiman the Magnificent'), (T(82) - 1, 'Chapter 3. The border turns back'),
      (T(90), 'Vienna, 1683'), (T(102), 'Russia and the Balkans'), (T(111), 'World War I'), (T(116), 'The end of the sultanate'), (T(120), 'Answering the three questions')]
fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
chapters = '\n'.join(f"{fmt(max(0, t))} {n}" for t, n in CH)
title = 'The Ottoman Empire on a Map: How a Border Village Took Constantinople and Lasted 600 Years'
desc = f"""How a tiny frontier principality on the edge of Byzantium reached Constantinople in 150 years, why the empire lasted more than six centuries, and why it fell apart in the end. The whole story on a map, year by year.

What do you think finished the empire off: lost wars or trade moving to the ocean? Tell me in the comments.

Chapters:
{chapters}

Disputed points (founding date, number of ships, area at the peak are historians' estimates) are in the pinned comment.

Maps: historical-basemaps by A. Ourednik, GPL-3.0 (https://github.com/aourednik/historical-basemaps); Natural Earth (public domain). Some early borders are approximate and drawn dashed.
Illustrations are AI-generated (Stable Diffusion XL) and labelled "Illustration" on screen.
Narration: M1lash studio synthetic voice.

Music:
"Echoes of Time v2", "Gathering Darkness", "Lightless Dawn" Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0 License
http://creativecommons.org/licenses/by/4.0/

#history #ottomanempire #maps"""
tags = ['Ottoman Empire', 'history on a map', 'fall of Constantinople', 'Suleiman the Magnificent', 'Turkish history',
        'siege of Vienna 1683', 'historical maps', 'history', 'M1lash', 'documentary']
pin = """Sources and disputed points:
• The 1299 founding date is conventional; chronicles about Osman were written ~100 years later.
• Gallipoli 1354: taken after an earthquake; details differ between sources.
• Adrianople fell between 1361 and 1371, most often given as ~1369.
• Battle of Ankara: July 20 or 28, 1402.
• Ships hauled overland in 1453: 70 or 80 depending on the source.
• Area at the peak (~5.2 million km²) is an estimate.
What do you think finished the empire off: wars or trade?"""
assert len(title) <= 100, len(title)
man = {'channel': 'en', 'mirror_of': 'map_ottoman', 'metadata': {'type': 'long', 'title': title, 'description': desc, 'tags': tags, 'category_id': '27',
       'made_for_kids': False, 'contains_synthetic_media': True, 'playlist': 'History on a Map', 'pinned_comment': pin,
       'thumbnail': 'films/films/map_ottoman/thumb_en.jpg'}}
if publish_at: man['publish_at'] = publish_at
(root / 'publishing/queue/en_map_ottoman.json').write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
print(len(title), 'chars;', chapters.count('\n') + 1, 'chapters')
