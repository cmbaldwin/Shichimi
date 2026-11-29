"""Stage 2 (Blender): MediaPipe npz -> keyframed Quaternius mannequin + check render.
usage: Blender -b -P solve.py -- clip.npz out_dir [--render]
Pure FK from limb directions (no depsgraph updates): every bone gets a world delta rotation Delta_b, then
q_basis = Qrest^-1 * Delta_parent^-1 * Delta_b * Qrest."""
import bpy, sys, math, numpy as np
from mathutils import Vector, Quaternion, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
npz, out = argv[0], argv[1]
D = np.load(npz); world, img, fps = D["world"], D["img"], float(D["fps"])
N = len(world)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/Users/cody/Dev/shichimi/app/assets/models/mannequin.glb")
A = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o.name == "Icosphere": bpy.data.objects.remove(o)
B = A.data.bones
rest_q = {b.name: b.matrix_local.to_quaternion() for b in B}
head0 = {b.name: Vector(b.head_local) for b in B}
dir0 = {b.name: (Vector(b.tail_local) - Vector(b.head_local)).normalized() for b in B}
length = {b.name: (Vector(b.tail_local) - Vector(b.head_local)).length for b in B}

# ---- landmarks -> world space: X right, Y away from camera, Z up (character rests facing -Y = toward the camera)
Wd = np.stack([world[:, :, 0], world[:, :, 2], -world[:, :, 1]], -1)
LM = dict(nose=0, eyeL=2, eyeR=5, earL=7, earR=8, shL=11, shR=12, elL=13, elR=14, wrL=15, wrR=16, pinL=17, pinR=18,
          idxL=19, idxR=20, thL=21, thR=22, hipL=23, hipR=24, knL=25, knR=26, anL=27, anR=28, heL=29, heR=30, toL=31, toR=32)
def lm(name): return Wd[:, LM[name]]
seglen = lambda a, b: np.median(np.linalg.norm(lm(a) - lm(b), axis=1))
S = (length["thigh_l"] + length["calf_l"]) / (seglen("hipL", "knL") + seglen("knL", "anL"))   # rig metres per MediaPipe metre
Wd = Wd * S

# ---- root placement from image coordinates (fixed camera): metres per image unit from the most in-plane limbs
I2 = img.copy()
def len2(a, b): return np.linalg.norm(I2[:, LM[a]] - I2[:, LM[b]], axis=1)
def len3(a, b): return np.linalg.norm(lm(a) - lm(b), axis=1)
ratios = np.concatenate([len3(a, b) / np.maximum(len2(a, b), 1e-3) for a, b in
                         (("hipL", "knL"), ("knL", "anL"), ("shL", "elL"), ("elL", "wrL"), ("shR", "elR"), ("elR", "wrR"), ("hipR", "knR"), ("knR", "anR"))])
mpu = float(np.percentile(ratios, 10))          # smallest metres/unit = most in-plane
low = np.maximum.reduce([I2[:, LM[k], 1] for k in ("heL", "heR", "toL", "toR", "anL", "anR", "wrL", "wrR")])
ground_y = float(np.percentile(low, 97))
hipc_img = (I2[:, LM["hipL"]] + I2[:, LM["hipR"]]) / 2
hipc3 = (lm("hipL") + lm("hipR")) / 2
root_xz = np.stack([hipc_img[:, 0] * mpu, (ground_y - hipc_img[:, 1]) * mpu], -1)   # X, Z of hip centre

unit = lambda v: v / (np.linalg.norm(v) or 1)
def V(a): return Vector(a)

def frame_q(left, up):
    """world rotation Delta taking rest axes (left=+X, back=+Y, up=+Z) onto the given left/up."""
    left = Vector(unit(left)); up = Vector(unit(up)); up = (up - left * up.dot(left)).normalized()
    back = up.cross(left)
    return Matrix((left, back, up)).transposed().to_quaternion()

