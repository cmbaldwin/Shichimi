#!/bin/sh
# Outfit-variant renders from existing fits: no SAM, no fit. paint --tag, Cycles final, side by side + 3x loop.
# usage: script/seven/style.sh [clip ...]     (default: app_clips.txt first, then every other fitted clip)
# Env: OUTFIT (default script/seven/outfit_style.json), TAG (style), FIGURE=female, YIELD=1 (wait while a base fit runs),
#      PY, BL, SAMPLES (16: same picture as 24 at PSNR 50 dB), RENDER_ARGS (e.g. --no-subsurf), KEEP_CACHE=1 (keep frames)
# Outputs: tmp/seven/<clip>/final_<TAG>[_female]/ frames, tmp/seven/qa/<clip>_<TAG>[_female].{mp4,png} and _loop.mp4
cd "$(dirname "$0")/../.." || exit 1
CAT=${CAT:-seven-minute-workout-excercise-catalog/cropped}   # CAT=own-footage for your own clips
PY=${PY:-tmp/sam3d/sam-3d-body/.venv/bin/python}; BL=${BL:-/Applications/Blender.app/Contents/MacOS/Blender}
TAG=${TAG:-style}; FIG=${FIGURE:+_$FIGURE}                                                       # FIGURE=female: fit_female/
OUTFIT=${OUTFIT:-script/seven/outfit_$TAG$FIG.json}; [ -f $OUTFIT ] || OUTFIT=script/seven/outfit_$TAG.json
APP=$(grep -v '^#' script/seven/app_clips.txt)                                                    # the app's exercises first
names=${*:-$( (echo "$APP"; ls $CAT | grep '\.mov$' | sed 's/\.mov$//') | awk '!seen[$0]++')}
for n in $names; do
  d=tmp/seven/$n; f=$d/fit$FIG; out=$d/final_$TAG$FIG
  [ -f $out/done ] && continue
  [ -f $f/fit.npz ] && [ -f $f/qa.json ] && [ -f tmp/seven/qa/$n$FIG.mp4 ] || continue           # base not finished yet
  while [ -n "$YIELD" ] && pgrep -f "script/seven/fit.py" > /dev/null; do sleep 60; done   # base batch first
  echo "== $n $TAG$FIG $(date +%H:%M)"
  $PY script/seven/paint.py $f --outfit $OUTFIT --tag $TAG > $d/paint_$TAG$FIG.log 2>&1 || { echo "paint failed"; continue; }
  rm -rf $out; mkdir -p $out
  [ -f $f/verts.npy ] || $PY script/seven/verts.py $f > /dev/null 2>&1                             # transient cache
  $BL -b -P script/seven/render.py -- $f $out --final --samples ${SAMPLES:-16} ${RENDER_ARGS---no-subsurf} --outfit $OUTFIT --tag $TAG > $d/final_$TAG$FIG.log 2>&1 || { echo "render failed"; continue; }
  st=$($PY -c "import json; print(json.load(open('$f/cam.json')).get('start', 0))")
  script/seven/compare.sh $CAT/$n.mov $out tmp/seven/qa/${n}_$TAG$FIG $st > /dev/null
  ffmpeg -v error -y -stream_loop 2 -framerate 60 -i $out/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 tmp/seven/qa/${n}_$TAG${FIG}_loop.mp4
  [ -f tmp/seven/qa/${n}_$TAG${FIG}_loop.mp4 ] || { echo "encode failed"; continue; }
  touch $out/done
  [ -n "$KEEP_CACHE" ] || { find $out -type f ! -name done -delete; rm -f $f/verts.npy; }         # disk: keep the mp4s only
done
