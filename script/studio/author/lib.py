"""Helpers for writing moves/<slug>.json from a few lines of Python. Run a group file with a python that has bpy:
   python script/studio/author/g01.py
The JSON files are the source of truth once written; edit them or the group file, whichever is easier."""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE); sys.path.insert(0, STUDIO)
import bpy, figure, clips
from mathutils import Vector, Matrix
from rig import Rig, anchored, rx, ry, rz

bpy.ops.wm.read_factory_settings(use_empty=True)
_A, _ = figure.build(clips.GLB); RIG = Rig(_A)
for o in bpy.data.objects:
    for m in getattr(o, "modifiers", []): m.show_viewport = False

LIMBS = ("armL", "armR", "legL", "legR")

# ---------- pose pieces ----------
def fk(a, b, c): return {"fk": (a, b, c)}                                   # arm: flex, abduct, elbow. leg: flex, abduct, knee
def foot(x=0.12, y=0.04, z=0.0, **kw): return dict({"at": (x, y, z)}, **kw)
def toe(x=0.12, y=0.04, z=0.0, pitch=35, **kw):                             # heel up, ball of the foot where the flat foot was
    return foot(x, y - 0.148, z, kind="toe", pitch=pitch, **kw)
def wrist(x, y, z, pole=(0.3, 1, 0.2), fingers=(0, -1, 0), back=(0, 0, 1)):
    return {"at": (x, y, z), "pole": pole, "fingers": fingers, "back": back}
DOWN, FWD, OUT, UP = fk(4, 8, 14), fk(88, 6, 12), fk(0, 92, 10), fk(176, 8, 10)
STAND = dict(pel=(0, 0.043, 0.945), pitch=2, arm=DOWN, leg=foot())

def P(base=STAND, **kw):
    """a pose: base plus changes. armL/armR/legL/legR override the shared arm/leg."""
    p = dict(base)
    for k in ("arm", "leg"):
        if k in kw: p.pop(k + "L", None); p.pop(k + "R", None)
        if (k + "L" in kw or k + "R" in kw) and k in p: p[k + "L"] = p[k + "R"] = p.pop(k)
    p.update(kw); return {k: v for k, v in p.items() if v is not None}

def split(p):
    p = dict(p)
    for k in ("arm", "leg"):
        if k in p: both = p.pop(k); p.setdefault(k + "L", both); p.setdefault(k + "R", both)
    return p

def mirror(p):
    q = split(p)
    q["armL"], q["armR"], q["legL"], q["legR"] = q["armR"], q["armL"], q["legR"], q["legL"]
    q["pel"] = (-q["pel"][0], q["pel"][1], q["pel"][2])
    for k in ("yaw", "roll", "twist", "spin"):
        if k in q: q[k] = -q[k]
    return q

def alternate(half):
    """keys for the first half (t in 0..0.5) followed by their mirror image."""
    return half + [(round(t + 0.5, 4), mirror(p)) for t, p in half]

# ---------- where the body is ----------
def frame_of(p): return rz(p.get("yaw", 0)) @ ry(p.get("roll", 0)) @ rx(p.get("pitch", 0) + p.get("spine", 0)) @ rz(p.get("spin", 0) + p.get("twist", 0))

def joints(p):
    q = split(p)
    for n in ("neck", "spine", "pitch"): q.setdefault(n, 0)
    for n in ("armL", "armR"): q.setdefault(n, DOWN)
    for n in ("legL", "legR"): q.setdefault(n, foot())
    out = RIG.pose(anchored(q)); h = RIG.head_of
    j = {k: h(k) for k in ("pelvis", "spine_03", "neck_01", "Head")}
    for s, k in (("_l", "L"), ("_r", "R")):
        for name, bone in (("sh", "upperarm"), ("el", "lowerarm"), ("wr", "hand"), ("hip", "thigh"), ("knee", "calf"), ("ankle", "foot"), ("ball", "ball")):
            j[name + k] = h(bone + s)
    j["miss"] = {k: round(v["miss"], 3) for k, v in out.items() if v["miss"] > 0.02}
    return j

def near(p, joint, off, pole=(0.3, 1, 0.2), fingers=(0, -1, 0), back=(0, 0, 1), turn=True):
    """both wrists placed at a joint of pose p plus an offset in the torso's frame. Values are given for the left
    side (x outward); each side is worked out from its own shoulder, so it holds when the body is off centre."""
    j = joints(p); F = frame_of(p) if turn else Matrix.Identity(3); M = Matrix.Scale(-1, 3, (1, 0, 0))
    out = {}
    for side, G in (("L", F), ("R", M @ F @ M)):
        key = joint if joint in j else joint + side
        w = j[key] if side == "L" else M @ j[key]                            # mirrored into left-side coordinates
        v = lambda t: _r(G @ Vector(t))
        out["arm" + side] = wrist(*_r(w + G @ Vector(off)), pole=v(pole), fingers=v(fingers), back=v(back))
    return out

