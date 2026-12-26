"""One poser for every authored clip. A clip is a few key poses; each key sets the torso and, per limb, either a
pinned target (two-bone IK: hands and feet stay exactly where they are put) or joint angles for a free limb.
The character faces -y, its left side is +x, z is up, metres."""
import bpy, math
from mathutils import Vector, Matrix

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def rx(deg): return Matrix.Rotation(math.radians(deg), 3, "X")
def rz(deg): return Matrix.Rotation(math.radians(deg), 3, "Z")
def ry(deg): return Matrix.Rotation(math.radians(deg), 3, "Y")
def ease(u): return u * u * u * (u * (u * 6 - 15) + 10)
CONTACT = {"flat": Vector((0, 0, -0.100)), "toe": Vector((0, -0.148, -0.111)), "heel": Vector((0, 0.03, -0.100))}

def frame(d, ref):
    d = d.normalized(); r = ref - d * ref.dot(d)
    if r.length < 1e-4: r = d.orthogonal()
    r.normalize()
    return Matrix((d, r, d.cross(r))).transposed()

def two_bone(root, target, a, b, pole):
    v = target - root; L = max(min(v.length, a + b - 1e-4), abs(a - b) + 1e-3); u = v.normalized()
    x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(a * a - x * x, 0))
    p = pole - u * pole.dot(u); p.normalize()
    return root + u * x + p * h

def natural(root, target, R, pole, apex, limit):
    """keep a knee or elbow on the side of the limb the joint can actually bend to. `pole` is where the clip asks the
    joint to point; `apex` is +1 for a knee (leads with the front of the body), -1 for an elbow (the back). Within
    `limit` degrees of the body's own neutral (the hip or shoulder rotating) the clip is obeyed; beyond it the joint
    is eased back, all the way to neutral when the clip asks for the exact opposite. Poles are written in world space,
    so without this a knee written for a standing body bends backwards once the body lies down."""
    v = target - root
    if v.length < 1e-4: return pole
    u = v.normalized(); l = R.inverted() @ u
    flex = math.atan2(-l.y, -l.z)
    n = R @ Vector((0, -math.cos(flex), math.sin(flex))) * apex
    n = n - u * n.dot(u); p = pole - u * pole.dot(u)
    sure = min(1.0, max(0.0, (1 - abs(l.x)) / 0.3))          # a limb straight out sideways has no clear neutral
    if n.length < 1e-4 or p.length < 1e-4 or not sure: return pole
    n.normalize(); p.normalize()
    t = math.degrees(math.atan2(u.dot(n.cross(p)), n.dot(p)))
    if abs(t) <= limit: return pole
    eased = math.copysign(limit * max(0.0, (150 - abs(t)) / (150 - limit)), t)  # past 150 the clip has it backwards
    return Matrix.Rotation(math.radians(t + (eased - t) * sure), 3, u) @ n

def mix(a, b, u):
    if isinstance(a, dict): return {k: mix(a[k], b.get(k, a[k]), u) if k in a else b[k] for k in set(a) | set(b)}
    if isinstance(a, (tuple, list)): return tuple(mix(x, y, u) for x, y in zip(a, b))
    if isinstance(a, (int, float)): return a + (b - a) * u
    return a if u < 0.5 else b

CURL = {"relaxed": {"index": (16, 24, 16), "middle": (20, 30, 18), "ring": (24, 34, 20), "pinky": (28, 36, 22)},
        "planted": {"index": (2, 5, 4), "middle": (2, 6, 4), "ring": (3, 7, 5), "pinky": (4, 8, 6)}}

