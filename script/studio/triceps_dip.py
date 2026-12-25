"""Studio clip: chair triceps dip. Our own hand-authored motion (no third-party footage) on the repo's CC0 body,
two-bone IK with hands and heels pinned, real chair geometry, and a contact check over every frame.
usage: python triceps_dip.py OUT [--check] [--still N] [--frames A B] [--size 540] [--samples 16]
(python with the `bpy` package, or `Blender -b -P triceps_dip.py -- OUT ...`)"""
import bpy, sys, math, json, os
from mathutils import Vector, Matrix, Quaternion
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]; out = os.path.abspath(argv[0]); os.makedirs(out, exist_ok=True)
opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
SIZE, SPP = opt("--size", 540), opt("--samples", 24)
FPS, N = 30, 90
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GLB = os.path.join(ROOT, "app/assets/models/mannequin.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure, stage
HUMAN = os.environ.get("STUDIO_FIGURE") == "human"          # the lifelike figure, as in clips.py
if HUMAN: import human; A, FIG = human.build(GLB)
else: A, FIG = figure.build(GLB)
sc = bpy.context.scene
body = FIG["skin"]
for o_ in [body, FIG["shirt"], FIG["shorts"]]:
    cs = o_.modifiers.new("ease", "CORRECTIVE_SMOOTH"); cs.iterations = FIG.get("shirt_ease", 14) if o_ == FIG["shirt"] else 6; cs.factor = 0.5; cs.use_only_smooth = False; cs.use_pin_boundary = True
    if "cloth" in o_.modifiers: bpy.context.view_layer.objects.active = o_; bpy.ops.object.modifier_move_to_index(modifier="ease", index=1)
MW = A.matrix_world.copy(); MWi = MW.inverted()
REST = {b.name: MW @ b.matrix_local for b in A.data.bones}
HEAD = {n: m.translation.copy() for n, m in REST.items()}

# ---------------- chair (seat top H, front edge at y = EDGE, backrest on +Y side)
H, EDGE = 0.46, 0.10
def box(c, h): return (Vector(c), Vector(h))
BOXES = [box((0, EDGE + 0.21, H - 0.03), (0.24, 0.21, 0.03))]
for sx in (-1, 1):
    BOXES.append(box((sx * 0.205, EDGE + 0.035, (H - 0.06) / 2), (0.022, 0.022, (H - 0.06) / 2)))
    BOXES.append(box((sx * 0.205, EDGE + 0.385, (H + 0.42) / 2), (0.022, 0.022, (H + 0.42) / 2)))
BOXES.append(box((0, EDGE + 0.39, H + 0.30), (0.23, 0.018, 0.11)))

# ---------------- motion: depth 0 = arms straight, 1 = elbows about 90 degrees
def ease(u): return u * u * u * (u * (u * 6 - 15) + 10)
def depth(f):
    t = (f % N) / FPS                       # 3.0 s: 0.25 top, 1.35 down, 0.2 bottom, 1.2 up
    if t < 0.25: return 0.0
    if t < 1.60: return ease((t - 0.25) / 1.35)
    if t < 1.80: return 1.0
    return 1.0 - ease((t - 1.80) / 1.2)

def frame(d, ref):
    d = d.normalized(); r = ref - d * ref.dot(d); r.normalize()
    return Matrix((d, r, d.cross(r))).transposed()

def place(name, head, d0, r0, d, r):
    """pose bone `name`: rest axes (d0, r0) -> (d, r), head at `head` (world)."""
    R = frame(d, r) @ frame(d0, r0).transposed()
    rest = REST[name]
    M = Matrix.Translation(head) @ (R @ rest.to_3x3()).to_4x4()
    A.pose.bones[name].matrix = MWi @ M
    bpy.context.view_layer.update()
    return R

def two_bone(root, target, a, b, pole):
    v = target - root; L = min(v.length, a + b - 1e-4); u = v.normalized()
    x = (a * a - b * b + L * L) / (2 * L); h = math.sqrt(max(a * a - x * x, 0))
    p = pole - u * pole.dot(u); p.normalize()
    return root + u * x + p * h

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def pose(f):
    k = depth(f)
    pel = Vector((0, -0.052 - 0.012 * k, 0.466 - 0.152 * k))
    lean = math.radians(-4 + 3 * k)                      # negative about X = shoulders back, toward the hands
    T = Matrix.Rotation(lean, 3, "X")
    for n in ("root",):
        A.pose.bones[n].matrix = MWi @ REST[n]
    for n in ("pelvis", "spine_01", "spine_02", "spine_03"):
        head = pel + T @ (HEAD[n] - HEAD["pelvis"])
        place(n, head, Z, Y, T @ Z, T @ Y)
    neckT = Matrix.Rotation(math.radians(2 + 5 * k), 3, "X")
    for n in ("neck_01", "Head"):
        head = pel + T @ (HEAD[n] - HEAD["pelvis"])
        place(n, head, Z, Y, neckT @ Z, neckT @ Y)
    info = {}
    for s, sx in (("_l", 1), ("_r", -1)):
        # arm: shoulder follows the torso; wrist is pinned on the seat; elbow points straight back
        cl = "clavicle" + s
        chead = pel + T @ (HEAD[cl] - HEAD["pelvis"])
        shrug = Matrix.Rotation(math.radians(sx * -3 * k), 3, "Y")     # a little scapular lift at the bottom, no collapse
        d0 = (HEAD["upperarm" + s] - HEAD[cl]).normalized()
        place(cl, chead, d0, Z, shrug @ (T @ d0), T @ Z)
        sh = A.matrix_world @ A.pose.bones["upperarm" + s].head
        wr = Vector((sx * 0.20, EDGE + 0.058, H + 0.041))
        a = (HEAD["lowerarm" + s] - HEAD["upperarm" + s]).length; b = (HEAD["hand" + s] - HEAD["lowerarm" + s]).length
        el = two_bone(sh, wr, a, b, Vector((sx * 0.22, 1, 0.25)))
        dx = Vector((sx, 0, 0))
        bend_u = (el - (sh + wr) / 2); 
        if bend_u.length < 0.02: bend_u = Y.copy()
        place("upperarm" + s, sh, dx, Y, el - sh, bend_u)
        place("lowerarm" + s, el, dx, Y, wr - el, bend_u)
        place("hand" + s, wr, dx, Z, Vector((sx * 0.08, -1, -0.05)), Z)
        # fingers wrap over the front edge
        for fg in ("index", "middle", "ring", "pinky"):
            for j, ang in (("_01", 38), ("_02", 45), ("_03", 25)):
                pb = A.pose.bones.get(fg + j + s)
                if not pb: continue
                pb.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
                head = MW @ pb.head; M = MW @ pb.matrix
                axis = Vector((-1, 0, 0))              # curl about the edge: fingers turn downward
                M2 = Matrix.Translation(head) @ (Matrix.Rotation(math.radians(-ang), 3, axis) @ M.to_3x3()).to_4x4()
                pb.matrix = MWi @ M2; bpy.context.view_layer.update()
        tb1 = A.pose.bones["thumb_01" + s]; tb1.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
        h0 = MW @ tb1.head; M = MW @ tb1.matrix
        tip = (MW @ tb1.tail) - h0
        want = Vector((-sx * 0.55, -0.83, 0.05)).normalized()      # thumb lies along the seat, beside the index finger
        tb1.matrix = MWi @ (Matrix.Translation(h0) @ (tip.rotation_difference(want).to_matrix() @ M.to_3x3()).to_4x4()); bpy.context.view_layer.update()
        # leg: heel pinned on the floor, knee soft and pointing up
        hip = pel + T @ (HEAD["thigh" + s] - HEAD["pelvis"])
        an = Vector((sx * 0.13, -0.820, 0.110))
        a2 = (HEAD["calf" + s] - HEAD["thigh" + s]).length; b2 = (HEAD["foot" + s] - HEAD["calf" + s]).length
        kn = two_bone(hip, an, a2, b2, Vector((sx * 0.05, -0.2, 1)))
        dn = -Z
        place("thigh" + s, hip, dn, -Y, kn - hip, Z - Y * 0.3)
        place("calf" + s, kn, dn, -Y, an - kn, Z - Y * 0.3)
        d0f = (HEAD["ball" + s] - HEAD["foot" + s]).normalized()
        pitch = Matrix.Rotation(math.radians(-34), 3, "X")     # toes up, weight on the heel
        place("foot" + s, an, d0f, Z, pitch @ d0f, pitch @ Z)
        ball = MW @ A.pose.bones["ball" + s].head
        d0b = (HEAD["ball_leaf" + s] - HEAD["ball" + s]).normalized()
        place("ball" + s, ball, d0b, Z, pitch @ d0b, pitch @ Z)
        info[s] = {"elbow_flex": math.degrees((el - sh).angle(wr - el)), "knee_flex": math.degrees((kn - hip).angle(an - kn)),
                   "shoulder_ext": math.degrees(math.atan2((el - sh).y, -(el - sh).z))}
    return info

# ---------------- look
M_wood, M_metal = stage.mat("seat", *stage.SEAT), stage.mat("legs", *stage.LEGS)
for i, (c, h) in enumerate(BOXES):
    top = i in (0, len(BOXES) - 1)
    stage.box(c, h, 0.0, M_wood if top else M_metal, 0.015 if top else 0.008)
stage.build(math.radians(76), centre=(0.0, -0.33))

cam = bpy.data.cameras.new("cam"); cam.lens = 62
co_ = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co_); sc.camera = co_
def camera(f):                                  # slow swing and push-in that loops with the rep
    ph = 2 * math.pi * (f % N) / N
    az = math.radians(76 + 15 * math.sin(ph)); el = math.radians(12 + 3 * math.cos(ph)); r = 3.42 - 0.2 * depth(f)
    tgt = Vector((0, -0.30, 0.55 - 0.04 * depth(f)))
    co_.location = tgt + Vector((math.sin(az) * math.cos(el) * r, -math.cos(az) * math.cos(el) * r, math.sin(el) * r))
    co_.rotation_euler = (tgt - co_.location).to_track_quat("-Z", "Y").to_euler()