def _r(v): return tuple(round(float(x), 3) for x in v)
def rel(p, v): return _r(frame_of(p) @ Vector(v))
def place(p, spec):
    p = dict(p); p.pop("arm", None); p.update(spec); return p

def hips(p):  return place(p, near(p, "pelvis", (0.175, -0.01, 0.09), pole=(1, 0.5, 0), fingers=(-0.3, -0.7, -0.6), back=(1, 0, 0.3)))
def chest(p): return place(p, near(p, "spine_03", (0.045, -0.27, -0.02), pole=(1, 0.2, -0.8), fingers=(-0.55, -0.8, 0.25), back=(1, 0, 0)))
def behind_head(p):
    return place(p, near(p, "Head", (0.11, 0.075, 0.06), pole=(1, -0.1, 0.1), fingers=(-1, 0.1, 0.2), back=(0, 1, 0)))

def arm_at(p):
    """replace fk arms by the wrist positions they reach."""
    q = split(p); j = joints(p)
    for side, sx, s in (("L", 1, "_l"), ("R", -1, "_r")):
        if "at" in q.get("arm" + side, DOWN): continue
        wr, el, sh = j["wr" + side], j["el" + side], j["sh" + side]
        M = RIG.MW @ RIG.A.pose.bones["hand" + s].matrix
        R = M.to_3x3() @ RIG.REST["hand" + s].to_3x3().inverted()
        fingers, back = R @ Vector((sx, 0, 0)), R @ Vector((0, 0, 1)); pole = el - (sh + wr) / 2
        m = lambda v: (round(v.x * sx, 3), round(v.y, 3), round(v.z, 3))
        q["arm" + side] = wrist(*m(wr), pole=m(pole.normalized()), fingers=m(fingers.normalized()), back=m(back.normalized()))
    return q

def leg_to(p, side, flex, abd, knee, **kw):
    """a placed-foot spec for a leg held in the air: hip flex (forward), abduct (out), knee bend, all from the pelvis."""
    other = "R" if side == "L" else "L"
    q = split(p); q["leg" + side] = fk(flex, abd, knee); q.setdefault("leg" + other, foot())
    j = joints(q); a = j["ankle" + side]; d = a - j["knee" + side]
    pitch = kw.pop("pitch", round(math.degrees(math.atan2(d.y, -d.z)), 1))    # foot stays square to the shin
    c = rx(pitch) @ Vector((0, 0, -0.100)); sx = 1 if side == "L" else -1
    return foot(round((a.x + c.x) * sx, 3), round(a.y + c.y, 3), round(a.z + c.z, 3), pitch=pitch, pole=kw.pop("pole", (0.05, -1, 0.1)), **kw)

def plank(a, hands=(0.27, -0.69, 0.042), feet_x=0.10, **kw):
    """straight body on toes and hands, a degrees up from the floor (14.5 top of a push-up, 3 bottom)."""
    ankle = Vector((0, 0.70, 0.0)) - rx(62) @ Vector((0, -0.148, -0.111))
    t = math.radians(a); hip = ankle + Vector((0, -math.cos(t), math.sin(t))) * 0.884
    pel = hip - rx(90 - a) @ Vector((0, -0.007, 0.022))
    p = dict(pel=(0, round(pel.y, 3), round(pel.z, 3)), pitch=90 - a, neck=-18,
             arm=wrist(*hands, pole=(0.75, 1, 0.25), fingers=(0.1, -1, 0)),
             leg=foot(feet_x, 0.70, 0.0, kind="toe", pitch=62, pole=(0, 0, -1)))
    p.update(kw); return p

def forearm_plank(a=5.5, **kw):
    """the same on the forearms: elbows under the shoulders."""
    p = plank(a); j = joints(p)
    w = j["shL"]; p["arm"] = wrist(round(w.x - 0.02, 3), round(w.y - 0.235, 3), 0.042, pole=(0.25, 0.3, -1), fingers=(-0.15, -1, 0))
    p.update(kw); return p

def kneel(pel=(0, 0.0, 0.50), pitch=2, **kw):
    """on both knees, toes tucked."""
    p = dict(pel=pel, pitch=pitch, arm=DOWN, leg=foot(0.12, 0.514, 0.035, kind="toe", pitch=80, pole=(0.0, -1, -0.6)))
    p.update(kw); return p