class Rig:
    def __init__(self, arm):
        self.A = arm; self.MW = arm.matrix_world.copy(); self.MWi = self.MW.inverted()
        self.REST = {b.name: self.MW @ b.matrix_local for b in arm.data.bones}
        self.H = {n: m.translation.copy() for n, m in self.REST.items()}

    def place(self, name, head, d0, r0, d, r):
        R = frame(d, r) @ frame(d0, r0).transposed()
        self.A.pose.bones[name].matrix = self.MWi @ (Matrix.Translation(head) @ (R @ self.REST[name].to_3x3()).to_4x4())
        bpy.context.view_layer.update()

    def turn(self, name, rotation):
        """rotate a posed bone about its own head by a world-space rotation."""
        pb = self.A.pose.bones[name]; head = self.MW @ pb.head; M = self.MW @ pb.matrix
        pb.matrix = self.MWi @ (Matrix.Translation(head) @ (rotation @ M.to_3x3()).to_4x4()); bpy.context.view_layer.update()

    def fingers(self, s, sx, along, back, style, curl=1.0):
        side = along.cross(back).normalized() * sx                       # toward the thumb
        axis = along.cross(-back).normalized()                           # closes the hand toward the palm
        for finger, angles in CURL[style].items():
            for j, a in enumerate(angles, 1):
                n = f"{finger}_0{j}{s}"
                if n not in self.A.pose.bones: continue
                self.A.pose.bones[n].matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
                self.turn(n, Matrix.Rotation(math.radians(a * curl), 3, axis))
        lift = 0.12 if style == "planted" else -0.35 * curl
        for j, spread in enumerate((0.55, 0.38, 0.25), 1):               # thumb rests beside the index finger
            n = f"thumb_0{j}{s}"
            if n not in self.A.pose.bones: continue
            pb = self.A.pose.bones[n]; pb.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
            want = (along * 0.83 + side * spread + back * lift).normalized()
            self.turn(n, (self.MW @ pb.tail - self.MW @ pb.head).rotation_difference(want).to_matrix())

    def head_of(self, name): return self.MW @ self.A.pose.bones[name].head
    def length(self, a, b): return (self.H[b] - self.H[a]).length

    def torso(self, p):
        H = self.H; pel = Vector(p["pel"])
        R = [rz(p.get("yaw", 0)) @ ry(p.get("roll", 0)) @ rx(p.get("pitch", 0) + p.get("spine", 0) * i / 3) @ rz(p.get("spin", 0) + p.get("twist", 0) * i / 3) for i in range(4)]
        self.A.pose.bones["root"].matrix = self.MWi @ self.REST["root"]
        head = pel
        for i, n in enumerate(("pelvis", "spine_01", "spine_02", "spine_03")):
            if i: head = head + R[i - 1] @ (H[n] - H[prev])
            self.place(n, head, Z, Y, R[i] @ Z, R[i] @ Y); prev = n
        Rn = R[3] @ rx(p.get("neck", 0))
        neck = head + R[3] @ (H["neck_01"] - H["spine_03"]); self.place("neck_01", neck, Z, Y, Rn @ Z, Rn @ Y)
        self.place("Head", neck + Rn @ (H["Head"] - H["neck_01"]), Z, Y, Rn @ Z, Rn @ Y)
        return pel, R[0], R[3], head

    def arm(self, side, spec, R3, chest):
        s, sx = ("_l", 1) if side > 0 else ("_r", -1); H = self.H; cl = "clavicle" + s; ua, la, hd = "upperarm" + s, "lowerarm" + s, "hand" + s
        d0 = (H[ua] - H[cl]).normalized()
        raise_ = max(0.0, spec["fk"][1] - 60) * 0.28 if "fk" in spec else 0.0
        S = Matrix.Rotation(math.radians(-sx * raise_), 3, "Y")
        self.place(cl, chest + R3 @ (H[cl] - H["spine_03"]), d0, Z, R3 @ S @ d0, R3 @ S @ Z)
        sh = self.head_of(ua); dx = Vector((sx, 0, 0))
        if "at" in spec:
            wr = Vector((spec["at"][0] * sx, spec["at"][1], spec["at"][2]))
            asked = wr.copy(); reach = self.length(ua, la) + self.length(la, hd) - 0.002
            if "reach" in spec and spec["reach"] > (wr - sh).length:                 # swing round the shoulder, do not fold
                z = min(wr.z, spec["floor"]); wr = sh + (wr - sh).normalized() * min(spec["reach"], reach); wr.z = max(wr.z, z); asked = wr.copy()
            if (wr - sh).length > reach + 0.035: wr = sh + (wr - sh).normalized() * (reach + 0.035)   # 3.5 cm is invisible
            pole = spec.get("pole", (0.3, 1, 0.2)); pv = natural(sh, wr, R3, Vector((pole[0] * sx, pole[1], pole[2])), -1, 110)
            el = two_bone(sh, wr, self.length(ua, la), self.length(la, hd), pv)
            bend = el - (sh + wr) / 2
            if bend.length < 0.02: bend = pv
            self.place(ua, sh, dx, Y, el - sh, bend); self.place(la, el, dx, Y, wr - el, bend)
            f = spec.get("fingers", (0, -1, 0)); back = spec.get("back", (0, 0, 1))
            fv = Vector((f[0] * sx, f[1], f[2])).normalized(); bv = Vector((back[0] * sx, back[1], back[2])).normalized()
            self.place(hd, wr, dx, Z, fv, bv)
            self.fingers(s, sx, fv, bv, "planted")
        else:
            flex, abd, bend_, *least = spec["fk"]; down, fwd, out = R3 @ -Z, R3 @ -Y, R3 @ dx
            bend_ = max(bend_, least[0] if least else 14)      # a slack elbow by default; reaching moves ask for straight
            d1 = down * math.cos(math.radians(flex)) + fwd * math.sin(math.radians(flex))
            u = (d1 * math.cos(math.radians(abd)) + out * math.sin(math.radians(abd))).normalized()
            b = fwd - u * fwd.dot(u)
            if b.length < 0.2: b = (R3 @ Z) - u * (R3 @ Z).dot(u)
            b.normalize(); fore = u * math.cos(math.radians(bend_)) + b * math.sin(math.radians(bend_))
            el = sh + u * self.length(ua, la)
            behind = u * math.sin(math.radians(bend_)) - b * math.cos(math.radians(bend_))   # turns with the elbow
            self.place(ua, sh, dx, Y, u, -b); self.place(la, el, dx, Y, fore, behind)
            wr = el + fore * self.length(la, hd)
            # palm faces the thigh with the arm down, the floor with it held out, and forward overhead
            up = min(1.0, max(math.sin(math.radians(abd)), math.sin(math.radians(flex)), 0.0))
            h = fore.dot(R3 @ Z)                                             # -1 hanging, 0 level, 1 straight up
            back = out * max(-h, 0) + (R3 @ Z) * (1 - abs(h)) + (R3 @ Y) * max(h, 0)
            back = (back - fore * back.dot(fore)).normalized()
            roll = back.cross(fore) * sx + behind                                # forearm takes half the twist, so the wrist does not pinch
            if roll.length > 0.3: self.place(la, el, dx, Y, fore, roll.normalized())
            along = (fore - back * 0.12 * (1 - 0.8 * up)).normalized()      # a soft wrist, firmer with the arm raised
            self.place(hd, wr, dx, Z, along, back)
            self.fingers(s, sx, along, back, "relaxed", 1 - 0.6 * up)          # reaching hands open up
        miss = (asked - wr).length if "at" in spec else 0.0                      # out of reach
        return {"elbow": math.degrees((el - sh).angle(wr - el)), "miss": miss}

    def leg(self, side, spec, pel, R0):
        s, sx = ("_l", 1) if side > 0 else ("_r", -1); H = self.H; th, ca, ft, ball = "thigh" + s, "calf" + s, "foot" + s, "ball" + s
        hip = pel + R0 @ (H[th] - H["pelvis"]); a, b = self.length(th, ca), self.length(ca, ft)
        d0f = (H[ball] - H[ft]).normalized(); d0b = (H["ball_leaf" + s] - H[ball]).normalized()
        if "an" in spec:
            an = Vector((spec["an"][0] * sx, spec["an"][1], spec["an"][2]))
            turn = rz(spec.get("turn", 0) * sx); Rf = turn @ rx(spec.get("pitch", 0)) @ rz(spec.get("spin", 0) * sx) @ ry(spec.get("roll", 0) * sx)
            pole = spec.get("pole", (0.05, -1, 0.1)); pv = Vector((pole[0] * sx, pole[1], pole[2]))
            f = spec.get("flat_toes", 0); f = min(1.0, max(0.0, f))          # mid-roll the shoe's ball needs extra clearance
            an.z += max(0.0, H[ball].z + 0.088 * f * (1 - f) - (an.z + (Rf @ (H[ball] - H[ft])).z))   # never sink the sole
            if "reach" in spec and spec["reach"] > (an - hip).length:
                z = min(an.z, spec["floor"]); an = hip + (an - hip).normalized() * min(spec["reach"], a + b - 0.002); an.z = max(an.z, z)
            asked = an.copy()
            if (an - hip).length > a + b + 0.035: an = hip + (an - hip).normalized() * (a + b + 0.035)
            pv = natural(hip, an, R0, pv, 1, 125)
            kn = two_bone(hip, an, a, b, pv)
            self.place(th, hip, -Z, -Y, kn - hip, pv); self.place(ca, kn, -Z, -Y, an - kn, pv)
            self.place(ft, an, d0f, Z, Rf @ d0f, Rf @ Z)
            Rb = turn if spec.get("flat_toes", 0) > 0.5 else Rf
            bh = self.head_of(ball); tip = "ball_leaf" + s; d = Rb @ d0b
            dip = (H[tip].z - bh.z) / self.length(ball, tip)          # toes bend rather than sink into the floor mid-step
            if d.z < dip < 1:
                flat = Vector((d.x, d.y, 0)).normalized() * math.sqrt(1 - dip * dip); d = Vector((flat.x, flat.y, dip))
            self.place(ball, bh, d0b, Z, d, Rb @ Z)
        else:
            flex, abd, bend_ = spec["fk"]; down, fwd, out = R0 @ -Z, R0 @ -Y, R0 @ Vector((sx, 0, 0))
            d1 = down * math.cos(math.radians(flex)) + fwd * math.sin(math.radians(flex))
            u = (d1 * math.cos(math.radians(abd)) + out * math.sin(math.radians(abd))).normalized()
            fw = fwd - u * fwd.dot(u)
            if fw.length < 0.2: fw = (R0 @ Z) - u * (R0 @ Z).dot(u)
            fw.normalize(); shin = u * math.cos(math.radians(bend_)) - fw * math.sin(math.radians(bend_))
            kn = hip + u * a; an = kn + shin * b
            front = fw * math.cos(math.radians(bend_)) + u * math.sin(math.radians(bend_))      # turns with the knee, or a
            self.place(th, hip, -Z, -Y, u, fw); self.place(ca, kn, -Z, -Y, shin, front)          # right angle flips the foot
            R = frame(shin, -front) @ frame(-Z, Y).transposed()
            self.place(ft, an, d0f, Z, R @ d0f, R @ Z); self.place(ball, self.head_of(ball), d0b, Z, R @ d0b, R @ Z)
        miss = (asked - an).length if "an" in spec else 0.0
        return {"knee": math.degrees((kn - hip).angle(an - kn)), "miss": miss}

    def measured(self, keys): return self.quietly(self._measured, keys)

    def _measured(self, keys):
        """the keys with each placed limb's distance from its shoulder or hip noted, so that a limb on the move can
        swing round its joint instead of cutting straight across and folding (see sample)."""
        done = [(t, dict(p)) for t, p in keys]
        for t, p in done:
            a = anchored(p); pel, R0, R3, chest = self.torso(a)
            for n in ("arm", "armL", "armR", "leg", "legL", "legR"):
                if n not in a or ("at" not in a[n] and "an" not in a[n]): continue
                sx = -1 if n.endswith("R") else 1; s = "_r" if sx < 0 else "_l"; H = self.H
                if n.startswith("leg"): root = pel + R0 @ (H["thigh" + s] - H["pelvis"]); to = a[n]["an"]
                else:
                    cl, ua = "clavicle" + s, "upperarm" + s; to = a[n]["at"]
                    root = chest + R3 @ (H[cl] - H["spine_03"]) + R3 @ (H[ua] - H[cl])
                p[n] = dict(p[n], reach=(Vector((to[0] * sx, to[1], to[2])) - root).length)
        return done

    def quietly(self, work, *args):
        # every bone placement updates the scene, so keep the mesh modifiers out of it: 3.7 s a pose without this
        mods = [m for o in bpy.data.objects if o.type == "MESH" for m in o.modifiers if m.show_viewport]
        for m in mods: m.show_viewport = False
        try: return work(*args)
        finally:
            for m in mods: m.show_viewport = True

    def pose(self, p): return self.quietly(self._pose, p)

    def _pose(self, p):
        pel, R0, R3, chest = self.torso(p)
        out = {}
        for side, k in ((1, "L"), (-1, "R")):
            out["arm" + k] = self.arm(side, p.get("arm" + k, p.get("arm")), R3, chest)
            out["leg" + k] = self.leg(side, p.get("leg" + k, p.get("leg")), pel, R0)
        return out

