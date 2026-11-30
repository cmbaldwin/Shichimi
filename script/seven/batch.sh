#!/bin/sh
# Batch: cropped Seven clip -> SAM 3D Body -> fit -> paint -> render -> QA sheet + side-by-side mp4. Resumable (each stage
# is skipped when its output exists; delete it to redo). Shard across machines with SHARD=i/n (0-based).
# usage: script/seven/batch.sh [clip-name ...]          (default: every clip in the catalog)
#        SAM_ONLY=1 script/seven/batch.sh               (this Mac: SAM only, the HF-gated weights live here)
#        POST_ONLY=1 SHARD=0/1 script/seven/batch.sh    (Escalante: fit/paint/render for clips that have sam.npz)
# Env: PY (python with torch+mhr), BL (Blender binary), FIT_ARGS (e.g. --reuse-stage1). See script/seven/README.md.
# Outputs: tmp/seven/<name>/{sam.npz,fit/,ren/,*.log}, QA in tmp/seven/qa/<name>.{png,mp4} + summary.tsv/index.png
cd "$(dirname "$0")/../.." || exit 1
CAT=seven-minute-workout-excercise-catalog/cropped
PY=${PY:-tmp/sam3d/sam-3d-body/.venv/bin/python}
BL=${BL:-/Applications/Blender.app/Contents/MacOS/Blender}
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
  [ -f $d/fit/verts.npy ] || $PY -u script/seven/fit.py $CAT/$n.mov $d/sam.npz $d/fit $FIT_ARGS > $d/fit.log 2>&1 || { echo "fit failed"; continue; }
  [ -f $d/fit/masks.npy ] || $PY script/seven/paint.py $d/fit > $d/paint.log 2>&1 || { echo "paint failed"; continue; }
  mkdir -p $d/ren; [ -f $d/ren/f_0001.png ] || $BL -b -P script/seven/render.py -- $d/fit $d/ren > $d/render.log 2>&1 || { echo "render failed"; continue; }
  st=$($PY -c "import json; print(json.load(open('$d/fit/cam.json')).get('start', 0))")
  script/seven/compare.sh $CAT/$n.mov $d/ren tmp/seven/qa/$n $st > /dev/null && grep -E "^contact|lowest|^qa" $d/fit.log | sed "s/^/   /"
  $PY script/seven/qa_sheet.py > /dev/null 2>&1   # ranked QA after every clip: tmp/seven/qa/summary.tsv + index.png
done
