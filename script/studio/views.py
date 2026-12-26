"""One move from four sides, so a fault hidden by the clip's own camera shows up before it ships.
usage: python views.py OUT SLUG [--at 0,0.2,0.35] [--size 360] [--views side,clip]
Set STUDIO_FIGURE=human and MPFB_DATA to see the figure that ships; without them it draws the plain one.
One row per view (side, above, feet end, the clip's camera), one column per moment of the loop -> OUT/SLUG_views.png"""
import bpy, sys, os, subprocess
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]; sys.argv = ["x"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips

def opt(k, d):
    if k not in argv: return d
    i = argv.index(k); v = argv[i + 1]; del argv[i:i + 2]; return v

at = [float(x) for x in opt("--at", "0,0.17,0.35,0.5,0.67,0.85").split(",")]; size = int(opt("--size", 360))
only = [v for v in opt("--views", "").split(",") if v]
out, slug = os.path.abspath(argv[0]), argv[1]; os.makedirs(out, exist_ok=True)
base = clips.load(slug)
rows = []
for name, az, el in (("side", 90, 3), ("above", 90, 86), ("feet", 0, 16), ("clip", base["az"], base["el"])):
    if only and name not in only: continue
    clip = clips.load(slug); rig, FIG = clips.build(clip); clip.update(az=az, el=el, sway=9 if name == "clip" else 0)
    shot = clips.scene(clip, rig, FIG, size, 4)
    for i, u in enumerate(at): shot(u, f"{out}/{slug}_{name}_{i}.png")
    row = f"{out}/{slug}_{name}.png"; rows.append(row)
    cmd = ["ffmpeg", "-v", "error", "-y"] + sum([["-i", f"{out}/{slug}_{name}_{i}.png"] for i in range(len(at))], [])
    subprocess.run(cmd + (["-filter_complex", f"hstack=inputs={len(at)}"] if len(at) > 1 else []) + ["-frames:v", "1", row], check=True)
sheet = f"{out}/{slug}_views.png"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", r] for r in rows], []) + [*(["-filter_complex", f"vstack=inputs={len(rows)}"] if len(rows) > 1 else []), "-frames:v", "1", sheet], check=True)
print("SHEET", sheet)