# ---------------- checks on the deformed mesh
import numpy as np
PARTS_ = [FIG[n] for n in ("skin", "shirt", "shorts", "socks", "hair")] + FIG["shoes"]
def verts():
    dg = bpy.context.evaluated_depsgraph_get(); V, D = [], []
    for o in PARTS_:
        ev = o.evaluated_get(dg); m = ev.to_mesh(); n = len(m.vertices)
        co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(ev.matrix_world, np.float32); V.append(co @ M[:3, :3].T + M[:3, 3])
        names = [g.name for g in o.vertex_groups]
        D += [("shoe:" if o.name.startswith("shoe") else "") + (names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "") for v in m.vertices]
        ev.to_mesh_clear()
    return np.concatenate(V), np.array(D)
def check():
    res = {"floor_cm": 0.0, "chair_cm": 0.0, "hand_drift_cm": 0.0, "foot_drift_cm": 0.0, "elbow_deg": [999, -999],
           "knee_deg": [999, -999], "shoulder_ext_deg": [999, -999], "hand_gap_cm": [99.0, -99.0], "heel_gap_cm": [99.0, -99.0], "worst": {}}
    first = {}
    for f in range(0, N, 3 if "--quick" in argv else 1):
        info = pose(f); V, D = verts()
        res["floor_cm"] = max(res["floor_cm"], float(-min(V[:, 2].min(), 0)) * 100)
        for bi, (c, h) in enumerate(BOXES):
            dep = np.min(np.array(h) - np.abs(V - np.array(c)), axis=1); i = int(dep.argmax())
            if dep[i] * 100 > res["chair_cm"]:
                res["chair_cm"] = float(dep[i]) * 100
                res["worst"] = {"frame": f, "box": bi, "bone": str(D[i]), "at": [round(float(x), 3) for x in V[i]]}
        for s_ in ("_l", "_r"):
            hand = V[(D == "hand" + s_) & (np.abs(V[:, 0]) < 0.24) & (V[:, 1] > EDGE)][:, 2] - H
            heel = V[np.char.startswith(D, "shoe:") & ((V[:, 0] > 0) == (s_ == "_l"))][:, 2]
            for key, vals in (("hand_gap_cm", hand), ("heel_gap_cm", heel)):
                g = float(vals.min()) * 100 if len(vals) else 99.0
                res[key] = [min(res[key][0], g), max(res[key][1], g)]
        for nm in ("hand_l", "hand_r", "foot_l", "foot_r"):
            p = MW @ A.pose.bones[nm].head; first.setdefault(nm, p.copy())
            key = nm.split("_")[0] + "_drift_cm"; res[key] = max(res[key], (p - first[nm]).length * 100)
        for s in info.values():
            for key, src in (("elbow_deg", "elbow_flex"), ("knee_deg", "knee_flex"), ("shoulder_ext_deg", "shoulder_ext")):
                res[key] = [min(res[key][0], s[src]), max(res[key][1], s[src])]
    for k, v in list(res.items()):
        if isinstance(v, float): res[k] = round(v, 2)
        elif isinstance(v, list): res[k] = [round(x, 1) for x in v]
    return res

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.adaptive_threshold = 0.03; sc.render.use_persistent_data = True
if HUMAN:                                                    # skin and hair are costly: fewer bounces
    sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = sc.cycles.glossy_bounces = 1; sc.cycles.use_light_tree = False
sc.render.resolution_x = sc.render.resolution_y = SIZE; sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"

def shot(f, path):
    pose(f); camera(f)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

if "--check" in argv:
    print("CHECK " + json.dumps(check()))
elif "--still" in argv:
    shot(opt("--still", 0), f"{out}/still.png")
else:
    a, b = (int(argv[argv.index("--frames") + 1]), int(argv[argv.index("--frames") + 2])) if "--frames" in argv else (0, N)
    for f in range(a, b): shot(f, f"{out}/f_{f:04d}.png")