def aim(name, u, hinge0, n):
    """swing rest direction -> u, then twist so rest hinge axis hinge0 lies on plane normal n."""
    u = Vector(u).normalized(); q1 = dir0[name].rotation_difference(u)
    if n is None: return q1
    h = q1 @ Vector(hinge0); n = Vector(n)
    h = (h - u * h.dot(u)); n = (n - u * n.dot(u))
    if h.length < 1e-6 or n.length < 1e-6: return q1
    h.normalize(); n.normalize()
    ang = math.atan2(u.dot(h.cross(n)), h.dot(n))
    return Quaternion(u, ang) @ q1

PARENT = {b.name: (b.parent.name if b.parent else None) for b in B}
ORDER = [b.name for b in B]   # glTF import keeps parents before children
A.animation_data_create()
for pb in A.pose.bones: pb.rotation_mode = "QUATERNION"
bpy.context.scene.render.fps = int(round(fps))
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, N

prev_n = {}
def hinge(key, u, l):
    n = np.cross(u, l)
    if np.linalg.norm(n) < 0.15 * np.linalg.norm(u) * np.linalg.norm(l) or (key in prev_n and np.dot(n, prev_n[key]) < 0 and np.linalg.norm(n) < 0.3):
        return prev_n.get(key)
    n = unit(n)
    if key in prev_n and np.dot(n, prev_n[key]) < 0: pass   # genuine reversal (hyperextension) is kept; fix in QA if seen
    prev_n[key] = n; return n

def solve_frame(f):
    P = lambda k: Wd[f, LM[k]]
    hipC = (P("hipL") + P("hipR")) / 2; shC = (P("shL") + P("shR")) / 2
    Dl = {"root": Quaternion()}
    Dl["pelvis"] = frame_q(P("hipL") - P("hipR"), shC - hipC)
    chest = frame_q(P("shL") - P("shR"), shC - hipC)
    Dl["spine_01"] = Dl["pelvis"].slerp(chest, 0.33); Dl["spine_02"] = Dl["pelvis"].slerp(chest, 0.66); Dl["spine_03"] = chest
    earC = (P("earL") + P("earR")) / 2
    headq = frame_q(P("earL") - P("earR"), earC - shC)
    Dl["neck_01"] = chest.slerp(headq, 0.5); Dl["Head"] = headq
    info = {}
    for s, side in (("l", "L"), ("r", "R")):
        sh, el, wr = P("sh" + side), P("el" + side), P("wr" + side)
        hi, kn, an = P("hip" + side), P("kn" + side), P("an" + side)
        u, l = el - sh, wr - el
        n_arm = hinge("arm" + s, u, l)
        Dl["clavicle_" + s] = chest
        Dl["upperarm_" + s] = aim("upperarm_" + s, u, (0, 0, 1), n_arm)
        Dl["lowerarm_" + s] = aim("lowerarm_" + s, l, (0, 0, 1), n_arm)
        fing = (P("idx" + side) + P("pin" + side)) / 2 - wr
        Dl["hand_" + s] = aim("hand_" + s, fing, (0, 0, 1), n_arm)
        tu, tl = kn - hi, an - kn
        n_leg = hinge("leg" + s, tu, tl)
        Dl["thigh_" + s] = aim("thigh_" + s, tu, (1, 0, 0), n_leg)
        Dl["calf_" + s] = aim("calf_" + s, tl, (1, 0, 0), n_leg)
        foot = P("to" + side) - P("he" + side)
        Dl["foot_" + s] = aim("foot_" + s, foot, (1, 0, 0), n_leg)
        Dl["ball_" + s] = Dl["foot_" + s]; Dl["ball_leaf_" + s] = Dl["foot_" + s]
        info[s] = dict(n_arm=n_arm, n_leg=n_leg, foot=foot, fing=fing)
    for b in ORDER:
        if b not in Dl: Dl[b] = Dl.get(PARENT[b], Quaternion()) if PARENT[b] else Quaternion()
    return Dl, info

