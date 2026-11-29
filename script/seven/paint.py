"""Stage 2b: per-vertex part labels from the source video -> colours. usage: python paint.py clip.mov fit_dir
Projects every vertex into the source frames (fit camera, front-facing + z-buffer visibility), takes the median colour
it sees, classifies it as shirt / shorts / skin / hair by nearest reference colour, cleans the labels on the mesh
(neighbour majority), and writes labels.npy + colors.npy (linear RGB, our palette). The same projection is the path
for putting a user's photo on the model later."""
import sys, json, numpy as np, cv2

clip, fit = sys.argv[1], sys.argv[2]
Vw = np.load(f"{fit}/verts.npy"); faces = np.load(f"{fit}/faces.npy"); cam = json.load(open(f"{fit}/cam.json"))
fz = np.load(f"{fit}/fit.npz"); RW, ORG = fz["RW"], fz["ORG"]
F, W, H = cam["focal_px"], cam["width"], cam["height"]
NV = Vw.shape[1]
REF = {"shirt": (37, 190, 195), "shorts": (243, 217, 219), "skin": (250, 203, 162), "hair": (131, 86, 53)}
# ponytail: palette is fixed here; per-category shirt colours / user outfits become a render-time choice from labels.npy
PAL = {"shirt": (0.04, 0.55, 0.58), "shorts": (0.80, 0.78, 0.80), "skin": (0.93, 0.62, 0.45), "hair": (0.18, 0.09, 0.04)}
names = list(REF)

cap = cv2.VideoCapture(clip); frames = []
while True:
    ok, fr = cap.read()
    if not ok: break
    frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
