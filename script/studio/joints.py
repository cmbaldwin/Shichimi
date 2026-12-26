"""Anatomy check over the authored moves: knees and elbows bent the wrong way, joint ranges, limbs folding mid-move.
usage: python joints.py [SLUG...]   (python with bpy; no arguments checks every move and lists what is flagged)
`turn` is how far a knee or elbow points from the body's neutral, in degrees; a flag is a lead to look at, not proof."""
import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]; sys.argv = ["x"]
import clips
from rig import Rig, sample
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=clips.GLB)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o.type == "MESH": bpy.data.objects.remove(o)
rig = Rig(arm)
Z = Vector((0, 0, 1)); deg = math.degrees
def rot(name): return (rig.MW @ rig.A.pose.bones[name].matrix).to_3x3().normalized() @ rig.REST[name].to_3x3().normalized().inverted()
def twist(u, apex, neutral0):
    "signed-free angle between where the joint points and where it would with no hip/shoulder rotation"
    n = Vector((0, 0, -1)).rotation_difference(u) @ neutral0
    a = apex - u * apex.dot(u); n = n - u * n.dot(u)
    return deg(a.angle(n)) if a.length > 1e-4 and n.length > 1e-4 else 0.0
def measure():
    m = {}
    Rp, Rc = rot("pelvis").inverted(), rot("spine_03").inverted()
    for s, k in (("_l", "L"), ("_r", "R")):
        hip, kn, an, ball = (rig.head_of(n + s) for n in ("thigh", "calf", "foot", "ball"))
        u = Rp @ (kn - hip).normalized(); flex = deg((kn - hip).angle(an - kn))
        apex = Rp @ (kn - (hip + an) / 2)
        m["leg" + k] = dict(knee=flex, turn=twist(u, apex, Vector((0, -1, 0))) if flex > 25 and u.angle(Z) > 0.6 else 0.0,
                            hip=deg(math.atan2(-u.y, -u.z)) if abs(u.x) < 0.75 else 0.0, ankle=deg((an - kn).angle(ball - an)))
        sh, el, wr = (rig.head_of(n + s) for n in ("upperarm", "lowerarm", "hand"))
        u = Rc @ (el - sh).normalized(); flex = deg((el - sh).angle(wr - el))
        apex = Rc @ (el - (sh + wr) / 2)
        mid = rig.head_of("middle_01" + s)
        m["arm" + k] = dict(elbow=flex, turn=twist(u, apex, Vector((0, 1, 0))) if flex > 30 and u.angle(Z) > 0.6 and u.angle(-Z) > 0.05 else 0.0,
                            back=deg(math.atan2(u.y, -u.z)) if -u.z > 0.25 else 0.0, wrist=deg((wr - el).angle(mid - wr)))
    return m
rest_ankle = None
rig.pose(sample(clips.load("jumping_jacks")["keys"], 0.0))
out = {}
slugs = argv or clips.MOVES
for slug in slugs:
    clip = clips.load(slug); keys = rig.measured(clip["keys"]); ts = [t for t, _ in keys] + [1.0]
    phases = sorted(set([i / 48 for i in range(48)] + ts[:-1]))
    frames = []
    for u in phases:
        rig.pose(sample(keys, u)); frames.append((u, measure()))
    at = dict(frames); at[1.0] = at[0.0]
    r = dict(knee_backward=0.0, elbow_backward=0.0, knee_max=0, elbow_max=0, hip_max=0, hip_min=0, ankle_max=0, ankle_min=180, wrist_max=0, shoulder_back=0, knee_fold=0, elbow_fold=0, turn_leg=0, turn_arm=0)
    for u, m in frames:
        for k, v in m.items():
            if k.startswith("leg"):
                r["turn_leg"] = max(r["turn_leg"], v["turn"])
                r["knee_max"] = max(r["knee_max"], v["knee"]); r["hip_max"] = max(r["hip_max"], v["hip"]); r["hip_min"] = min(r["hip_min"], v["hip"])
                r["ankle_max"] = max(r["ankle_max"], v["ankle"]); r["ankle_min"] = min(r["ankle_min"], v["ankle"])
            else:
                r["turn_arm"] = max(r["turn_arm"], v["turn"])
                r["elbow_max"] = max(r["elbow_max"], v["elbow"]); r["wrist_max"] = max(r["wrist_max"], v["wrist"]); r["shoulder_back"] = max(r["shoulder_back"], v["back"])
    r["knee_backward"] = sum(any(m[k]["turn"] > 95 for k in ("legL", "legR")) for _, m in frames) / len(frames)
    r["elbow_backward"] = sum(any(m[k]["turn"] > 120 for k in ("armL", "armR")) for _, m in frames) / len(frames)
    for a, b in zip(ts, ts[1:]):
        inner = [m for u, m in frames if a < u < b]
        for m in inner:
            for k in ("L", "R"):
                for part, joint, key in (("leg", "knee", "knee_fold"), ("arm", "elbow", "elbow_fold")):
                    r[key] = max(r[key], m[part + k][joint] - max(at[a][part + k][joint], at[b][part + k][joint]))
    out[slug] = {k: round(v, 2) for k, v in r.items()}
LIMITS = {"knee_backward": 0.1, "elbow_backward": 0.1, "knee_max": 150, "elbow_max": 155, "hip_max": 135,
          "ankle_min": -25, "ankle_max": 115, "wrist_max": 105, "knee_fold": 30, "elbow_fold": 30}   # a negative is a floor
if argv: print(json.dumps(out, indent=1))
else:
    for key, limit in LIMITS.items():
        hit = [slug for slug, r in out.items() if (r[key] < -limit if limit < 0 else r[key] > limit)]
        print(f"{key} ({len(hit)}): {' '.join(hit)}")