def fk(Dl, H):
    """world head/tail of every bone."""
    hd, tl = {}, {}
    for b in ORDER:
        par = PARENT[b]
        hd[b] = H if b == "pelvis" else (hd[par] + Dl[par] @ (head0[b] - head0[par]) if par else head0[b])
        tl[b] = hd[b] + Dl[b] @ (dir0[b] * length[b])
    return hd, tl

SOL = [solve_frame(f) for f in range(N)]
HIP0 = [Vector((root_xz[f, 0], 0.0, root_xz[f, 1])) - (head0["pelvis"] - head0["pelvis"]) for f in range(N)]
Hs = [Vector(h) for h in HIP0]

# ---- contact flags from the video: point is on the ground if it is within 4 cm of the ground line and not moving
def low_y(keys): return np.max([I2[:, LM[k], 1] for k in keys], axis=0)      # image y grows downward
def speed(keys):
    c = np.mean([I2[:, LM[k], :] for k in keys], axis=0) * mpu
    v = np.linalg.norm(np.gradient(c, axis=0), axis=1) * fps
    return np.convolve(np.pad(v, 2, mode="edge"), np.ones(5) / 5, "valid")
CONTACT = {}
VIS = D["vis"]
for key, lms in (("foot_l", ("heL", "toL")), ("foot_r", ("heR", "toR")), ("hand_l", ("wrL",)), ("hand_r", ("wrR",))):
    clear = (ground_y - low_y(lms)) * mpu
    base = float(np.percentile(clear, 3))                  # this landmark's own resting height (foot_index sits above the sole)
    still = speed(lms) < 0.25
    CONTACT[key] = (base < 0.12) & (clear < base + 0.03) & still
    CONTACT[key + "_vis"] = float(np.mean([VIS[:, LM[k]].mean() for k in lms]))
for a_, b_ in (("hand_l", "hand_r"), ("foot_l", "foot_r")):   # an occluded limb on the far side mirrors the visible one
    for x, y in ((a_, b_), (b_, a_)):
        if CONTACT[x + "_vis"] < 0.5 and CONTACT[y + "_vis"] >= 0.5: CONTACT[x] = CONTACT[y].copy()
for k in [k for k in CONTACT if k.endswith("_vis")]: del CONTACT[k]
def runs(flag):
    out, i = [], 0
    while i < len(flag):
        if flag[i]:
            j = i
            while j + 1 < len(flag) and flag[j + 1]: j += 1
            if j - i >= 3: out.append((i, j))
            i = j + 1
        else: i += 1
    return out

# ---- pass 1: floor. lowest contact-flagged point is put on z = 0; nothing may sink below it.
def points(hd, tl):
    return {"ball_l": tl["foot_l"].z - 0.015, "ballr": tl["foot_r"].z - 0.015, "ankl": hd["foot_l"].z - 0.07, "ankr": hd["foot_r"].z - 0.07,
            "hand_l": hd["hand_l"].z - 0.03, "hand_r": hd["hand_r"].z - 0.03,
            "knee_l": hd["calf_l"].z - 0.06, "knee_r": hd["calf_r"].z - 0.06, "elb_l": hd["lowerarm_l"].z - 0.05, "elb_r": hd["lowerarm_r"].z - 0.05,
            "head": tl["Head"].z - 0.1, "pelvis": hd["pelvis"].z - 0.1}
dz = np.zeros(N)
for f in range(N):
    hd, tl = fk(SOL[f][0], Hs[f]); pts = points(hd, tl)
    low = min(pts.values())
    contact_vals = []
    for key, names in (("foot_l", ("ball_l", "ankl")), ("foot_r", ("ballr", "ankr")), ("hand_l", ("hand_l",)), ("hand_r", ("hand_r",))):
        if CONTACT[key][f]: contact_vals.append(min(pts[n] for n in names))
    dz[f] = -min(contact_vals) if contact_vals else (-low if low < 0 else 0.0)
    if contact_vals: dz[f] = -min(contact_vals)
    dz[f] = max(dz[f], -low)                              # never below the floor
for f in range(N): Hs[f] = Hs[f] + Vector((0, 0, dz[f]))
print("floor shift range", dz.min(), dz.max(), "contact frames", {k: int(v.sum()) for k, v in CONTACT.items()})

