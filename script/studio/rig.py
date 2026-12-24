"""One poser for every authored clip. A clip is a few key poses; each key sets the torso and, per limb, either a
pinned target (two-bone IK: hands and feet stay exactly where they are put) or joint angles for a free limb.
The character faces -y, its left side is +x, z is up, metres."""
import bpy, math
from mathutils import Vector, Matrix

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def rx(deg): return Matrix.Rotation(math.radians(deg), 3, "X")
def rz(deg): return Matrix.Rotation(math.radians(deg), 3, "Z")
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

def mix(a, b, u):
    if isinstance(a, dict): return {k: mix(a[k], b.get(k, a[k]), u) if k in a else b[k] for k in set(a) | set(b)}
    if isinstance(a, (tuple, list)): return tuple(mix(x, y, u) for x, y in zip(a, b))
    if isinstance(a, (int, float)): return a + (b - a) * u
    return a if u < 0.5 else b

class Rig:
    def __init__(self, arm):
        self.A = arm; self.MW = arm.matrix_world.copy(); self.MWi = self.MW.inverted()
        self.REST = {b.name: self.MW @ b.matrix_local for b in arm.data.bones}
        self.H = {n: m.translation.copy() for n, m in self.REST.items()}

    def place(self, name, head, d0, r0, d, r):
        R = frame(d, r) @ frame(d0, r0).transposed()
        self.A.pose.bones[name].matrix = self.MWi @ (Matrix.Translation(head) @ (R @ self.REST[name].to_3x3()).to_4x4())
        bpy.context.view_layer.update()

    def head_of(self, name): return self.MW @ self.A.pose.bones[name].head
    def length(self, a, b): return (self.H[b] - self.H[a]).length

    def torso(self, p):
        H = self.H; pel = Vector(p["pel"]); R = [rz(p.get("yaw", 0)) @ rx(p.get("pitch", 0) + p.get("spine", 0) * i / 3) for i in range(4)]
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
            pole = spec.get("pole", (0.3, 1, 0.2)); el = two_bone(sh, wr, self.length(ua, la), self.length(la, hd), Vector((pole[0] * sx, pole[1], pole[2])))
            bend = el - (sh + wr) / 2
            if bend.length < 0.02: bend = Vector((pole[0] * sx, pole[1], pole[2]))
            self.place(ua, sh, dx, Y, el - sh, bend); self.place(la, el, dx, Y, wr - el, bend)
            f = spec.get("fingers", (0, -1, 0)); back = spec.get("back", (0, 0, 1))
            fv = Vector((f[0] * sx, f[1], f[2])).normalized(); bv = Vector((back[0] * sx, back[1], back[2])).normalized()
            self.place(hd, wr, dx, Z, fv, bv)
            flat = (fv * 0.83 + fv.cross(bv) * sx * 0.55 + bv * 0.12).normalized()      # thumb lies beside the index finger
            for n in ("thumb_01", "thumb_02", "thumb_03"):
                pb = self.A.pose.bones.get(n + s)
                if not pb: continue
                pb.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
                head = self.MW @ pb.head; M = self.MW @ pb.matrix; tip = self.MW @ pb.tail - head
                pb.matrix = self.MWi @ (Matrix.Translation(head) @ (tip.rotation_difference(flat).to_matrix() @ M.to_3x3()).to_4x4())
                bpy.context.view_layer.update()
        else:
            flex, abd, bend_ = spec["fk"]; down, fwd, out = R3 @ -Z, R3 @ -Y, R3 @ dx
            d1 = down * math.cos(math.radians(flex)) + fwd * math.sin(math.radians(flex))
            u = (d1 * math.cos(math.radians(abd)) + out * math.sin(math.radians(abd))).normalized()
            b = fwd - u * fwd.dot(u)
            if b.length < 0.2: b = (R3 @ Z) - u * (R3 @ Z).dot(u)
            b.normalize(); fore = u * math.cos(math.radians(bend_)) + b * math.sin(math.radians(bend_))
            el = sh + u * self.length(ua, la)
            self.place(ua, sh, dx, Y, u, -b); self.place(la, el, dx, Y, fore, -b)
            wr = el + fore * self.length(la, hd)
            for n in ("thumb_01", "thumb_02", "thumb_03"):
                if n + s in self.A.pose.bones: self.A.pose.bones[n + s].matrix_basis = Matrix.Identity(4)
            self.place(hd, wr, dx, Z, fore, out * abs(math.cos(math.radians(abd))) + (R3 @ Z) * math.sin(math.radians(abd)))
        return {"elbow": math.degrees((el - sh).angle(wr - el))}

    def leg(self, side, spec, pel, R0):
        s, sx = ("_l", 1) if side > 0 else ("_r", -1); H = self.H; th, ca, ft, ball = "thigh" + s, "calf" + s, "foot" + s, "ball" + s
        hip = pel + R0 @ (H[th] - H["pelvis"]); a, b = self.length(th, ca), self.length(ca, ft)
        d0f = (H[ball] - H[ft]).normalized(); d0b = (H["ball_leaf" + s] - H[ball]).normalized()
        if "an" in spec:
            an = Vector((spec["an"][0] * sx, spec["an"][1], spec["an"][2]))
            turn = rz(spec.get("turn", 0) * sx); Rf = turn @ rx(spec.get("pitch", 0))
            pole = spec.get("pole", (0.05, -1, 0.1)); pv = Vector((pole[0] * sx, pole[1], pole[2]))
            kn = two_bone(hip, an, a, b, pv)
            self.place(th, hip, -Z, -Y, kn - hip, pv); self.place(ca, kn, -Z, -Y, an - kn, pv)
            self.place(ft, an, d0f, Z, Rf @ d0f, Rf @ Z)
            Rb = turn if spec.get("flat_toes", 0) > 0.5 else Rf
            self.place(ball, self.head_of(ball), d0b, Z, Rb @ d0b, Rb @ Z)
        else:
            flex, abd, bend_ = spec["fk"]; down, fwd, out = R0 @ -Z, R0 @ -Y, R0 @ Vector((sx, 0, 0))
            d1 = down * math.cos(math.radians(flex)) + fwd * math.sin(math.radians(flex))
            u = (d1 * math.cos(math.radians(abd)) + out * math.sin(math.radians(abd))).normalized()
            fw = fwd - u * fwd.dot(u)
            if fw.length < 0.2: fw = (R0 @ Z) - u * (R0 @ Z).dot(u)
            fw.normalize(); shin = u * math.cos(math.radians(bend_)) - fw * math.sin(math.radians(bend_))
            kn = hip + u * a; an = kn + shin * b
            self.place(th, hip, -Z, -Y, u, fw); self.place(ca, kn, -Z, -Y, shin, fw)
            R = frame(shin, -fw) @ frame(-Z, Y).transposed()
            self.place(ft, an, d0f, Z, R @ d0f, R @ Z); self.place(ball, self.head_of(ball), d0b, Z, R @ d0b, R @ Z)
        return {"knee": math.degrees((kn - hip).angle(an - kn))}

    def pose(self, p):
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
            Rf = rz(l.get("turn", 0) * sx) @ rx(l.get("pitch", 0)); c = CONTACT[l.get("kind", "flat")]
            off = Rf @ c
            pose[n] = {"an": (l["at"][0] - off.x * sx, l["at"][1] - off.y, l["at"][2] - off.z), "pitch": l.get("pitch", 0),
                       "turn": l.get("turn", 0), "pole": l.get("pole", (0.05, -1, 0.1)), "flat_toes": 1.0 if l.get("kind") == "toe" else 0.0,
                       "lift": l.get("lift", 0)}
    return pose

def sample(keys, u):
    """keys: [(phase 0..1, pose)], the first at 0; the last eases back into the first. A limb target in the arriving
    key may carry "lift": metres of arc added on the way there."""
    ks = [(t, anchored(p)) for t, p in keys]; ks.append((1.0, ks[0][1]))
    for (ta, a), (tb, b) in zip(ks, ks[1:]):
        if ta <= u <= tb:
            v = ease((u - ta) / (tb - ta)) if tb > ta else 1.0
            p = mix(a, b, v)
            for n in ("leg", "legL", "legR", "arm", "armL", "armR"):
                lift = b.get(n, {}).get("lift", 0)
                at = "an" if "an" in p.get(n, {}) else "at"
                if lift and at in p[n]: p[n] = dict(p[n], **{at: (p[n][at][0], p[n][at][1], p[n][at][2] + lift * math.sin(math.pi * v))})
            return p
    return anchored(keys[0][1])
