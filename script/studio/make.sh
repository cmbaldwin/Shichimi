#!/bin/sh
# usage: script/studio/make.sh check|sheet|render|publish SLUG...|all
#   check    contact and clipping numbers        sheet    6 frames on one picture, tmp/studio/sheets/<slug>.png
#   render   full loop to tmp/studio/out/        publish  copy a rendered loop into public/videos/
# STUDIO_FIGURE=human draws the lifelike figure (see human.py; needs an mpfb2 checkout, MPFB_DATA).
# Runs in Blender (BLENDER=/path to override), or in any python that has bpy (PYTHON=/path).
set -e
cd "$(dirname "$0")/../.."
S=script/studio; OUT=tmp/studio${STUDIO_FIGURE:+-$STUDIO_FIGURE}; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
mode=$1; [ $# -gt 1 ] || { sed -n 2,6p "$S/make.sh"; exit 1; }; shift
[ "$1" = all ] && set -- $(cd $S/moves && ls *.json | sed 's/\.json$//')
mkdir -p $OUT/sheets $OUT/out $OUT/log

run() {  # run clips.py, keep the noise in a log
  log=$OUT/log/$mode.log
  if [ -n "$PYTHON" ]; then "$PYTHON" $S/clips.py $OUT "$@" >$log 2>&1 || { tail -20 $log; return 1; }
  else "$B" -b --factory-startup --python-exit-code 1 -P $S/clips.py -- $OUT "$@" >$log 2>&1 || { tail -20 $log; return 1; }; fi
}

fail=0
for s in "$@"; do
  if [ "$mode" != publish ] && [ ! -f $S/moves/$s.json ]; then echo "$s: no $S/moves/$s.json"; fail=1; continue; fi
  case $mode in
    check) if run $s --check; then grep '^CHECK' $OUT/log/$mode.log; else fail=1; fi ;;
    sheet) if run $s --sheet --size 360 --samples 6; then
             ffmpeg -v error -y -i $OUT/$s/s_%d.png -vf tile=3x2 -frames:v 1 $OUT/sheets/$s.png; echo "$OUT/sheets/$s.png"
           else fail=1; fi ;;
    render)
      # drop old frames if the move or the rig changed since they were drawn
      if [ -f $OUT/$s/f_0000.png ]; then
        for src in $S/moves/$s.json $S/rig.py $S/figure.py $S/human.py $S/stage.py $S/clips.py; do
          [ $src -nt $OUT/$s/f_0000.png ] && rm -f $OUT/$s/f_*.png
        done
      fi
      if run $s; then
        ffmpeg -v error -y -framerate 24 -i $OUT/$s/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 23 -movflags +faststart $OUT/out/$s.mp4
        if command -v cwebp >/dev/null; then cwebp -quiet -q 80 $OUT/$s/f_0000.png -o $OUT/out/$s.webp
        else ffmpeg -v error -y -i $OUT/$s/f_0000.png -c:v libwebp -quality 80 $OUT/out/$s.webp; fi
        echo "$OUT/out/$s.mp4"
      else fail=1; fi ;;
    publish) cp $OUT/out/$s.mp4 $OUT/out/$s.webp public/videos/ && echo "public/videos/$s.mp4" || fail=1 ;;
    *) echo "unknown mode $mode"; exit 1 ;;
  esac
done
exit $fail