QUAD = dict(pel=(0, 0.15, 0.50), pitch=88, neck=-20, arm=wrist(0.21, -0.37, 0.042, pole=(0.3, 1, 0), fingers=(0.05, -1, 0)),
            leg=foot(0.12, 0.665, 0.0, kind="toe", pitch=80, pole=(0.0, -0.3, -1)))
SUP = dict(pel=(0, -0.06, 0.155), pitch=-90, neck=4, arm=wrist(0.29, -0.01, 0.045, pole=(1, 0.2, 0.3), fingers=(0, -1, 0)),
           leg=foot(0.13, -0.50, 0.0))

def bridge(beta, leg=None, **kw):
    """on the back with the shoulders down and the hips beta degrees up."""
    S = Vector((0, 0.45, 0.145)); pel = S - rx(-90 - beta) @ Vector((0, 0.022, 0.507))
    p = dict(pel=(0, round(pel.y, 3), round(pel.z, 3)), pitch=-90 - beta, neck=6 + beta,
             arm=wrist(0.30, -0.02, 0.042, pole=(1, 0, 0.25), fingers=(0, -1, 0)), leg=leg or foot(0.12, -0.46, 0.0, pole=(0.05, -0.2, 1)))
    p.update(kw); return p

def at_shoulder(p, off, **kw):
    """wrists placed relative to each shoulder, in the torso's frame (x outward)."""
    j = joints(p); F = frame_of(p); M = Matrix.Scale(-1, 3, (1, 0, 0)); out = {}
    for side, G in (("L", F), ("R", M @ F @ M)):
        w = j["shL"] if side == "L" else M @ j["shR"]
        v = lambda t: _r(G @ Vector(t))
        out["arm" + side] = wrist(*_r(w + G @ Vector(off)), pole=v(kw.get("pole", (0.3, 1, 0.2))), fingers=v(kw.get("fingers", (0, 0, 1))), back=v(kw.get("back", (0, 1, 0))))
    return place(p, out)

def palms(p, back=(0, 0, 1)):
    """fk arms restated as placed wrists with the back of the hand turned a chosen way."""
    q = arm_at(p)
    for k in ("armL", "armR"): q[k] = dict(q[k], back=back)
    return q

def spin(p, deg):
    """the whole figure turned about the vertical axis."""
    q = split(p); a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    def turn(v, sx):
        x, y = v[0] * sx, v[1]; return (round((x * c - y * s) * sx, 3), round(x * s + y * c, 3), v[2])
    q["pel"] = turn(q["pel"], 1); q["yaw"] = q.get("yaw", 0) + deg
    for side, sx in (("L", 1), ("R", -1)):
        for limb in ("arm", "leg"):
            spec = dict(q[limb + side])
            if "at" in spec:
                for k in ("at", "pole", "fingers", "back"):
                    if k in spec: spec[k] = turn(spec[k], sx)
                if limb == "leg": spec.setdefault("pole", turn((0.05, -1, 0.1), sx)); spec["turn"] = spec.get("turn", 0) + deg * sx
            q[limb + side] = spec
    return q

def raised(p, side, flex, knee, abd=3, **kw):
    """p with one leg lifted (hip flex, knee bend); the other stays as it was."""
    q = split(p); q["leg" + side] = leg_to(q, side, flex, abd, knee, **kw); return q

def ankle_at(x, y, z, pitch=0, roll=0, turn=0, spin=0, pole=(0.05, -1, 0.1), **kw):
    """a foot spec that puts the ankle exactly at (x, y, z), x mirrored for the right side."""
    c = rz(turn) @ rx(pitch) @ rz(spin) @ ry(roll) @ Vector((0, 0, -0.100))
    return foot(round(x + c.x, 3), round(y + c.y, 3), round(z + c.z, 3), pitch=pitch, roll=roll, turn=turn, spin=spin, pole=pole, **kw)

def arms(p, L, R):
    q = dict(p); q.pop("arm", None); q["armL"], q["armR"] = L, R; return q

def reach_from(p, side, off, pole=(0.3, 1, 0.2), fingers=(0, -1, 0), back=(0, 0, 1)):
    """a wrist placed at a world offset from one shoulder. off is (outward, y, z)."""
    j = joints(p); sx = 1 if side == "L" else -1; sh = j["sh" + side]
    return wrist(round(sh.x * sx + off[0], 3), round(sh.y + off[1], 3), round(sh.z + off[2], 3), pole=pole, fingers=fingers, back=back)