# ---- pass 2: pin planted hands and feet in XY (no sliding) and keep them flat. two-bone IK per limb.
def two_bone(root, target, l1, l2, pole):
    d = target - root; dist = min(max(d.length, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4); dn = d.normalized()
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist); h = math.sqrt(max(l1 * l1 - a * a, 0))
    pp = pole - dn * pole.dot(dn)
    pp = pp.normalized() if pp.length > 1e-6 else Vector((0, -1, 0))
    return root + dn * a + pp * h
LIMB = {"foot_l": ("thigh_l", "calf_l", "foot_l"), "foot_r": ("thigh_r", "calf_r", "foot_r"),
        "hand_l": ("upperarm_l", "lowerarm_l", "hand_l"), "hand_r": ("upperarm_r", "lowerarm_r", "hand_r")}
slide_before = slide_after = 0.0
def heel_raised(f, side):                                  # heel clearly above the toe in the video -> foot is on its toes
    return (I2[f, LM["he" + side], 1] - I2[f, LM["to" + side], 1]) * -mpu > 0.04
for key, (ub, lb, eb) in LIMB.items():
    foot = key.startswith("foot"); sd = key[-1]; side = sd.upper()
    for (i, j) in runs(CONTACT[key]):
        pt = (lambda f: fk(SOL[f][0], Hs[f])[1][eb]) if foot else (lambda f: fk(SOL[f][0], Hs[f])[0][eb])   # ball joint / wrist
        eff = [pt(f) for f in range(i, j + 1)]
        tgt = Vector((np.median([e.x for e in eff]), np.median([e.y for e in eff]), 0))
        slide_before += float(np.ptp([e.x for e in eff]))
        for f in range(i, j + 1):
            Dl, info = SOL[f]; hd, tl = fk(Dl, Hs[f])
            cur = tl[eb] if foot else hd[eb]
            w = min(1.0, (f - i + 1) / 3, (j - f + 1) / 3)
            T = cur.lerp(Vector((tgt.x, tgt.y, cur.z)), w)
            if foot:
                if not heel_raised(f, side):                                # flat foot: sole on the floor, toes along the heading
                    h = Vector((info[sd]["foot"][0], info[sd]["foot"][1], 0))
                    h = h.normalized() if h.length > 1e-6 else Vector((0, -1, 0))
                    q = aim(eb, Vector((h.x, h.y, -0.5)).normalized(), (1, 0, 0), None)
                    Dl[eb] = q
                    for nm in ("ball_", "ball_leaf_"): Dl[nm + sd] = q
                else:                                                       # on the toes: observed foot, toes flat on the floor
                    h = Vector((info[sd]["foot"][0], info[sd]["foot"][1], 0))
                    h = h.normalized() if h.length > 1e-6 else Vector((0, -1, 0))
                    for nm in ("ball_", "ball_leaf_"): Dl[nm + sd] = aim(nm + sd, h, (1, 0, 0), None)
                ankle_T = T - Dl[eb] @ (dir0[eb] * length[eb])
            else:
                ankle_T = T
            mid = two_bone(hd[ub], ankle_T, length[ub], length[lb], hd[lb] - hd[ub])
            u, l = mid - hd[ub], ankle_T - mid
            n = Vector(np.cross(np.array(u), np.array(l)));  n = n if n.length > 1e-6 else None
            hinge0 = (1, 0, 0) if foot else (0, 0, 1)
            Dl[ub] = aim(ub, u, hinge0, n); Dl[lb] = aim(lb, l, hinge0, n)
            if not foot:                                                    # palm flat, fingers along the original heading
                fg = info[sd]["fing"]; h = Vector((fg[0], fg[1], 0))
                h = h.normalized() if h.length > 1e-6 else Vector((0, -1, 0))
                Dl[eb] = aim(eb, h, (0, 0, 1), None)
            for b in ORDER:
                if b not in LIMB[key] and PARENT[b] == eb and not b.startswith("ball"): Dl[b] = Dl[eb]
        eff2 = [pt(f) for f in range(i, j + 1)]
        slide_after += float(np.ptp([e.x for e in eff2]))