def anchored(pose):
    pose = dict(pose)
    for n in ("leg", "legL", "legR"):
        l = pose.get(n)
        if l and "at" in l:
            sx = -1 if n == "legR" else 1
            Rf = rz(l.get("turn", 0) * sx) @ rx(l.get("pitch", 0)) @ rz(l.get("spin", 0) * sx) @ ry(l.get("roll", 0) * sx); c = CONTACT[l.get("kind", "flat")]
            off = Rf @ c
            pose[n] = {"an": (l["at"][0] - off.x * sx, l["at"][1] - off.y, l["at"][2] - off.z), "pitch": l.get("pitch", 0),
                       "turn": l.get("turn", 0), "roll": l.get("roll", 0), "spin": l.get("spin", 0), "pole": l.get("pole", (0.05, -1, 0.1)), "flat_toes": 1.0 if l.get("kind") == "toe" else 0.0,
                       "lift": l.get("lift", 0)}
            if "reach" in l: pose[n]["reach"] = l["reach"]
    return pose

def leaves(p, at=()):
    if isinstance(p, dict):
        for k, v in p.items(): yield from leaves(v, at + (k,))
    elif isinstance(p, tuple):
        for i, v in enumerate(p): yield from leaves(v, at + (i,))
    else: yield at, p

def spline(ts, vs, u):
    """periodic monotone cubic through (ts, vs): flows through in-between keys, eases only where the motion turns or holds."""
    n = len(ts)
    T = [ts[-1] - 1] + ts + [1 + ts[0], 1 + ts[1]]; V = [vs[-1]] + vs + [vs[0], vs[1]]
    i = max(j for j in range(1, n + 1) if T[j] <= u + 1e-9)
    def slope(j):
        h0, h1 = T[j] - T[j - 1], T[j + 1] - T[j]; d0, d1 = (V[j] - V[j - 1]) / h0, (V[j + 1] - V[j]) / h1
        if d0 * d1 <= 0: return 0.0
        w0, w1 = 2 * h1 + h0, h1 + 2 * h0
        return (w0 + w1) / (w0 / d0 + w1 / d1)
    h = T[i + 1] - T[i]; x = (u - T[i]) / h; x2, x3 = x * x, x * x * x
    return ((2 * x3 - 3 * x2 + 1) * V[i] + (x3 - 2 * x2 + x) * h * slope(i)
            + (-2 * x3 + 3 * x2) * V[i + 1] + (x3 - x2) * h * slope(i + 1))