def side_plank(a=29.0, top="up", hip_drop=0.0, **kw):
    """on the left hand and the side of the left foot, the right arm up (top="up") or on the hip."""
    t = math.radians(a); ankle = Vector((0, 0.72, 0.07))
    hip = ankle + Vector((0, -math.cos(t), math.sin(t))) * 0.884
    pel = hip - rx(90 - a) @ Vector((0, -0.007, 0.022))
    legs = dict(legL=ankle_at(0.0, 0.72, 0.07, pitch=90 - a, spin=-90, pole=(-1, 0, 0)),
                legR=ankle_at(-0.02, 0.73, 0.19, pitch=90 - a, spin=90, pole=(1, 0, 0)))
    p = dict(pel=(0, round(pel.y, 3), round(pel.z - hip_drop, 3)), pitch=90 - a, neck=-6, spin=-90, arm=fk(0, 0, 0), **legs)
    j = joints(p); sh = j["shL"]
    L = wrist(round(sh.x, 3), round(sh.y - 0.01, 3), 0.042, pole=(0, 1, 0.3), fingers=(-1, -0.1, 0), back=(0, 0, 1))
    if top == "up": R = reach_from(p, "R", (0.0, 0, 0.485), pole=(0, 1, 0), fingers=(0, 0, 1), back=(1, 0, 0))
    else:
        w = j["hipR"] + Vector((-0.06, -0.02, 0.09)); R = wrist(round(-w.x, 3), round(w.y, 3), round(w.z, 3), pole=(0, 0.6, 1), fingers=(0.6, 0.6, -0.5), back=(-1, 0, 0))
    q = arms(p, L, R); q.update(kw); return q

def prone(arm=(150, 14, 20), up=0, leg_flex=-2, leg_abd=4, knee=4):
    """face down. up: degrees the chest peels off the floor. arm is (flex, abduct, elbow)."""
    q = dict(pel=(0, 0.1, 0.145), pitch=89, spine=-up, neck=-16 - up * 0.3, arm=fk(*arm))
    for side in "LR": q["leg" + side] = leg_to(dict(q, legL=foot(), legR=foot()), side, leg_flex, leg_abd, knee, pitch=80)
    return arm_at(q)

def reverse(a, leg=None, hands=(0.25, None), **kw):
    """face up on straight arms and heels, body a degrees up from the floor."""
    heel = Vector((0, -0.62, 0.055)); t = math.radians(a)
    hip = heel + Vector((0, math.cos(t), math.sin(t))) * 0.884; pitch = -(90 - a)
    pel = hip - rx(pitch) @ Vector((0, -0.007, 0.022))
    p = dict(pel=(0, round(pel.y, 3), round(pel.z, 3)), pitch=pitch, neck=12,
             leg=leg or foot(0.10, -0.66, 0.0, kind="heel", pitch=-58, pole=(0, 0, 1)), arm=fk(0, 0, 0))
    j = joints(p); sh = j["shL"]
    p["arm"] = wrist(round(sh.x + hands[0] - 0.21, 3), round(sh.y + 0.04, 3), 0.042, pole=(0.2, 1, 0), fingers=(0.25, -1, 0))
    p.update(kw); return p

# ---------- writing ----------
def _num(v):
    if isinstance(v, float): v = round(v, 3); return int(v) if v == int(v) else v
    if isinstance(v, (tuple, list, Vector)): return [_num(x) for x in v]
    if isinstance(v, dict): return {k: _num(x) for k, x in v.items()}
    return v

def save(slug, tempo, az, keys, el=12, two_sides=False, **extra):
    if two_sides:                                        # one side, then its mirror image; start from a pose that can turn into either
        keys = alternate([(round(t / 2, 4), p) for t, p in keys]); tempo = round(tempo * 2, 2)
    poses = [p for _, p in keys]
    for limb in ("arm", "leg"):                                             # same shape in every key
        if any(limb + "L" in p or limb + "R" in p for p in poses): poses = [split_one(p, limb) for p in poses]
    head = dict(tempo=tempo, az=az, el=el, **extra)
    rows = []
    for (t, _), p in zip(keys, poses):
        lines = [f'"t": {json.dumps(_num(float(t)))}'] + [f'{json.dumps(k)}: {json.dumps(_num(v))}' for k, v in p.items()]
        rows.append("    {" + ",\n     ".join(lines) + "}")
    text = "{\n" + "".join(f"  {json.dumps(k)}: {json.dumps(_num(v))},\n" for k, v in head.items()) + '  "keys": [\n' + ",\n".join(rows) + "\n  ]\n}\n"
    open(os.path.join(STUDIO, "moves", slug + ".json"), "w").write(text)

def split_one(p, limb):
    p = dict(p)
    if limb in p: both = p.pop(limb); p.setdefault(limb + "L", both); p.setdefault(limb + "R", both)
    return p