samples = [[] for _ in range(NV)]
ST = cam.get("start", 0)                                     # verts frame 0 = source frame ST (loop start)
for fi in range(0, min(len(frames) - ST, len(Vw)), 4):
    v = (Vw[fi] @ RW) + ORG                                   # back to camera (OpenCV) coords
    uv = np.stack([F * v[:, 0] / v[:, 2] + W / 2, F * v[:, 1] / v[:, 2] + H / 2], -1)
    fn = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    vn = np.zeros_like(v); np.add.at(vn, faces.reshape(-1), np.repeat(fn, 3, 0)); vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    facing = (vn * v).sum(1) / np.linalg.norm(v, axis=1) < -0.25
    ui = np.clip(uv.astype(int), 0, [W - 1, H - 1]); zb = np.full((H // 3 + 1, W // 3 + 1), np.inf)
    np.minimum.at(zb, (ui[:, 1] // 3, ui[:, 0] // 3), v[:, 2])
    vis = np.flatnonzero(facing & (v[:, 2] < zb[ui[:, 1] // 3, ui[:, 0] // 3] + 0.015))
    px = frames[ST + fi][ui[vis, 1], ui[vis, 0]]
    for i, p in zip(vis, px): samples[i].append(p)
ref = np.array([REF[n] for n in names], float)
lab = np.full(NV, -1)
for i, s in enumerate(samples):
    if len(s) >= 2:
        c = np.median(np.array(s, float), 0)
        d = np.linalg.norm(ref - c, axis=1)
        if d.min() < 80: lab[i] = int(np.argmin(d))           # background / shadow colours stay unknown
adj = [set() for _ in range(NV)]
for a, b, c in faces: adj[a] |= {b, c}; adj[b] |= {a, c}; adj[c] |= {a, b}
adj = [np.array(list(s)) for s in adj]
for it in range(60):                                          # fill unknowns, then majority-smooth the borders
    new = lab.copy()
    for i in range(NV):
        nb = lab[adj[i]]; nb = nb[nb >= 0]
        if len(nb) == 0: continue
        cnt = np.bincount(nb, minlength=len(names))
        if lab[i] < 0 or (it >= 40 and cnt.max() > len(nb) * 0.6): new[i] = int(np.argmax(cnt))
    lab = new
lab[lab < 0] = names.index("skin")
# region priors (dominant skinning joint): hair only on the head, the tank top on the torso, shorts on pelvis/thighs
import torch
from mhr.mhr import MHR
ch = MHR.from_files(device=torch.device("cpu"), lod=1).character; JN = ch.skeleton.joint_names
ix_, w_ = np.asarray(ch.skin_weights.index), np.asarray(ch.skin_weights.weight)
dom = np.array([JN[i] for i in ix_[np.arange(NV), w_.argmax(1)]])
region = np.where(np.char.startswith(dom, "c_head") | np.char.startswith(dom, "c_jaw") | np.char.startswith(dom, "c_neck") | np.char.endswith(dom, "eye"), "head",
         np.where(np.char.startswith(dom, "c_spine") | np.char.endswith(dom, "clavicle"), "torso",
         np.where((dom == "root") | np.char.startswith(dom, "l_upleg") | np.char.startswith(dom, "r_upleg"), "hips", "limb")))
allowed = {"head": ("hair", "skin"), "torso": ("shirt", "skin", "shorts"), "hips": ("shorts", "skin", "shirt"), "limb": ("skin",)}
_v, _sk = MHR.from_files(device=torch.device("cpu"), lod=1)(torch.zeros(1, 45), torch.zeros(1, 204), torch.zeros(1, 72))
eye_y = float(_sk[0, JN.index("l_eye"), 1]) / 100
region[(region == "head") & (_v[0, :, 1].numpy() / 100 < eye_y)] = "face"          # short hair: scalp above the eye line
allowed["face"] = ("skin",)
for r, ok in allowed.items():
    bad = (region == r) & ~np.isin(lab, [names.index(n) for n in ok]); lab[bad] = names.index("skin")

# ---- clean garment masks on the rest mesh: straight waistband and hem (heights learned from the projected labels),
# tank-top neckline/armholes from mesh-smoothed labels, hair = scalp above the eye line. Soft 0..1 per vertex; the
# shader sharpens them, so borders run straight through triangles instead of stepping along mesh edges.
VR = _v[0].numpy() / 100                                       # rest pose, y up, z forward
y = VR[:, 1]; I = {n: names.index(n) for n in names}
def cut(sel, above, below):
    """height that best separates label `above` (higher) from `below` among vertices `sel`."""
    ys = np.sort(np.unique(np.round(y[sel], 3))); best = (1e9, None)
    for t in ys[::3]:
        err = ((y[sel] < t) & (lab[sel] == I[above])).sum() + ((y[sel] >= t) & (lab[sel] == I[below])).sum()
        if err < best[0]: best = (err, t)
    return best[1]
trunk = np.isin(region, ["torso", "hips"]); thigh = np.char.startswith(dom, "l_upleg") | np.char.startswith(dom, "r_upleg") | (dom == "root")
waist = cut(trunk & np.isin(lab, [I["shirt"], I["shorts"]]), "shirt", "shorts")
hem = cut(thigh & np.isin(lab, [I["shorts"], I["skin"]]), "shorts", "skin")
print(f"waistband at {waist:.3f} m, shorts hem at {hem:.3f} m (rest pose)")
ss = lambda x, w=0.006: np.clip(0.5 + x / (2 * w), 0, 1)       # soft step across a few mm
shorts = ss(waist - y) * ss(y - hem) * (trunk | thigh)
top = (lab == I["shirt"]).astype(float) * np.isin(region, ["torso", "hips"])
for _ in range(25):                                            # smooth the neckline/armholes along the surface
    top = np.array([top[i] * 0.4 + top[adj[i]].mean() * 0.6 for i in range(NV)]) * np.isin(region, ["torso", "hips"])
shirt = np.clip(top, 0, 1) * ss(y - waist)
hz = float(_sk[0, JN.index("c_head"), 2]) / 100
hair = (region == "head") * np.maximum(ss(y - (eye_y + 0.035), 0.008), ss(hz - 0.03 - VR[:, 2], 0.01) * ss(y - (eye_y - 0.04), 0.008))
np.save(f"{fit}/masks.npy", np.stack([shirt, shorts, hair], 1).astype(np.float32))      # order: shirt, shorts, hair
lab = np.full(NV, I["skin"]); lab[shorts > 0.5] = I["shorts"]; lab[shirt > 0.5] = I["shirt"]; lab[hair > 0.5] = I["hair"]
print({n: int((lab == k).sum()) for k, n in enumerate(names)})
np.save(f"{fit}/labels.npy", lab.astype(np.int8))
col = np.array([PAL[n] for n in names], np.float32)[lab]
np.save(f"{fit}/colors.npy", col)
