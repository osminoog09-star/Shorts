#!/usr/bin/env bash
# Финал: BT.601 → BT.709 (перекодирование nvenc, звук копируется) → C:/M1lash/Готово/<name>.mp4
# bash longform/map_ottoman/finish.sh <in.mp4> <name>
set -e
OUT="C:/M1lash/Готово/$2.mp4"
ffmpeg -v error -y -i "$1" -map 0:v -map 0:a -vf "scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p" \
  -c:v h264_nvenc -preset p6 -rc vbr -cq 19 -b:v 0 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -movflags +faststart "$OUT"
echo "$OUT"
