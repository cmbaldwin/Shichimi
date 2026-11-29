#!/bin/sh
# QA: source clip | our render, as a side-by-side mp4 and a 8-frame contact sheet (source row over render row).
# The render is one loop starting at source frame <start> (fit/cam.json "start"); the source is trimmed to match.
# usage: script/seven/compare.sh <clip.mov> <render_dir with f_0001.png...> <out_prefix> [start]
set -e
clip=$1; ren=$2; out=$3; st=${4:-0}
n=$(ls "$ren" | grep -c '^f_.*png$')
step=$(( n / 8 )); [ "$step" -gt 0 ] || step=1
src="[0:v]trim=start_frame=$st:end_frame=$((st + n)),setpts=PTS-STARTPTS,scale=512:512"
ffmpeg -v error -y -i "$clip" -framerate 60 -i "$ren/f_%04d.png" \
  -filter_complex "$src[a];[1:v]scale=512:512[b];[a][b]hstack" -c:v libx264 -pix_fmt yuv420p -crf 18 "$out.mp4"
ffmpeg -v error -y -i "$clip" -framerate 60 -i "$ren/f_%04d.png" \
  -filter_complex "$src,select='not(mod(n\,$step))',scale=256:256,tile=8x1[a];[1:v]select='not(mod(n\,$step))',scale=256:256,tile=8x1[b];[a][b]vstack" \
  -frames:v 1 "$out.png"
echo "$out.mp4 $out.png"
