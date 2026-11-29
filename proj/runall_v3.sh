#!/bin/bash
# V3 : race part (110.8s -> 299.1s) rendered with render_v3.py; the intro (c1) and the outro (c6) are shared with v1/v2.
cd "$(dirname "$0")"; mkdir -p out
[ -f out/ok1 ] || { python3 render.py 55.56 110.8 out/c1.mp4 && touch out/ok1; }
[ -f out/ok6 ] || { python3 render.py 299.1 351.04 out/c6.mp4 && touch out/ok6; }
i=0
for r in "110.8 160.0" "160.0 205.0" "205.0 250.0" "250.0 299.1"; do
  i=$((i+1)); [ -f out/v3ok$i ] || { python3 render_v3.py $r out/v3_c$i.mp4 && touch out/v3ok$i; }
done
ORIG=${ORIG:-../projet-2.mp4}; MUSIC=${MUSIC:-../eborts.mp3}
[ -f out/orig.mp4 ] || ffmpeg -y -i "$ORIG" -an -vf "fps=25,format=yuv420p" -c:v libx264 -preset veryfast -crf 16 out/orig.mp4
printf "file 'orig.mp4'\nfile 'c1.mp4'\nfile 'v3_c1.mp4'\nfile 'v3_c2.mp4'\nfile 'v3_c3.mp4'\nfile 'v3_c4.mp4'\nfile 'c6.mp4'\n" > out/list_v3.txt
ffmpeg -y -f concat -safe 0 -i out/list_v3.txt -i "$MUSIC" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest ../clip_final_v3.mp4
echo done > out/v3alldone
