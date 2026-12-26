"""Authored studio clips: our own motion (no third-party footage), one rig, automatic contact and clipping checks.
usage: python clips.py OUT SLUG...|all [--check] [--sheet] [--size 480] [--samples 4]   (moves are moves/<slug>.json)
  --check  contact numbers only    --sheet  six small frames per clip for review    default: all frames"""
import bpy, sys, os, math, json, tempfile, atexit
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import figure, stage
from rig import Rig, sample, anchored, leaves
GLB = os.path.join(HERE, "../../app/assets/models/mannequin.glb")
FPS = 24

def arms(flex, abd, elbow): return {"fk": (flex, abd, elbow)}
def foot(x, y, z=0.0, **kw): return dict({"at": (x, y, z)}, **kw)       # x is mirrored for the right side

def chair(y_near, y_far, H=0.45):
    """seat between y_near (the figure's side) and y_far, backrest on the far side. (centre, half) boxes."""
    s = 1 if y_far > y_near else -1; mid = (y_near + y_far) / 2; d = abs(y_far - y_near) / 2
    boxes = [((0, mid, H - 0.03), (0.24, d, 0.03))]
    for sx in (-1, 1):
        boxes.append(((sx * 0.205, y_near + s * 0.035, (H - 0.06) / 2), (0.022, 0.022, (H - 0.06) / 2)))
        boxes.append(((sx * 0.205, y_far - s * 0.035, (H + 0.42) / 2), (0.022, 0.022, (H + 0.42) / 2)))
    boxes.append(((0, y_far - s * 0.03, H + 0.30), (0.23, 0.018, 0.11)))
    return boxes

def load(slug):
    """read moves/<slug>.json (see gemini/README.md for the fields) and say plainly what is wrong with it."""
    def bad(why): raise SystemExit(f"{slug}.json: {why}")
    try: d = json.load(open(os.path.join(HERE, "moves", slug + ".json")))
    except (OSError, ValueError) as e: bad(str(e))
    tup = lambda v: tuple(tup(x) for x in v) if isinstance(v, list) else {k: tup(x) for k, x in v.items()} if isinstance(v, dict) else v
    keys = []
    for k in d.get("keys", []):
        p = tup(k); t = p.pop("t", None)
        for n in ("neck", "spine", "pitch", "yaw", "roll", "twist", "spin"): p.setdefault(n, 0)
        for limb in ("arm", "leg"):
            if not (limb in p or (limb + "L" in p and limb + "R" in p)): bad(f'key t={t} needs "{limb}", or both "{limb}L" and "{limb}R"')
        for n, spec in p.items():
            if not n.startswith(("arm", "leg")): continue
            if ("at" in spec) == ("fk" in spec): bad(f'key t={t} "{n}" needs exactly one of "at" or "fk"')
            if n.startswith("arm") and "at" in spec:
                for f, v in (("pole", (0.3, 1, 0.2)), ("fingers", (0, -1, 0)), ("back", (0, 0, 1)), ("lift", 0)): spec.setdefault(f, v)
        if "pel" not in p: bad(f'key t={t} needs "pel"')
        if "lag" in d: p["lag"] = d["lag"]                       # 0 = limbs move exactly together, for slow control work
        keys.append((t, p))
    ts = [t for t, _ in keys]
    if len(keys) < 2 or ts[0] != 0 or ts != sorted(set(ts)) or ts[-1] >= 1: bad('need two or more keys, "t" rising from 0 and staying below 1')
    shapes = [sorted(str(at) for at, _ in leaves(anchored(p))) for _, p in keys]
    for t, shape in zip(ts[1:], shapes[1:]):
        if shape != shapes[0]: bad(f"key t={t} does not have the same fields as the first key: {sorted(set(shape) ^ set(shapes[0]))}")
    clip = dict(tempo=d.get("tempo", 2.5), az=d.get("az", 45), el=d.get("el", 12), keys=keys, moving=d.get("moving", False))
    if "chair" in d: clip.update(boxes=chair(*d["chair"]), prop="chair")
    if "wall" in d: clip.update(boxes=[((0, d["wall"] + 0.03 * d.get("wall_side", 1), 0.8), (0.45, 0.03, 0.8))], prop="wall")
    return clip

MOVES = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, "moves")) if f.endswith(".json"))

_saved = {}          # the lifelike figure takes a while to make, so one process builds it once and reopens it per move

