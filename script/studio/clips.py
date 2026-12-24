"""Authored studio clips: our own motion (no third-party footage), one rig, automatic contact and clipping checks.
usage: python clips.py OUT SLUG... [--check] [--sheet] [--size 480] [--samples 10]
  --check  contact numbers only    --sheet  six small frames per clip for review    default: all frames"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import figure, stage
from rig import Rig, sample, rx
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

def squat():
    feet = foot(0.17, 0.04, turn=12, pole=(0.28, -1, 0.1))
    top = {"pel": (0, 0.043, 0.945), "pitch": 3, "neck": 0, "spine": 0, "arm": arms(8, 9, 12), "leg": feet}
    low = {"pel": (0, 0.30, 0.52), "pitch": 40, "neck": -28, "spine": -4, "arm": arms(92, 6, 6), "leg": feet}
    return dict(tempo=3.0, az=52, keys=[(0, top), (0.42, low), (0.55, low), (0.95, top)])

def jumping_jacks():
    def p(x, z, fz, a, lift=0):
        return {"pel": (0, 0.043, z), "pitch": 2, "neck": 0, "arm": arms(0, a, 4 + 4 * (a < 60)), "leg": foot(x, 0.05, fz, turn=8, lift=lift)}
    closed, air, wide = p(0.09, 0.915, 0.0, 9), p(0.22, 0.985, 0.07, 90), p(0.36, 0.87, 0.0, 168)
    return dict(tempo=1.25, az=12, keys=[(0, closed), (0.25, air), (0.5, wide), (0.75, air)], moving=True)

def push_up():
    pitch_f, contact = 62, Vector((0, 0.70, 0.0))
    an = contact - rx(pitch_f) @ Vector((0, -0.148, -0.111))
    def p(alpha):
        a = math.radians(alpha); hip = an + Vector((0, -math.cos(a), math.sin(a))) * 0.884
        pitch = 90 - alpha; pel = hip - rx(pitch) @ Vector((0, -0.007, 0.022))
        return {"pel": (0, pel.y, pel.z), "pitch": pitch, "neck": -18, "spine": 0,
                "arm": {"at": (0.27, -0.69, 0.042), "pole": (0.75, 1, 0.25), "fingers": (0.1, -1, 0)},
                "leg": {"at": (0.10, contact.y, 0.0), "kind": "toe", "pitch": pitch_f, "pole": (0, 0, -1)}}
    return dict(tempo=2.6, az=68, el=14, keys=[(0, p(14.5)), (0.45, p(3.0)), (0.55, p(3.0)), (0.95, p(14.5))])

def glute_bridge():
    S = Vector((0, 0.45, 0.145))
    def p(beta):
        pitch = -90 - beta; pel = S - rx(pitch) @ Vector((0, 0.022, 0.507))
        return {"pel": (0, pel.y, pel.z), "pitch": pitch, "neck": 6 + beta, "spine": 0,
                "arm": {"at": (0.30, -0.02, 0.042), "pole": (1, 0, 0.25), "fingers": (0, -1, 0)},
                "leg": {"at": (0.12, -0.46, 0.0), "pole": (0.05, -0.2, 1)}}
    return dict(tempo=3.4, az=66, el=16, keys=[(0, p(0)), (0.40, p(27)), (0.62, p(27)), (0.95, p(0))])

def step_up():
    H = 0.45; up = lambda **kw: foot(0.11, -0.33, H, **kw); down = lambda **kw: foot(0.11, 0.07, 0.0, **kw)
    over = foot(0.11, -0.05, H + 0.13)
    def p(y, z, pitch, L, R, a=(8, 9, 22), b=(8, 9, 22)):
        return {"pel": (0, y, z), "pitch": pitch, "neck": -pitch * 0.4, "armL": arms(*a), "armR": arms(*b), "legL": L, "legR": R}
    stand = p(0.07, 0.93, 3, down(), down())
    keys = [(0, stand),
            (0.09, p(0.06, 0.93, 8, down(), over, a=(30, 9, 45))),
            (0.18, p(-0.02, 0.92, 16, down(), up(), a=(30, 9, 45))),
            (0.29, p(-0.20, 1.10, 22, down(kind="toe", pitch=35), up(), a=(25, 9, 45))),
            (0.37, p(-0.26, 1.27, 14, over, up())),
            (0.47, p(-0.33, H + 0.935, 3, up(), up())),
            (0.55, p(-0.33, H + 0.935, 3, up(), up())),
            (0.63, p(-0.27, 1.27, 10, foot(0.11, 0.04, H + 0.13), up(), b=(30, 9, 45))),
            (0.73, p(-0.17, 1.08, 18, down(kind="toe", pitch=30), up(), b=(30, 9, 45))),
            (0.83, p(-0.02, 0.93, 14, down(), over)),
            (0.91, stand)]
    # the left foot's contact point for "toe" sits ahead of the ankle, so shift it to keep the foot where it stood
    for i in (3, 8): keys[i][1]["legL"]["at"] = (0.11, 0.07 - 0.148, 0.0)
    return dict(tempo=5.4, az=62, keys=keys, boxes=chair(-0.20, -0.62), prop="chair")

CLIPS = {f.__name__: f for f in (squat, jumping_jacks, push_up, glute_bridge, step_up)}

def build(clip):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    A, FIG = figure.build(GLB)
    for o in [FIG["skin"], FIG["shirt"], FIG["shorts"]]:                    # ease the creases at bending joints
        cs = o.modifiers.new("ease", "CORRECTIVE_SMOOTH"); cs.iterations = 14 if o == FIG["shirt"] else 6; cs.factor = 0.5
        cs.use_pin_boundary = True
        if "cloth" in o.modifiers: o.modifiers.move(len(o.modifiers) - 1, 1)     # bend first, thicken after
    return Rig(A), FIG

def mesh(FIG):
    dg = bpy.context.evaluated_depsgraph_get(); V, D = [], []
    for o in [FIG[n] for n in ("skin", "shirt", "shorts", "socks", "hair")] + FIG["shoes"]:
        ev = o.evaluated_get(dg); m = ev.to_mesh(); n = len(m.vertices)
        co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(ev.matrix_world, np.float32); V.append(co @ M[:3, :3].T + M[:3, 3])
        names = [g.name for g in o.vertex_groups]
        D += [("shoe:" if o.name.startswith("shoe") else "") + (names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "") for v in m.vertices]
        ev.to_mesh_clear()
    return np.concatenate(V), np.array(D)

def check(clip, rig, FIG, frames, samples=24):
    res = {"floor_cm": 0.0, "prop_cm": 0.0, "gap_cm": {}, "elbow": [999, 0], "knee": [999, 0]}
    phases = [(i / samples, False) for i in range(samples)] + [(t, True) for t, _ in clip["keys"]]
    for u, is_key in phases:
        out = rig.pose(sample(clip["keys"], u)); V, D = mesh(FIG)
        res["floor_cm"] = max(res["floor_cm"], float(-min(V[:, 2].min(), 0)) * 100)
        for c, h in clip.get("boxes", []):
            dep = np.min(np.array(h) - np.abs(V - np.array(c)), axis=1); j = int(dep.argmax())
            if dep[j] * 100 > res["prop_cm"]: res["prop_cm"] = float(dep[j]) * 100; res["prop_at"] = [str(D[j]), round(u, 2)]
        for limb, key in (("arm", "elbow"), ("leg", "knee")):
            for k in "LR":
                a = out[limb + k][key]; res[key] = [round(min(res[key][0], a)), round(max(res[key][1], a))]
        if not is_key or clip.get("moving"): continue
        key = next(p for t, p in clip["keys"] if t == u)          # contacts are judged on the key poses, not mid-step
        for k, sx, s in (("L", 1, "_l"), ("R", -1, "_r")):
            for limb in ("leg", "arm"):
                spec = key.get(limb + k, key.get(limb))
                if "at" not in spec: continue
                z = spec["at"][2]; surf = 0.45 if z > 0.3 else 0.0
                if abs(z - surf - (0.042 if limb == "arm" else 0.0)) > 0.02: continue      # in the air on purpose
                if limb == "leg": side = np.char.startswith(D, "shoe:") & ((V[:, 0] > 0) == (sx > 0))
                else: side = (np.char.startswith(D, "hand") | np.char.startswith(D, "index") | np.char.startswith(D, "middle") | np.char.startswith(D, "thumb")) & np.char.endswith(D, s)
                gap = float(V[side][:, 2].min() - surf) * 100
                lo, hi = res["gap_cm"].get(limb + k, [99, -99]); res["gap_cm"][limb + k] = [round(min(lo, gap), 1), round(max(hi, gap), 1)]
    res["floor_cm"], res["prop_cm"] = round(res["floor_cm"], 2), round(res["prop_cm"], 2)
    return res

def scene(clip, rig, FIG, size, spp):
    sc = bpy.context.scene
    pts = []
    for i in range(8):
        rig.pose(sample(clip["keys"], i / 8)); V, _ = mesh(FIG); pts.append(V[::37])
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
    half = 18 / 62 / 1.08                                      # margin around the figure
    dist = 0.0
    for a in (az - math.radians(10), az, az + math.radians(10)):
        toward = np.array([math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)])
        right = np.array([math.cos(a), math.sin(a), 0]); up = np.cross(toward, right)
        q = P - centre
        dist = max(dist, float((q @ toward + np.maximum(np.abs(q @ right), np.abs(q @ up)) / half).max()))
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = spp; sc.cycles.use_denoising = True
    sc.cycles.adaptive_threshold = 0.04; sc.render.use_persistent_data = True
    sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    def shot(u, path):
        rig.pose(sample(clip["keys"], u))
        a = az + math.radians(9) * math.sin(2 * math.pi * u); t = Vector(centre)
        co.location = t + Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el))) * dist
        co.rotation_euler = (t - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    return shot

if __name__ == "__main__":
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    out = os.path.abspath(argv[0]); size, spp = opt("--size", 480), opt("--samples", 10)
    for slug in [a for a in argv[1:] if a in CLIPS]:
        clip = CLIPS[slug](); rig, FIG = build(clip); n = round(clip["tempo"] * FPS); d = f"{out}/{slug}"; os.makedirs(d, exist_ok=True)
        if "--check" in argv:
            print("CHECK", slug, json.dumps(check(clip, rig, FIG, n)), flush=True); continue
        shot = scene(clip, rig, FIG, size, spp)
        if "--sheet" in argv:
            for i in range(6): shot(i / 6, f"{d}/s_{i}.png")
        else:
            for f in range(n):
                if not os.path.exists(f"{d}/f_{f:04d}.png"): shot(f / n, f"{d}/f_{f:04d}.png")
        print("DONE", slug, n, flush=True)