print("planted-effector x travel (m): before", round(slide_before, 3), "after", round(slide_after, 3))

# ---- fingers: flat+spread when the hand presses the floor, relaxed curl otherwise (blend by smoothed contact)
def gsmooth(v, sig=3.0):
    r = int(sig * 3); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    return np.convolve(np.pad(v, r, mode="edge"), k, "valid")
FLAT = {"01": 4, "02": 6, "03": 4}; RELAX = {"01": 18, "02": 32, "03": 22}
SPREAD = {"index": 5, "middle": 0, "ring": -5, "pinky": -11}
THUMB_FLAT = (28, 8); THUMB_RELAX = (14, 22)          # (abduction, curl) degrees
def rot(axis, deg): return Quaternion(Vector(axis), math.radians(deg))
for sd in ("l", "r"):
    sg = 1 if sd == "l" else -1                       # left bones run +X, right bones -X
    wt = gsmooth(CONTACT["hand_" + sd].astype(float))
    for f in range(N):
        Dl = SOL[f][0]; w = float(wt[f])
        for fn in ("index", "middle", "ring", "pinky"):
            prev = Dl["hand_" + sd]
            for k in ("01", "02", "03"):
                nm = f"{fn}_{k}_{sd}"
                if nm not in Dl: continue
                curl = FLAT[k] * w + RELAX[k] * (1 - w)
                loc = rot((0, 1, 0), sg * curl)                       # curl toward the palm side (-Z)
                if k == "01": loc = rot((0, 0, 1), -sg * SPREAD[fn] * w) @ loc
                Dl[nm] = prev @ loc; prev = Dl[nm]
        prev = Dl["hand_" + sd]
        for k, (ab, cu) in zip(("01", "02", "03"), ((THUMB_FLAT[0] * w + THUMB_RELAX[0] * (1 - w), THUMB_FLAT[1] * w + THUMB_RELAX[1] * (1 - w)), (0, THUMB_FLAT[1] * w + THUMB_RELAX[1] * (1 - w)), (0, 10))):
            nm = f"thumb_{k}_{sd}"
            if nm not in Dl: continue
            Dl[nm] = prev @ (rot((0, 0, 1), sg * ab) @ rot((0, 1, 0), sg * cu)); prev = Dl[nm]

for f in range(N):
    Dl = SOL[f][0]
    for b in ORDER:
        pb = A.pose.bones[b]; qr = rest_q[b]
        dp = Dl[PARENT[b]] if PARENT[b] else Quaternion()
        pb.rotation_quaternion = qr.inverted() @ dp.inverted() @ Dl[b] @ qr
        pb.keyframe_insert("rotation_quaternion", frame=f + 1)
    pb = A.pose.bones["pelvis"]; pb.location = rest_q["pelvis"].inverted() @ (Hs[f] - head0["pelvis"])
    pb.keyframe_insert("location", frame=f + 1)

# ---- scene: floor, camera matching the crop, light, workbench
sc = bpy.context.scene
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0)); bpy.context.object.name = "Floor"
cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = mpu
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.5 * mpu, -6, (ground_y - 0.5) * mpu); cam.rotation_euler = (math.pi / 2, 0, 0)
sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x = sc.render.resolution_y = 512
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
sc.view_settings.view_transform = "Standard"
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.09, 0.1, 0.14)
sc.render.film_transparent = False
for o in bpy.data.objects:
    if o.name == "Floor": o.color = (0.12, 0.13, 0.18, 1)
    elif o.type == "MESH": o.color = (0.9, 0.75, 0.65, 1)
bpy.ops.wm.save_as_mainfile(filepath=out + "/solve.blend")
print("mpu", mpu, "ground_y", ground_y, "S", S)
if "--render" in argv:
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out + "/f_"
    bpy.ops.render.render(animation=True)