def reopen():
    bpy.ops.wm.open_mainfile(filepath=_saved["path"])
    get = lambda v: [bpy.data.objects[n] for n in v] if isinstance(v, list) else bpy.data.objects[v] if isinstance(v, str) else v
    return Rig(bpy.data.objects[_saved["arm"]]), {k: get(v) for k, v in _saved["fig"].items()}

def keep(A, FIG):
    path = os.path.join(tempfile.gettempdir(), f"studio-figure-{os.getpid()}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, compress=False)
    name = lambda v: [o.name for o in v] if isinstance(v, list) else v.name if isinstance(v, bpy.types.Object) else v
    _saved.update(path=path, arm=A.name, fig={k: name(v) for k, v in FIG.items()})
    atexit.register(lambda: os.path.exists(path) and os.remove(path))

def build(clip):
    rig, FIG = figured(clip)
    clip["keys"] = rig.measured(clip["keys"])
    return rig, FIG

def figured(clip):
    if _saved: return reopen()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lifelike = os.environ.get("STUDIO_FIGURE") == "human"
    if lifelike: import human; A, FIG = human.build(GLB)
    else: A, FIG = figure.build(GLB)
    for o in [FIG["skin"], FIG["shirt"], FIG["shorts"]]:                    # ease the creases at bending joints
        cs = o.modifiers.new("ease", "CORRECTIVE_SMOOTH"); cs.iterations = FIG.get("shirt_ease", 14) if o == FIG["shirt"] else 6; cs.factor = 0.5
        cs.use_pin_boundary = True
        if "cloth" in o.modifiers: o.modifiers.move(len(o.modifiers) - 1, 1)     # bend first, thicken after
    if lifelike: keep(A, FIG)
    return Rig(A), FIG

def mesh(FIG):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V, D = [], []
    for o in [FIG[n] for n in ("skin", "shirt", "shorts", "socks", "hair")] + FIG["shoes"]:
        ev = o.evaluated_get(dg); m = ev.to_mesh(); n = len(m.vertices)
        co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(ev.matrix_world, np.float32); V.append(co @ M[:3, :3].T + M[:3, 3])
        names = [g.name for g in o.vertex_groups]
        D += [("shoe:" if o.name.startswith("shoe") else "") + (names[max(v.groups, key=lambda g: g.weight if names[g.group] != "iron" else -1).group] if v.groups else "") for v in m.vertices]
        ev.to_mesh_clear()
    return np.concatenate(V), np.array(D)

def check(clip, rig, FIG, frames, samples=24):
    res = {"floor_cm": 0.0, "prop_cm": 0.0, "gap_cm": {}, "elbow": [999, 0], "knee": [999, 0]}
    phases = [(i / samples, False) for i in range(samples)] + [(t, True) for t, _ in clip["keys"]]
    for u, is_key in phases:
        out = rig.pose(sample(clip["keys"], u)); V, D = mesh(FIG)
        low = int(V[:, 2].argmin()); deep = float(-min(V[low, 2], 0)) * 100
        if deep > res["floor_cm"]:
            res["floor_cm"] = deep
            if deep > 1: res["floor_at"] = [str(D[low]), round(u, 2)]
        for c, h in clip.get("boxes", []):
            dep = np.min(np.array(h) - np.abs(V - np.array(c)), axis=1); j = int(dep.argmax())
            if dep[j] * 100 > res["prop_cm"]: res["prop_cm"] = float(dep[j]) * 100; res["prop_at"] = [str(D[j]), round(u, 2)]
        for limb, key in (("arm", "elbow"), ("leg", "knee")):
            for k in "LR":
                a = out[limb + k][key]; res[key] = [round(min(res[key][0], a)), round(max(res[key][1], a))]
                if out[limb + k]["miss"] > 0.03: res.setdefault("miss_cm", {})[limb + k] = max(res.get("miss_cm", {}).get(limb + k, 0), round(out[limb + k]["miss"] * 100))
        if not is_key or clip.get("moving"): continue
        key = next(p for t, p in clip["keys"] if t == u)          # contacts are judged on the key poses, not mid-step
        for k, sx, s in (("L", 1, "_l"), ("R", -1, "_r")):
            for limb in ("leg", "arm"):
                spec = key.get(limb + k, key.get(limb))
                if "at" not in spec: continue
                z = spec["at"][2]; surf = 0.45 if z > 0.3 and clip.get("prop") == "chair" else 0.0
                if abs(z - surf - (0.042 if limb == "arm" else 0.0)) > 0.02: continue      # in the air on purpose
                if limb == "leg": side = np.char.startswith(D, "shoe:") & np.char.endswith(D, s)
                else: side = (np.char.startswith(D, "hand") | np.char.startswith(D, "index") | np.char.startswith(D, "middle") | np.char.startswith(D, "thumb")) & np.char.endswith(D, s)
                gap = float(V[side][:, 2].min() - surf) * 100
                lo, hi = res["gap_cm"].get(limb + k, [99, -99]); res["gap_cm"][limb + k] = [round(min(lo, gap), 1), round(max(hi, gap), 1)]
    res["floor_cm"], res["prop_cm"] = round(res["floor_cm"], 2), round(res["prop_cm"], 2)
    return res

def scene(clip, rig, FIG, size, spp):
    sc = bpy.context.scene
    pts = []
    for i in range(8):
        rig.pose(sample(clip["keys"], i / 8)); V, _ = mesh(FIG); pts.append(V[::5])
    if clip.get("boxes"):
        wood, metal = stage.mat("seat", *stage.SEAT), stage.mat("legs", *stage.LEGS)
        for i, (c, h) in enumerate(clip["boxes"]):
            top = i in (0, len(clip["boxes"]) - 1)
            stage.box(c, h, 0.0, wood if top else metal, 0.015 if top else 0.008)
            pts.append(np.array([[c[0] + a * h[0], c[1] + b * h[1], c[2] + d * h[2]] for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]))
    P = np.concatenate(pts); centre = (P.min(0) + P.max(0)) / 2
    az, el = math.radians(clip["az"]), math.radians(clip.get("el", 12))
    reach = float(np.linalg.norm(P[:, :2] - centre[:2], axis=1).max())
    stage.build(az, centre=(float(centre[0]), float(centre[1])), mat_radius=reach * 0.9 + 0.08)
    cam = bpy.data.cameras.new("cam"); cam.lens = 62; co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    half = 18 / 62 / 1.14                                      # margin around the figure
    dist = 0.0
    for a in (az - math.radians(10), az, az + math.radians(10)):
        toward = np.array([math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)])
        right = np.array([math.cos(a), math.sin(a), 0]); up = np.cross(toward, right)
        q = P - centre
        dist = max(dist, float((q @ toward + np.maximum(np.abs(q @ right), np.abs(q @ up)) / half).max()))
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    if sys.platform == "darwin":                                # Apple GPU; falls back to the CPU if Metal is missing
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "METAL"; prefs.get_devices()
            for dev in prefs.devices: dev.use = True
            sc.cycles.device = "GPU"
        except (KeyError, TypeError): pass
    cy = sc.cycles; cy.max_bounces = 4; cy.diffuse_bounces = cy.glossy_bounces = cy.transmission_bounces = 2
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.cycles.samples = spp; sc.cycles.use_denoising = True
    if os.environ.get("STUDIO_FIGURE") == "human":              # skin and hair are costly: fewer bounces, quick denoise
        cy.max_bounces = 3; cy.diffuse_bounces = cy.glossy_bounces = 1
        cy.use_light_tree = False                               # four lights: not worth building one every frame
        cy.denoising_prefilter = "FAST"
        if hasattr(cy, "denoising_quality"): cy.denoising_quality = "FAST"
    sc.cycles.adaptive_threshold = 0.1; sc.render.use_persistent_data = True
    sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    def shot(u, path):
        rig.pose(sample(clip["keys"], u))
        a = az + math.radians(clip.get("sway", 9)) * math.sin(2 * math.pi * u); t = Vector(centre)
        co.location = t + Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el))) * dist
        co.rotation_euler = (t - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    return shot

if __name__ == "__main__":
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    out = os.path.abspath(argv[0]); size, spp = opt("--size", 480), opt("--samples", 4)
    flags = {"--size": 1, "--samples": 1, "--check": 0, "--sheet": 0}
    slugs = [a for i, a in enumerate(argv) if i and not a.startswith("--") and not flags.get(argv[i - 1], 0)]
    slugs = MOVES if slugs == ["all"] else slugs
    for slug in slugs:
        clip = load(slug); rig, FIG = build(clip); n = round(clip["tempo"] * FPS); d = f"{out}/{slug}"; os.makedirs(d, exist_ok=True)
        if "--check" in argv:
            print("CHECK", slug, json.dumps(check(clip, rig, FIG, n)), flush=True); continue
        shot = scene(clip, rig, FIG, size, spp)
        if "--sheet" in argv:
            for i in range(6): shot(i / 6, f"{d}/s_{i}.png")
        else:
            for f in range(n):
                if not os.path.exists(f"{d}/f_{f:04d}.png"): shot(f / n, f"{d}/f_{f:04d}.png")
        print("DONE", slug, n, flush=True)
