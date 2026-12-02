#!/bin/sh
# Escalante (always-on M1, 8 GB) runs the post-SAM stages of the Seven batch: fit, paint, QA render.
# SAM stays on this Mac: its weights are HF-gated and no token or credential is copied to Escalante.
# usage: script/seven/escalante.sh setup     Blender 4.4.3 + py3.12 venv (torch, pymomentum-cpu, mhr) under ~/seven-render
#        script/seven/escalante.sh push      code, cropped clips, sam.npz + cached stage 1 for every clip that has them
#        script/seven/escalante.sh start [i/n]   nohup nice batch (POST_ONLY, SHARD default 0/1), log ~/seven-render/batch.log
#        script/seven/escalante.sh pull      QA outputs and fit results back into tmp/seven (vertex caches stay there)
#        script/seven/escalante.sh sync      push + pull (run periodically, e.g. `while :; do ... sync; sleep 900; done`)
#        script/seven/escalante.sh style clip...  |  style-queue  |  style-stop     (outfit_style.json variant renders)
#        script/seven/escalante.sh status | stop
set -e
cd "$(dirname "$0")/../.."
H=escalante@escalante.tailabd61f.ts.net; O="-o HostKeyAlias=192.168.11.2 -o ConnectTimeout=30 -o ServerAliveInterval=15 -o ServerAliveCountMax=8 -o ControlMaster=auto -o ControlPath=$HOME/.ssh/cm-seven-%r@%h -o ControlPersist=15m"; R=seven-render   # one reused connection
SSH="ssh $O $H"; RSYNC="rsync -az --partial --timeout=120 -e"; E="ssh $O"   # the tailnet link drops now and then: resume
case "$1" in
setup)
  $SSH "set -e; mkdir -p $R/tmp/seven/qa $R/seven-minute-workout-excercise-catalog/cropped ~/Applications
    if [ ! -d ~/Applications/Blender.app ]; then
      curl -sL -o /tmp/blender.dmg https://download.blender.org/release/Blender4.4/blender-4.4.3-macos-arm64.dmg
      hdiutil attach -nobrowse -quiet /tmp/blender.dmg -mountpoint /tmp/blmount
      cp -R /tmp/blmount/Blender.app ~/Applications/; hdiutil detach -quiet /tmp/blmount; rm /tmp/blender.dmg
    fi
    cd $R; [ -x venv/bin/python ] || { /opt/homebrew/bin/uv venv -q --python 3.12 venv
      /opt/homebrew/bin/uv pip install -q -p venv/bin/python torch numpy scipy opencv-python-headless pymomentum-cpu mhr; }"
  SP=$(tmp/sam3d/sam-3d-body/.venv/bin/python -c 'import site; print(site.getsitepackages()[0])')
  RSP=$($SSH "$R/venv/bin/python -c 'import site; print(site.getsitepackages()[0])'")
  $RSYNC "$E" "$SP/assets/" "$H:$RSP/assets/"                   # public MHR rig assets (Apache-2.0), not the SAM weights
  $SSH "cd $R && venv/bin/python -c 'import torch; from mhr.mhr import MHR; MHR.from_files(device=torch.device(\"cpu\"), lod=1); print(\"mhr ok\")'
        ~/Applications/Blender.app/Contents/MacOS/Blender -b --version | head -1" ;;
