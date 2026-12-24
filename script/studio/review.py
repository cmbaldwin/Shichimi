"""Check several moves in one Blender session and draw one sheet: a row per move, four moments of the loop.
   python script/studio/review.py OUT SLUG... [--az-add 0]"""
import bpy, sys, os, json, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
import clips
from rig import sample

out = os.path.abspath(argv[0]); slugs = [a for a in argv[1:] if not a.startswith("--")]
os.makedirs(out, exist_ok=True)
rig, FIG = clips.build(None); keep = set(o.name for o in bpy.data.objects)
rows = []
for slug in slugs:
    for o in list(bpy.data.objects):
        if o.name not in keep: bpy.data.objects.remove(o)
    try:
        clip = clips.load(slug)
        res = clips.check(clip, rig, FIG, 0, samples=10)
        print("CHECK", slug, json.dumps(res), flush=True)
        shot = clips.scene(clip, rig, FIG, 240, 3)
        for i, u in enumerate((0.0, 0.24, 0.45, 0.74)): shot(u, f"{out}/{slug}_{i}.png")
    except (Exception, SystemExit) as e:
        print("FAIL", slug, repr(e), flush=True); continue
    row = f"{out}/{slug}_row.png"
    label = f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text={slug}:x=6:y=4:fontsize=17:fontcolor=white" \
        if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") else "null"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", f"{out}/{slug}_{i}.png"] for i in range(4)], []) +
                   ["-filter_complex", f"hstack=inputs=4,{label}", "-frames:v", "1", row], check=True)
    rows.append(row)
if rows:
    n = len(rows)
    cmd = ["ffmpeg", "-v", "error", "-y"] + sum([["-i", r] for r in rows], [])
    cmd += (["-filter_complex", f"vstack=inputs={n}"] if n > 1 else []) + ["-frames:v", "1", f"{out}/sheet.png"]
    subprocess.run(cmd, check=True); print("SHEET", f"{out}/sheet.png")
