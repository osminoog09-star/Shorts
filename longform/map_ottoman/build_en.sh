#!/usr/bin/env bash
# EN-версия «Османов»: отдельная папка films/films/map_ottoman_en (копия движка, index.html = index_en.html), свой голос/микс/рендер.
# bash longform/map_ottoman/build_en.sh   (из корня репо)
set -euo pipefail
R=$(pwd); W=C:/M1lash/Работа/map_ottoman; S=films/films/map_ottoman; D=films/films/map_ottoman_en
export NODE_PATH="$R/tools/VideoSpawner/node_modules" PYTHONIOENCODING=utf-8
mkdir -p $D/audio $D/render
cp $S/film.js $S/geo.js $S/i18n_en.js $S/render.js $S/dump_cues.js $D/; cp -r $S/pics $D/
sed 's#timeline_en.js#timeline.js#' $S/index_en.html > $D/index.html
python -I longform/map_ottoman/make_timeline.py jobs/voice/map_ottoman_en.json $W/voice_en $D/timeline.js
(cd $D && node dump_cues.js)
python -I longform/map_ottoman/mix.py $D $W/voice_en/audio media/music | tail -1
python -I longform/map_ottoman/make_srt.py jobs/voice/map_ottoman_en.json $D/audio/cues.json $D/render/ottoman_en.srt
cp $D/audio/cues.json $S/audio/cues_en.json
python -I longform/map_ottoman/gen_publish_en.py $S
DUR=$(python -c "import json;print(json.load(open('$D/audio/cues.json'))['dur'])")
(cd $D && rm -rf render/chunks && DUR=$DUR FPS=30 node render.js 4 > $W/render_en.log 2>&1)
rm -f C:/M1lash/Готово/ottoman_en_20261212.mp4
bash longform/map_ottoman/finish.sh $D/render/map_ottoman_en.mp4 ottoman_en_20261212 || bash longform/map_ottoman/finish.sh $D/render/map_ottoman.mp4 ottoman_en_20261212
python skills/ext/ffmpeg-skill/scripts/check.py C:/M1lash/Готово/ottoman_en_20261212.mp4 --platform youtube | grep -E "FAIL|checks|LUFS|peak"
