#!/bin/sh
# Outfit-variant renders from existing fits: no SAM, no fit. paint --tag, Cycles final, side by side + 3x loop.
# usage: script/seven/style.sh [clip ...]     (default: every clip with fit/qa.json and fit/verts.npy)
# Env: OUTFIT (default script/seven/outfit_style.json), TAG (style), YIELD=1 (wait while a base fit runs), PY, BL, SAMPLES
# Outputs: tmp/seven/<clip>/final_<TAG>/ frames, tmp/seven/qa/<clip>_<TAG>.{mp4,png}, tmp/seven/qa/<clip>_<TAG>_loop.mp4
cd "$(dirname "$0")/../.." || exit 1
CAT=seven-minute-workout-excercise-catalog/cropped
PY=${PY:-tmp/sam3d/sam-3d-body/.venv/bin/python}; BL=${BL:-/Applications/Blender.app/Contents/MacOS/Blender}
OUTFIT=${OUTFIT:-script/seven/outfit_style.json}; TAG=${TAG:-style}
names=${*:-$(for q in tmp/seven/*/fit/qa.json; do c=$(basename "$(dirname "$(dirname "$q")")"); [ -f tmp/seven/$c/fit/verts.npy ] && echo $c; done)}
for n in $names; do
  d=tmp/seven/$n; out=$d/final_$TAG
  [ -f $out/done ] && continue
  [ -f $d/fit/verts.npy ] || { echo "$n: no fit yet"; continue; }
  while [ -n "$YIELD" ] && pgrep -f "script/seven/fit.py" > /dev/null; do sleep 60; done   # base batch first
  echo "== $n $TAG $(date +%H:%M)"
  $PY script/seven/paint.py $d/fit --outfit $OUTFIT --tag $TAG > $d/paint_$TAG.log 2>&1 || { echo "paint failed"; continue; }
  rm -rf $out; mkdir -p $out
  $BL -b -P script/seven/render.py -- $d/fit $out --final --samples ${SAMPLES:-24} --outfit $OUTFIT --tag $TAG > $d/final_$TAG.log 2>&1 || { echo "render failed"; continue; }
  st=$($PY -c "import json; print(json.load(open('$d/fit/cam.json')).get('start', 0))")
  script/seven/compare.sh $CAT/$n.mov $out tmp/seven/qa/${n}_$TAG $st > /dev/null
  ffmpeg -v error -y -stream_loop 2 -framerate 60 -i $out/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 tmp/seven/qa/${n}_${TAG}_loop.mp4
  touch $out/done
done
