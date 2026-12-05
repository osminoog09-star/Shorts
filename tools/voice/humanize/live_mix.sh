#!/bin/bash
# «Живой микс» голоса: убирает стерильность TTS — микрофон (срез низа/верха, тело 180 Гц, присутствие 5 кГц),
# маленькая комната (ранние отражения), лёгкая компрессия, тихий фон комнаты (-60 dB). usage: live_mix.sh in.wav out.wav
ffmpeg -v error -y -i "$1" -f lavfi -i "anoisesrc=color=pink:amplitude=0.0012:sample_rate=24000" -filter_complex \
"[0:a]aresample=24000,highpass=f=85,lowpass=f=11500,equalizer=f=180:t=q:w=1.2:g=2,equalizer=f=3000:t=q:w=1.5:g=-1.5,equalizer=f=5200:t=q:w=1.4:g=1.8,\
aecho=0.88:0.55:11|23|37:0.16|0.09|0.05,acompressor=threshold=-21dB:ratio=3:attack=6:release=140:makeup=2[v];\
[1:a]lowpass=f=4000[n];[v][n]amix=inputs=2:duration=first:weights=1 1:normalize=0" -c:a pcm_s16le "$2"
