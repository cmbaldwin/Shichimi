#!/bin/sh
# QA: source clip | our render, as a side-by-side mp4 and a 8-frame contact sheet (source row over render row).
# usage: script/seven/compare.sh <clip.mov> <render_dir with f_0001.png...> <out_prefix>
set -e
clip=$1; ren=$2; out=$3
ffmpeg -v error -y -i "$clip" -framerate 60 -i "$ren/f_%04d.png" \
  -filter_complex "[0:v]scale=512:512[a];[1:v]scale=512:512[b];[a][b]hstack" -c:v libx264 -pix_fmt yuv420p -crf 18 "$out.mp4"
ffmpeg -v error -y -i "$clip" -framerate 60 -i "$ren/f_%04d.png" \
  -filter_complex "[0:v]select='not(mod(n\,30))',scale=256:256,tile=8x1[a];[1:v]select='not(mod(n\,30))',scale=256:256,tile=8x1[b];[a][b]vstack" \
  -frames:v 1 "$out.png"
echo "$out.mp4 $out.png"
