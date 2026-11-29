#!/bin/bash
# Renders the new part (55.56s -> end) in 6 chunks, then assembles with the original video + mp3
cd "$(dirname "$0")"; mkdir -p out
i=0
for r in "55.56 110.8" "110.8 160.0" "160.0 205.0" "205.0 250.0" "250.0 299.1" "299.1 351.04"; do
  i=$((i+1)); [ -f out/ok$i ] || { python3 render.py $r out/c$i.mp4 && touch out/ok$i; }
done
ORIG=${ORIG:-../projet-2.mp4}; MUSIC=${MUSIC:-../eborts.mp3}
ffmpeg -y -i "$ORIG" -an -vf "fps=25,format=yuv420p" -c:v libx264 -preset veryfast -crf 16 out/orig.mp4
printf "file 'orig.mp4'\n" > out/list.txt; for i in 1 2 3 4 5 6; do echo "file 'c$i.mp4'" >> out/list.txt; done
ffmpeg -y -f concat -safe 0 -i out/list.txt -i "$MUSIC" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest ../clip_final.mp4
