# Studio clips (authored motion, no third-party footage)

Moves are data in `moves/<slug>.json`, run with `make.sh`. `GEMINI.md` has the file format and the prompts;
`TODO.md` lists the moves still to make.

The published clips use the lifelike figure (`human.py`). Set it when rendering, or you get the plain mannequin:
`export STUDIO_FIGURE=human MPFB_DATA=/path/to/mpfb2/src/mpfb/data` (a checkout of makehumancommunity/mpfb2).
It works for `make.sh` and for `triceps_dip.py`.

`triceps_dip.py` poses the repo's CC0 Quaternius body with two-bone IK (hands and heels pinned) and renders it on
the studio set. `figure.py` builds the look: calmer build, separate shirt, shorts, socks and sneakers, hair that
clears the ears. `stage.py` is the set, shared with `script/seven/render.py --studio`.

```sh
# python with the bpy package, or: Blender -b -P script/studio/triceps_dip.py -- <args>
python script/studio/triceps_dip.py tmp/studio/dip --check          # contact numbers over all 90 frames
python script/studio/triceps_dip.py tmp/studio/dip --still 54       # one frame
python script/studio/triceps_dip.py tmp/studio/dip                  # 90 frames, 3 s loop at 30 fps
ffmpeg -framerate 30 -i tmp/studio/dip/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 23 -movflags +faststart public/videos/tricep_dip.mp4
```
