#!/bin/sh
# Convert finished Seven renders (tmp/seven/qa/<clip>_<tag>[_female]_loop.mp4, 3x loop, 512px) to the app's
# public/videos/<male|female>/<slug>.{mp4,webp}: one loop, 30 fps, small. Default OUT is a preview dir, not public/.
# usage: [TAG=style] [OUT=tmp/deploy_preview/videos] script/seven/to_public.sh [slug=clip ...]   (default: the 26 app exercises)
cd "$(dirname "$0")/../.."
TAG=${TAG:-style}; OUT=${OUT:-tmp/deploy_preview/videos}
MAP=${*:-"jumping_jacks=jumping-jacks high_knees=high-knees-running-in-place mountain_climbers=mountain-climbers burpees=burpees squat_jumps=plie-squat-jumps skater_hops=lateral-skaters step_up=step-ups shadow_boxing=shadow-boxing squat=squats wall_sit=wall-sit lunge=lunges lateral_lunge=lateral-lunges glute_bridge=bridge-pose calf_raise=calf-raises sumo_squat=plie-squats push_up=push-ups tricep_dip=triceps-dips push_up_rotation=push-ups-with-rotation pike_push_up=pike-push-ups shoulder_taps=shoulder-taps inchworm=hand-walkouts crunch=crunches plank=plank side_plank=side-plank bicycle_crunch=supine-bicycles superman=supermans"}
for p in $MAP; do s=${p%%=*}; c=${p#*=}
  for fig in male female; do
    suf=""; [ $fig = female ] && suf=_female
    src=tmp/seven/qa/${c}_$TAG${suf}_loop.mp4
    [ -f "$src" ] || { echo "MISSING $fig $s"; continue; }
    d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$src"); t=$(echo "$d / 3" | bc -l)
    mkdir -p $OUT/$fig
    ffmpeg -v error -y -t $t -i "$src" -vf fps=30 -c:v libx264 -pix_fmt yuv420p -crf 25 -preset slow -movflags +faststart -an $OUT/$fig/$s.mp4
    ffmpeg -v error -y -i $OUT/$fig/$s.mp4 -frames:v 1 "${TMPDIR:-/tmp}/poster.png" && cwebp -quiet -q 80 "${TMPDIR:-/tmp}/poster.png" -o $OUT/$fig/$s.webp   # still poster, like script/grok/make.sh
    echo "ok $fig $s $(du -k $OUT/$fig/$s.mp4 | cut -f1)KB"
  done
done
