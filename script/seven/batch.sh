#!/bin/sh
# Batch: cropped Seven clip -> SAM 3D Body -> fit -> paint -> render -> QA sheet + side-by-side mp4. Resumable (each stage
# is skipped when its output exists; delete it to redo). Shard across machines with SHARD=i/n (0-based).
# usage: script/seven/batch.sh [clip-name ...]          (default: every clip in the catalog)
#        SAM_ONLY=1 script/seven/batch.sh               (this Mac: SAM only, the HF-gated weights live here)
#        POST_ONLY=1 SHARD=0/1 script/seven/batch.sh    (Escalante: fit/paint/render for clips that have sam.npz)
# Env: PY (python with torch+mhr), BL (Blender binary), FIT_ARGS (e.g. --reuse-stage1), KEEP_CACHE=1 (keep frames and
#      verts.npy; by default they go once the QA mp4 exists, verts.py rebuilds them), FIGURE=female (fit_female/,
#      ren_female/, qa/<clip>_female: the same motion re-posed on identity_female.npz). See script/seven/README.md.
# Outputs: tmp/seven/<name>/{sam.npz,fit/,ren/,*.log}, QA in tmp/seven/qa/<name>.{png,mp4} + summary.tsv/index.png
cd "$(dirname "$0")/../.." || exit 1
CAT=${CAT:-seven-minute-workout-excercise-catalog/cropped}   # CAT=own-footage for your own clips
PY=${PY:-tmp/sam3d/sam-3d-body/.venv/bin/python}
BL=${BL:-/Applications/Blender.app/Contents/MacOS/Blender}
FIG=${FIGURE:+_$FIGURE}                    # FIGURE=female: same motion on script/seven/identity_female.npz, separate outputs
[ -n "$FIGURE" ] && FIT_ARGS="$FIT_ARGS --identity script/seven/identity_$FIGURE.npz"
OUT=script/seven/outfit$FIG.json; [ -f $OUT ] || OUT=script/seven/outfit.json   # outfit_female.json adds a ponytail
mkdir -p tmp/seven/qa
names=${*:-$(ls $CAT | grep '\.mov$' | sed 's/\.mov$//')}
i=0; idx=${SHARD%/*}; cnt=${SHARD#*/}
for n in $names; do
  if [ -n "$SHARD" ] && [ $((i % cnt)) -ne "$idx" ]; then i=$((i + 1)); continue; fi
  i=$((i + 1)); d=tmp/seven/$n; mkdir -p $d
  if [ -n "$POST_ONLY" ] && [ ! -f $d/sam.npz ]; then continue; fi
  if [ -n "$SAM_ONLY" ] && [ -f $d/sam.npz ]; then continue; fi
  echo "== $n $(date +%H:%M)"
  [ -f $d/sam.npz ] || PYTORCH_ENABLE_MPS_FALLBACK=1 PYTHONPATH=tmp/sam3d/sam-3d-body $PY script/seven/sam_extract.py $CAT/$n.mov $d/sam.npz > $d/sam.log 2>&1 || { echo "sam failed"; continue; }
  [ -n "$SAM_ONLY" ] && continue
  f=$d/fit$FIG; mkdir -p $f
  [ -z "$FIG" ] || [ -f $f/stage1.npz ] || [ ! -f $d/fit/stage1.npz ] || cp $d/fit/stage1.npz $f/   # start from the male stage 1
  [ -f $f/fit.npz ] && [ -f $f/qa.json ] || $PY -u script/seven/fit.py $CAT/$n.mov $d/sam.npz $f $FIT_ARGS > $d/fit$FIG.log 2>&1 || { echo "fit failed"; continue; }
  [ -f $f/masks.npy ] || $PY script/seven/paint.py $f --outfit $OUT > $d/paint$FIG.log 2>&1 || { echo "paint failed"; continue; }
  if [ ! -f tmp/seven/qa/$n$FIG.mp4 ]; then                      # QA render (vertex cache rebuilt from fit.npz if needed)
    [ -f $f/verts.npy ] || $PY script/seven/verts.py $f > /dev/null 2>&1
    rm -rf $d/ren$FIG; mkdir -p $d/ren$FIG
    $BL -b -P script/seven/render.py -- $f $d/ren$FIG --outfit $OUT > $d/render$FIG.log 2>&1 || { echo "render failed"; continue; }
    st=$($PY -c "import json; print(json.load(open('$f/cam.json')).get('start', 0))")
    script/seven/compare.sh $CAT/$n.mov $d/ren$FIG tmp/seven/qa/$n$FIG $st > /dev/null && grep -E "^contact|lowest|^qa" $d/fit$FIG.log | sed "s/^/   /"
    [ -n "$KEEP_CACHE" ] || rm -rf $d/ren$FIG $f/verts.npy         # disk: frames are in the QA mp4, verts rebuild from fit.npz
  fi
  $PY script/seven/qa_sheet.py > /dev/null 2>&1   # ranked QA after every clip: tmp/seven/qa/summary.tsv + index.png
done