LAG = {"arm": 0.03, "armL": 0.026, "armR": 0.034, "neck": 0.045, "spine": 0.018}

def sample(keys, u):
    """keys: [(phase 0..1, pose)], the first at 0, looping. A limb target may carry "lift": metres of arc on the way
    there. Free arms, head and spine trail the hips a little, and the two sides are not quite in step."""
    ts = [t for t, _ in keys]; poses = [anchored(p) for _, p in keys]; flat = [dict(leaves(p)) for p in poses]
    def build(p, at):
        if isinstance(p, dict): return {k: build(v, at + (k,)) for k, v in p.items()}
        if isinstance(p, tuple): return tuple(build(v, at + (i,)) for i, v in enumerate(p))
        if not isinstance(p, (int, float)): return p
        vals = [f.get(at, p) for f in flat]
        placed = at[0].startswith("arm") and "at" in poses[0][at[0]]                 # placed hands do not trail
        return spline(ts, vals, (u - (0.0 if placed else LAG.get(at[0], 0.0) * poses[0].get("lag", 1.0))) % 1.0)
    out = build(poses[0], ())
    ks = list(zip(ts, poses)) + [(1.0, poses[0])]
    for (ta, a), (tb, b) in zip(ks, ks[1:]):
        if ta <= u <= tb and tb > ta:
            for n in ("leg", "legL", "legR", "arm", "armL", "armR"):
                at = "an" if "an" in out.get(n, {}) else "at"
                if "reach" not in out.get(n, {}): continue
                if math.dist(a[n][at], b[n][at]) < 0.15:                       # staying put: leave it exactly there
                    out[n] = {k: v for k, v in out[n].items() if k != "reach"}
                else: out[n] = dict(out[n], floor=min(a[n][at][2], b[n][at][2]))
            v = ease((u - ta) / (tb - ta))
            for n in ("leg", "legL", "legR", "arm", "armL", "armR"):
                lift = b.get(n, {}).get("lift", 0); at = "an" if "an" in out.get(n, {}) else "at"
                if lift and at in out.get(n, {}):
                    q = out[n][at]; out[n] = dict(out[n], **{at: (q[0], q[1], q[2] + lift * math.sin(math.pi * v))})
    # breathing, so nothing is ever perfectly still
    b = math.sin(2 * math.pi * u)
    out["spine"] = out.get("spine", 0) + 1.2 * b
    out["neck"] = out.get("neck", 0) - 0.8 * b
    return out
