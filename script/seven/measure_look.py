"""Measure Seven's look from a fitted clip: part colours, waistband/hem heights, hair thickness.
usage (sam venv): python script/seven/measure_look.py clip.mov fit_dir   (fit_dir needs verts.npy, cam.json, fit.npz)
Projects the fitted body into the source frames (z-buffer visibility) and reads the source pixels under it. Prints
sRGB part colours, garment cut heights on the neutral MHR rest mesh, and the hair shell thickness; paste into outfit.json."""
import sys, json, numpy as np, cv2, torch
from mhr.mhr import MHR

clip, fit = sys.argv[1], sys.argv[2]
Vw = np.load(f"{fit}/verts.npy"); cam = json.load(open(f"{fit}/cam.json")); fz = np.load(f"{fit}/fit.npz")
RW, ORG, F, W, H, ST = fz["RW"], fz["ORG"], cam["focal_px"], cam["width"], cam["height"], cam.get("start", 0)
if "%" in clip: ST = 0                                              # our own render (f_%04d.png) starts at the loop start
m = MHR.from_files(device=torch.device("cpu"), lod=1); ch = m.character; JN = ch.skeleton.joint_names
with torch.no_grad(): v0, sk = m(torch.zeros(1, 45), torch.zeros(1, 204), torch.zeros(1, 72))
VR = v0[0].numpy() / 100; J = sk[0, :, :3].numpy() / 100; y = VR[:, 1]
ix, w = np.asarray(ch.skin_weights.index), np.asarray(ch.skin_weights.weight)
dom = np.array([JN[i] for i in ix[np.arange(len(VR)), w.argmax(1)]])
trunk = np.char.startswith(dom, "c_spine") | (dom == "root")
thigh = np.char.startswith(dom, "l_upleg") | np.char.startswith(dom, "r_upleg")
head = np.char.startswith(dom, "c_head")
eye_y = J[JN.index("l_eye"), 1]

cap = cv2.VideoCapture(clip); frames = []
while True:
    ok, fr = cap.read()
    if not ok: break
    frames.append(cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), (int(W), int(H))))
S = {k: [] for k in ("idx", "rgb")}; hair_t = []
for fi in range(0, min(len(Vw), len(frames) - ST), 6):
    v = Vw[fi] @ RW + ORG; uv = np.stack([F * v[:, 0] / v[:, 2] + W / 2, F * v[:, 1] / v[:, 2] + H / 2], 1)
    ui = np.clip(uv.astype(int), 0, [W - 1, H - 1]); zb = np.full((H // 2 + 1, W // 2 + 1), np.inf)
    np.minimum.at(zb, (ui[:, 1] // 2, ui[:, 0] // 2), v[:, 2])
    vis = np.flatnonzero(v[:, 2] < zb[ui[:, 1] // 2, ui[:, 0] // 2] + 0.01)
    img = frames[ST + fi]; S["idx"].append(vis); S["rgb"].append(img[ui[vis, 1], ui[vis, 0]])
    bg = np.median(np.concatenate([img[:8].reshape(-1, 3), img[-8:].reshape(-1, 3)]), 0)
    fg = np.abs(img.astype(int) - bg).sum(-1) > 40
    hc = uv[np.flatnonzero(head)].mean(0)                          # head centre in the image
    hv = np.flatnonzero(head & (y > eye_y + 0.04))                  # crown vertices: how far does the source reach past them?
    for q, z in zip(uv[hv][::5], v[hv, 2][::5]):
        r = (q - hc) / (np.linalg.norm(q - hc) + 1e-6); d = 0         # march outward, radially from the head centre
        while d < 60:
            p = (q + (d + 1) * r).astype(int)
            if not (0 <= p[0] < W and 0 <= p[1] < H) or not fg[p[1], p[0]]: break
            d += 1
        hair_t.append(d * z / F)
idx = np.concatenate(S["idx"]); rgb = np.concatenate(S["rgb"]).astype(float)
def med(sel): return np.median(rgb[sel], 0)
skin = med(np.isin(idx, np.flatnonzero(np.char.startswith(dom, "l_lowarm") | np.char.startswith(dom, "r_lowarm") | np.char.startswith(dom, "l_lowleg") | np.char.startswith(dom, "r_lowleg"))))
shirt = med(np.isin(idx, np.flatnonzero(trunk & (y > 1.2) & (y < 1.35))))
shorts = med(np.isin(idx, np.flatnonzero(thigh & (y > 0.75) & (y < 0.85))))
hair = med(np.isin(idx, np.flatnonzero(head & (y > eye_y + 0.06))))
cols = {"skin": skin, "shirt": shirt, "shorts": shorts, "hair": hair}
lab = np.argmin(np.stack([np.linalg.norm(rgb - c, axis=1) for c in cols.values()], 1), 1)   # 0 skin 1 shirt 2 shorts 3 hair
def cut(sel, above, below):
    s = np.isin(idx, np.flatnonzero(sel)) & np.isin(lab, [above, below]); ys = y[idx[s]]; ls = lab[s]
    ts = np.linspace(ys.min(), ys.max(), 200)
    err = [((ys < t) & (ls == above)).sum() + ((ys >= t) & (ls == below)).sum() for t in ts]
    return float(ts[int(np.argmin(err))])
print("sRGB:", {k: [int(x) for x in c] for k, c in cols.items()})
print("waist (shirt over shorts, rest y):", round(cut(trunk, 1, 2), 3))
print("hem (shorts over skin, rest y):", round(cut(thigh, 2, 0), 3))
print("hair thickness above crown (m): median", round(float(np.median(hair_t)), 3), "p75", round(float(np.percentile(hair_t, 75)), 3))