push)
  $RSYNC "$E" --delete script/seven/ "$H:$R/script/seven/"
  $RSYNC "$E" seven-minute-workout-excercise-catalog/cropped/ "$H:$R/seven-minute-workout-excercise-catalog/cropped/"
  $RSYNC "$E" --include='*/' --include='sam.npz' --include='fit/' --include='fit/stage1.npz' --exclude='*' \
    tmp/seven/ "$H:$R/tmp/seven/"
  for m in tmp/seven/*/fit/.here; do [ -f "$m" ] || continue; c=$(basename "$(dirname "$(dirname "$m")")")   # fitted here:
    $RSYNC "$E" --exclude='verts*' --exclude='*.pc2' tmp/seven/$c/fit/ "$H:$R/tmp/seven/$c/fit/"               # style needs it
    [ -f tmp/seven/qa/$c.mp4 ] && $RSYNC "$E" tmp/seven/qa/$c.mp4 "$H:$R/tmp/seven/qa/"; done ;;
start)  # loops, in order: male base (new sam.npz since last pass), then the female base set; clips finished on this Mac skipped
  TODO=$(ls seven-minute-workout-excercise-catalog/cropped | grep '\.mov$' | sed 's/\.mov$//' | while read c; do
         [ -f tmp/seven/$c/fit/qa.json ] || echo $c; done | tr '\n' ' ')
  ENV="POST_ONLY=1 SHARD=${2:-0/1} FIT_ARGS=--reuse-stage1 PY=venv/bin/python BL=\$HOME/Applications/Blender.app/Contents/MacOS/Blender"
  $SSH "cd $R && nohup nice -n 10 sh -c 'while :; do env $ENV script/seven/batch.sh $TODO; env FIGURE=female $ENV script/seven/batch.sh;
        sleep 600; done' >> batch.log 2>&1 < /dev/null &
        echo started" ;;
pull)   # clips fitted on this Mac (fit/.here) keep their own fit; the ranked QA sheet is rebuilt here over all clips
  KEEP=$(for v in tmp/seven/*/fit/.here; do [ -f "$v" ] && echo "--exclude=/$(basename "$(dirname "$(dirname "$v")")")/fit/"; done)
  $RSYNC "$E" $KEEP --exclude='verts.npy' --exclude='verts.pc2' --exclude='ren*/' --exclude='final*/' --exclude='sam.npz' \
    --exclude='scene.blend' --exclude='summary.tsv' --exclude='index.png' "$H:$R/tmp/seven/" tmp/seven/
  tmp/sam3d/sam-3d-body/.venv/bin/python script/seven/qa_sheet.py | head -1 ;;
style)  # outfit variant now for the given clips (their fits, incl. vertex caches made on this Mac, are copied up first)
  shift; for c in "$@"; do $RSYNC "$E" tmp/seven/$c/fit/ "$H:$R/tmp/seven/$c/fit/"; done
  $SSH "cd $R && nohup nice -n 10 env PY=venv/bin/python BL=\$HOME/Applications/Blender.app/Contents/MacOS/Blender \
        script/seven/style.sh $* >> style.log 2>&1 < /dev/null & echo started" ;;
style-queue)  # lowest priority, yields while any base fit runs: app clips (both figures) first, then every other clip
  APP=$(grep -v '^#' script/seven/app_clips.txt | tr '\n' ' ')
  ENV="YIELD=1 PY=venv/bin/python BL=\$HOME/Applications/Blender.app/Contents/MacOS/Blender"
  $SSH "cd $R && nohup nice -n 19 sh -c 'while :; do env $ENV script/seven/style.sh $APP; env FIGURE=female $ENV script/seven/style.sh $APP;
        env $ENV script/seven/style.sh; env FIGURE=female $ENV script/seven/style.sh; sleep 900; done' >> style.log 2>&1 < /dev/null &
        echo queued" ;;
sync) "$0" push && "$0" pull ;;
status) $SSH "tail -5 $R/batch.log; tail -2 $R/style.log 2>/dev/null; find $R/tmp/seven -name qa.json | wc -l; pgrep -fl 'fit.py|Blender' | cut -c1-90" ;;
stop) $SSH "pkill -f 'while :; do env POST_ONLY'; pkill -f script/seven/batch.sh; pkill -f script/seven/fit.py; true" ;;
style-stop) $SSH "pkill -f 'while :; do env YIELD'; pkill -f script/seven/style.sh; true" ;;
*) sed -n '2,10p' "$0"; exit 1 ;;
esac
