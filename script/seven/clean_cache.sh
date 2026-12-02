#!/bin/sh
# Free disk without breaking pending work: deletes only what can be rebuilt or is already encoded into an mp4.
# usage: script/seven/clean_cache.sh [--apply]      (default: dry run, prints what would go and how much)
#   - fit*/verts.npy and any *.pc2 render cache, when fit*/fit.npz exists (script/seven/verts.py rebuilds it)
#   - ren*/ QA frames, when tmp/seven/qa/<clip>[_female].mp4 exists
#   - final_<tag>*/ frames and scene.blend, when the dir has its done marker (the mp4s live in tmp/seven/qa)
#   - scene.blend files anywhere under tmp/seven
# Never: sam.npz, fit.npz/stage1.npz/qa.json/masks, mp4/png QA outputs, code; never a clip a running fit/render/verts uses.
cd "$(dirname "$0")/../.." || exit 1
BUSY=$(ps -axo command= | grep -E "fit.py|render.py|verts.py" | grep -v grep | grep -oE "tmp/seven/[^/ ]+" | sort -u | sed 's#tmp/seven/##')
TOTAL=0; LIST=""
add() { for p in "$@"; do [ -e "$p" ] || continue; k=$(du -sk "$p" | cut -f1); TOTAL=$((TOTAL + k)); LIST="$LIST $p"; done; }
for d in tmp/seven/*/; do
  c=$(basename "$d"); [ "$c" = qa ] && continue
  echo "$BUSY" | grep -qx "$c" && { echo "skip $c (in use)"; continue; }
  for f in ${d}fit ${d}fit_*; do
    [ -f $f/fit.npz ] || continue
    add $f/verts.npy $f/*.pc2
  done
  for r in ${d}ren ${d}ren_*; do
    [ -d $r ] || continue; fig=${r#${d}ren}
    [ -f tmp/seven/qa/$c$fig.mp4 ] && add $r
  done
  for o in ${d}final_*; do
    [ -d $o ] || continue
    [ -f $o/done ] && add $o/*.png $o/*.pc2 $o/scene.blend
  done
  add ${d}*/scene.blend
done
echo "$(echo $LIST | wc -w | tr -d ' ') paths, $((TOTAL / 1024)) MB"
[ -n "$VERBOSE" ] && du -sk $LIST 2>/dev/null | sort -rn | head -15
if [ "$1" = "--apply" ]; then rm -rf $LIST; echo "deleted"; fi
