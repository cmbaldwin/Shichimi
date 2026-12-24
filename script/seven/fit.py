"""Stage 2: SAM 3D Body per-frame MHR estimates -> one smooth, grounded, silhouette-matched motion for the whole clip.
usage (sam venv): python script/seven/fit.py clip.mov sam.npz out_dir
Writes out_dir/fit.npz (MHR params at the clip's fps, world transform, contacts) plus the render inputs
out_dir/verts.npy (frames x V x 3 world metres, floor z=0), faces.npy, cam.json (colours: paint.py).

Camera coords are OpenCV (x right, y down, z forward), focal = SAM's default (image diagonal). Optimised jointly over
all frames: SAM's projected vertices (prior), source silhouette (vertices outside the mask + mask contour coverage),
joint limits, acceleration of every DOF and of the root, floor (nothing below z=0) and contacts (vertices that rest on
the floor sit exactly on it and do not slide)."""
import os, sys, re, json, argparse, numpy as np, torch, cv2
import props
from scipy.interpolate import CubicSpline
from mhr.mhr import MHR

ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("sam"); ap.add_argument("out")
ap.add_argument("--iters", type=int, default=400)
ap.add_argument("--reuse-stage1", action="store_true")
ap.add_argument("--identity", help="npz with shape (45) + scales (74): re-pose this clip's motion on another body (female)")
ap.add_argument("--pitch", type=float, default=9.0, help="camera pitch (deg, looking down); Seven uses one upright rig")
ap.add_argument("--stride", type=int, default=0, help="optimise every n-th SAM frame (0: auto, ~30 fps), spline back to the clip fps")
a = ap.parse_args()
torch.manual_seed(0)
D = dict(np.load(a.sam))
a.stride = a.stride or max(1, round(2 / (D["frame"][1] - D["frame"][0])))
for k in [k for k, v in D.items() if v.ndim and len(v) == len(D["frame"]) and k != "size"]: D[k] = D[k][::a.stride]
FR = D["frame"]; T = len(FR); H, W = [int(x) for x in D["size"]]; fps = float(D["fps"]); NF = int(D["n_frames"])
F = float(np.median(D["focal_length"]))
mhr = MHR.from_files(device=torch.device("cpu"), lod=1); ch = mhr.character
for p in mhr.parameters(): p.requires_grad_(False)
names = ch.parameter_transform.names
NPOSE = 130                                          # root (6) + body/hand DOFs; 130..203 are length/scale (identity)
MP = D["mhr_model_params"].astype(np.float64)
ID = torch.tensor(np.median(MP[:, NPOSE:], 0), dtype=torch.float32)
SHAPE = torch.tensor(np.median(D["shape_params"], 0), dtype=torch.float32)[None]
if a.identity:                                       # another figure: SAM's 2D/motion targets stay, the body changes
    _idn = np.load(a.identity); SHAPE = torch.tensor(_idn["shape"], dtype=torch.float32)[None]; ID = torch.tensor(_idn["scales"], dtype=torch.float32)
EXPR = torch.zeros(1, 72)
def euler_near(e, ref):
    """the form of root Euler angles e (two branches, (a,b,c) ~ (a+pi, pi-b, c+pi), each mod 2pi) nearest to ref."""
    best = None
    for c in (e, e + np.array([np.pi, np.pi - 2 * e[1], np.pi])):
        c = ref + (c - ref + np.pi) % (2 * np.pi) - np.pi
        if best is None or np.abs(c - ref).sum() < np.abs(best - ref).sum(): best = c
    return best
P0 = MP[:, :NPOSE].copy(); P0[:, 6:] = np.unwrap(P0[:, 6:], axis=0)
for f in range(1, len(P0)): P0[f, 3:6] = euler_near(P0[f, 3:6], P0[f - 1, 3:6])   # root: one continuous branch (spins!)
# SAM occasionally flips a redundant twist pair (forearm twist vs wrist) for a frame or two: the hand barely moves but the
# forearm mesh pops. A running median (7 frames at 60 fps) removes such outliers and keeps real motion edges.
from scipy.ndimage import median_filter
P0 = median_filter(P0, size=(7 if FR[1] - FR[0] == 1 else 3, 1), mode="nearest")
CAM_T0 = D["pred_cam_t"].astype(np.float64)
FLIP = torch.tensor([1.0, -1.0, -1.0])

def verts_cam(P, t, joints=False):
    """P (B,130) pose, t (B,3) camera translation -> (B,V,3) camera-space vertices (metres) [, (B,127,3) joints]."""
    B = P.shape[0]
    mp = torch.cat([P, ID[None].expand(B, -1)], 1)
    v, sk = mhr(SHAPE.expand(B, -1), mp, EXPR.expand(B, -1))
    v = v / 100 * FLIP + t[:, None]
    return (v, sk[..., :3] / 100 * FLIP + t[:, None]) if joints else v

def project(v): return torch.stack([F * v[..., 0] / v[..., 2] + W / 2, F * v[..., 1] / v[..., 2] + H / 2], -1)

# ---- self-check: our forward reproduces SAM's own vertices (same identity per frame) before we change anything
with torch.no_grad():
    mp0 = torch.tensor(MP[:1], dtype=torch.float32)
    v0, _ = mhr(torch.tensor(D["shape_params"][:1]), mp0, torch.tensor(D["expr_params"][:1]))
    err = (v0[0] / 100 * FLIP - torch.tensor(D["pred_vertices"][0])).abs().max().item()
    assert err < 0.02, f"MHR forward does not match SAM output ({err:.3f} m)"

# ---- limb groups for contacts, from skin weights (dominant joint) and the rest skeleton
JN = ch.skeleton.joint_names
_ix, _w = np.asarray(ch.skin_weights.index), np.asarray(ch.skin_weights.weight)
DOM = np.array([JN[i] for i in _ix[np.arange(len(_ix)), _w.argmax(1)]])
with torch.no_grad():
    _v, _sk = mhr(SHAPE, torch.cat([torch.zeros(1, NPOSE), ID[None]], 1), EXPR); JREST = _sk[0, :, :3].numpy() / 100; VREST = _v[0].numpy() / 100
GROUPS = {}
for s_ in ("l_", "r_"):
    GROUPS[s_ + "hand"] = np.flatnonzero([d.startswith(s_) and (d.endswith("wrist") or any(k in d for k in ("pinky", "ring", "middle", "index", "thumb"))) for d in DOM])
    GROUPS[s_ + "foot"] = np.flatnonzero(np.isin(DOM, [s_ + k for k in ("foot", "talocrural", "subtalar", "transversetarsal", "ball")]))
    near = lambda j, r: np.linalg.norm(VREST - JREST[JN.index(j)], axis=1) < r
    GROUPS[s_ + "knee"] = np.flatnonzero(near(s_ + "lowleg", 0.07))
    GROUPS[s_ + "forearm"] = np.flatnonzero(np.char.startswith(DOM, s_ + "lowarm") & ~near(s_ + "lowarm", 0.06))
_root = JREST[JN.index("root")]                                                 # MHR rest: y up, z forward
GROUPS["seat"] = np.flatnonzero(np.isin(DOM, ["root", "l_upleg", "r_upleg"]) & (VREST[:, 2] < _root[2] - 0.03) & (np.abs(VREST[:, 1] - _root[1]) < 0.15))
GROUPS["back"] = np.flatnonzero(np.char.startswith(DOM, "c_spine") & (VREST[:, 2] < _root[2] - 0.03))
GROUPS["chest"] = np.flatnonzero(np.char.startswith(DOM, "c_spine") & (VREST[:, 2] > _root[2] + 0.03))

def still_lowest(V, up, ix, k=0.015):
    """per frame: lowest patch of group ix along `up`, its lowest point, and the patch's smoothed image speed (px/frame)."""
    hg = V[:, ix] @ up; low = hg.min(1)
    pts = [ix[hg[f] < low[f] + k] for f in range(len(V))]
    lp = V[np.arange(len(V)), ix[hg.argmin(1)]]
    def speed(uv):
        sp = np.r_[0, np.linalg.norm(np.diff(uv, axis=0), axis=1)] / (FR[1] - FR[0])
        return np.convolve(np.pad(sp, 2, mode="edge"), np.ones(5) / 5, "valid")
    patch = np.stack([project(torch.tensor(V[f, p], dtype=torch.float32)).mean(0).numpy() for f, p in enumerate(pts)])
    whole = project(torch.tensor(V[:, ix], dtype=torch.float32)).mean(1).numpy()
    # planted hands roll, feet pivot on the toes: either is still. Returned in metres/second (image scale F / depth).
    mps = np.minimum(speed(patch), speed(whole)) * np.median(V[:, ix, 2], 1) / F * fps
    return pts, lp, mps

# ---- floor plane from SAM's own vertices: the support plane under which the body's lowest point stays put
with torch.no_grad():                                                        # SAM vertices re-posed from the cleaned params
    _vj = [verts_cam(torch.tensor(P0[s_:s_ + 40], dtype=torch.float32), torch.tensor(CAM_T0[s_:s_ + 40], dtype=torch.float32), True)
           for s_ in range(0, T, 40)]
    VS = np.concatenate([x[0].numpy() for x in _vj]).astype(np.float64); JS = torch.cat([x[1] for x in _vj])
sub = VS[:, ::7]
def rotm(pitch, roll):
    cp, sp, cr, sr = np.cos(pitch), np.sin(pitch), np.cos(roll), np.sin(roll)
    return np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
# Side views put every contact on one line, so the data cannot fix camera pitch: use the rig's pitch (roll 0) and take only
# the floor height from the lowest points of hands/feet while they are still in the image.
NRM = rotm(np.radians(a.pitch), 0) @ np.array([0, -1.0, 0])
STILL = 0.12                                                                 # m/s: a planted hand/foot vs a moving one
cand = np.concatenate([lp[sp < STILL] for g in ("l_hand", "r_hand", "l_foot", "r_foot")
                       for _, lp, sp in [still_lowest(VS, NRM, GROUPS[g])]])
D0 = float(np.percentile(cand @ NRM, 25)) if len(cand) >= 10 else float(np.percentile((sub @ NRM).min(1), 50))
print("floor normal (camera coords)", NRM.round(3), "offset", round(D0, 3))
zw = NRM; xw = np.array([1.0, 0, 0]) - zw * zw[0]; xw /= np.linalg.norm(xw); yw = np.cross(zw, xw)
RW = np.stack([xw, yw, zw])                                                  # world = RW @ (cam - ORG)
c = VS.reshape(-1, 3).mean(0); ORG = c - zw * (c @ zw - D0)
NRM_t, D0_t = torch.tensor(NRM, dtype=torch.float32), float(D0)
def height(v): return v @ NRM_t - D0_t

# ---- source silhouettes
masks = np.unpackbits(D["mask_bits"], axis=1)[:, :H * W].reshape(T, H, W)
NAME = os.path.splitext(os.path.basename(a.clip))[0]; PROP = props.MANIFEST.get(NAME.removeprefix("own-"))   # own-step-ups uses the step-ups prop
if PROP:                                   # the chair/wall is in the figure mask: keep only what the body can explain
    PROPF, STATIC = props.static_prop_mask(masks, project(torch.tensor(VS[:, ::3], dtype=torch.float32)).numpy())
    masks = masks & ~PROPF; PROPMASK = PROPF.any(0); FIGURE = masks.all(0)   # a prop can only hide where the body ALWAYS is
    print("prop", PROP, "static prop pixels", int(PROPMASK.sum()))
dist_out = np.stack([cv2.distanceTransform((1 - m).astype(np.uint8), cv2.DIST_L2, 5) for m in masks])   # px to the figure
def contour_pts(m, n=220):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = np.concatenate([x[:, 0] for x in cs]).astype(np.float32)
    return c[np.linspace(0, len(c) - 1, n).astype(int)]
CONT = torch.tensor(np.stack([contour_pts(m) for m in masks]))
DIST = torch.tensor(dist_out)[:, None]                                      # (T,1,H,W) for grid_sample
def sample_dist(uv):                                                         # uv (T,K,2) px -> (T,K)
    g = torch.stack([uv[..., 0] / (W - 1) * 2 - 1, uv[..., 1] / (H - 1) * 2 - 1], -1)[:, :, None]
    return torch.nn.functional.grid_sample(DIST, g, align_corners=True, padding_mode="border")[:, 0, :, 0]

# ---- limits from the MHR model definition
LIM = []
for l in ch.parameter_limits:
    m = re.search(r"param=(\d+), min=([-\d.e]+), max=([-\d.e]+)", str(l))
    if m and int(m.group(1)) < NPOSE and float(m.group(3)) > float(m.group(2)):   # 0/0 "flexible" pins are used by SAM: skip
        LIM.append((int(m.group(1)), float(m.group(2)), float(m.group(3))))
LI = torch.tensor([x[0] for x in LIM]); LLO = torch.tensor([x[1] for x in LIM]); LHI = torch.tensor([x[2] for x in LIM])

# ---- optimisation
P0_t = torch.tensor(P0, dtype=torch.float32); T0_t = torch.tensor(CAM_T0, dtype=torch.float32)
dP = torch.zeros_like(P0_t, requires_grad=True); dT = torch.zeros_like(T0_t, requires_grad=True)
VSAM = torch.tensor(VS, dtype=torch.float32)
SUBV = torch.randperm(VS.shape[1])[:2500]
# 2D targets = SAM's own per-frame projections (its per-frame proportions put hands where the image has them; re-posing
# with one shared identity moves them), with a temporal median against the 1-2 frame twist flips.
_med = (7 if FR[1] - FR[0] == 1 else 3, 1, 1)
UV_SAM = torch.tensor(median_filter(project(torch.tensor(D["pred_vertices"] + CAM_T0[:, None], dtype=torch.float32)[:, SUBV]).numpy(), size=_med, mode="nearest"))
UV_J = torch.tensor(median_filter(project(torch.tensor(D["pred_joint_coords"] + CAM_T0[:, None], dtype=torch.float32)).numpy(), size=_med, mode="nearest"))
def huber(x, d): ax = x.abs(); return torch.where(ax < d, 0.5 * x * x, d * (ax - 0.5 * d))
def acc(x): return x[2:] - 2 * x[1:-1] + x[:-2]
RUNS = []                                          # (vertex patch, first, last, surface normal, offset) per planted run
BOXES_T = []                                       # solid props (world boxes) nothing may enter
MIRROR = []                                        # (hidden patch, twin patch, first, last): equal lateral offsets
HIPS = [JN.index("l_upleg"), JN.index("r_upleg")]
RW_t, ORG_t = torch.tensor(RW, dtype=torch.float32), torch.tensor(ORG, dtype=torch.float32)


def losses(P, t):
    v, j = verts_cam(P, t, True); vs = v[:, SUBV]; uv = project(vs)
    L = {}
    L["sam2d"] = huber((uv - UV_SAM).norm(dim=-1), 4.0).mean() * 0.05
    # joints (~1/3 of them in hands and feet) so small extremities are not traded away for smoothness
    L["joint2d"] = huber((project(j) - UV_J).norm(dim=-1), 2.0).mean() * 0.5
    L["prior"] = ((P - P0_t)[:, 6:] ** 2).sum(1).mean() * 0.5
    if PROP != "wall":                       # wall scenes have a non-uniform backdrop: no clean silhouette, trust SAM 2D
        L["sil_out"] = (sample_dist(uv).clamp(min=0) ** 2).mean() * 0.5
        d = torch.cdist(CONT, uv).min(-1).values                             # mask contour -> nearest vertex (px)
        L["sil_cov"] = (huber((d - 3).clamp(min=0), 3.0)).mean() * 0.5
    L["acc_pose"] = (acc(P) ** 2).sum(1).mean() * 2e3
    L["acc_root"] = (acc(t) ** 2).sum(1).mean() * 2e5
    L["limits"] = ((LLO - P[:, LI]).clamp(min=0) ** 2 + (P[:, LI] - LHI).clamp(min=0) ** 2).sum(1).mean() * 1e3
    h = height(vs)
    L["floor"] = ((-h).clamp(min=0) ** 2).sum(1).mean() * 1e5
    if RUNS:
        ch_, sl_, n_ = 0.0, 0.0, 0
        for patch, i, e, n_s, d_s in RUNS:
            pv = v[i:e + 1, patch]; ph = pv @ n_s - d_s
            ch_ = ch_ + (ph ** 2).mean()
            c = pv.mean(1); c = c - (c @ n_s)[:, None] * n_s                        # in-plane part of the patch centre
            sl_ = sl_ + ((c - c.mean(0)) ** 2).sum(-1).mean(); n_ += 1
        L["contact_h"] = ch_ / n_ * 1e5
        L["contact_slide"] = sl_ / n_ * 1e6
    if MIRROR:
        mi = 0.0
        for ph, pt, i, e in MIRROR:
            hl, hr = j[i:e + 1, HIPS[0]], j[i:e + 1, HIPS[1]]; mid = (hl + hr) / 2
            ax = hl - hr; ax = ax - (ax @ NRM_t)[:, None] * NRM_t; ax = ax / ax.norm(dim=-1, keepdim=True)
            oh = ((v[i:e + 1, ph].mean(1) - mid) * ax).sum(-1); ot = ((v[i:e + 1, pt].mean(1) - mid) * ax).sum(-1)
            mi = mi + ((oh + ot) ** 2).mean()
        L["mirror"] = mi / len(MIRROR) * 1e4
    if BOXES_T: L["props"] = props.penetration((vs - ORG_t) @ RW_t.T, BOXES_T) * 1e5
    return L, v

def run(iters, lr):
    opt = torch.optim.Adam([dP, dT], lr=lr)
    for i in range(iters):
        opt.zero_grad()
        L, _ = losses(P0_t + dP, T0_t + dT)
        tot = sum(L.values()); tot.backward(); opt.step()
        if i % 50 == 0 or i == iters - 1:
            print(i, f"{tot.item():.3f}", {k: round(v.item(), 4) for k, v in L.items()}, flush=True)

os.makedirs(a.out, exist_ok=True)
z = np.load(f"{a.out}/stage1.npz") if os.path.exists(f"{a.out}/stage1.npz") and a.reuse_stage1 else None
def _old_p0():                                  # caches from before the root-branch fix stored no P0: rebuild that start
    o = MP[:, :NPOSE].copy(); o[:, 3:] = np.unwrap(o[:, 3:], axis=0)
    return median_filter(o, size=(7 if FR[1] - FR[0] == 1 else 3, 1), mode="nearest")
if z is not None and np.allclose(z["P0"] if "P0" in z else _old_p0(), P0, atol=1e-4):   # same start pose only
    dP.data[:] = torch.tensor(z["dP"]); dT.data[:] = torch.tensor(z["dT"]); print("stage 1 reused")
else:
    run(a.iters // 2, 5e-3)
    np.savez(f"{a.out}/stage1.npz", dP=dP.detach().numpy(), dT=dT.detach().numpy(), P0=P0)

# ---- contacts from the stage-1 motion. A limb is planted while its lowest patch is still IN THE IMAGE (SAM's 2D is
# reliable, its depth is not) and roughly near the floor; each run then gets one fixed spot on the floor.
def runs_of(flag, k):
    out, i = [], 0
    while i < len(flag):
        if flag[i]:
            e = i
            while e + 1 < len(flag) and flag[e + 1]: e += 1
            if e - i + 1 >= k: out.append((i, e))
            i = e + 1
        else: i += 1
    return out
with torch.no_grad():
    V1 = verts_cam(P0_t + dP, T0_t + dT)
    H1 = height(V1).numpy()
    V1n = V1.numpy()
    # visible fraction of each limb per frame (z-buffer splat at 1/3 resolution): the far-side limb is often hidden
    VIS = {g: np.zeros(T) for g in GROUPS}
    for f in range(T):
        uvf = project(V1[f]).numpy(); ui = np.clip((uvf / 3).astype(int), 0, [W // 3, H // 3])
        zb = np.full((H // 3 + 1, W // 3 + 1), np.inf); np.minimum.at(zb, (ui[:, 1], ui[:, 0]), V1n[f, :, 2])
        seen = V1n[f, :, 2] < zb[ui[:, 1], ui[:, 0]] + 0.015
        for g, ix in GROUPS.items(): VIS[g][f] = seen[ix].mean()   # (chest unused)
    LOW = {}
    for g, ix in GROUPS.items():
        if g == "chest": continue
        pts, lp, sp = still_lowest(V1n, NRM, ix); LOW[g] = (pts, lp @ NRM - D0, sp, lp)
    FLAG = {}
    for g, (pts, low, sp, lp) in LOW.items():
        if g.endswith(("hand", "foot")): ok = low < 0.08                           # end effectors: depth error allowed
        elif g in ("seat", "back"): ok = low < 0.04                               # sitting / lying on the floor
        else:                                                                     # knee/forearm: only if lowest of its limb
            end = LOW[g[:2] + ("foot" if g.endswith("knee") else "hand")][1]
            ok = (low < 0.04) & (low <= end)
        FLAG[g] = (sp < STILL) & ok
        print(f"  {g:10s} still {np.mean(sp < STILL):.2f} low-ok {np.mean(ok):.2f} visible {VIS[g].mean():.2f}")
    for g in [g for g in FLAG if g[:2] in ("l_", "r_")]:   # a hidden limb near the floor follows its visible twin
        twin = ("r_" if g.startswith("l_") else "l_") + g[2:]
        hidden = VIS[g] < 0.6                  # mostly hidden: its depth (and so height/stillness) is a guess
        FLAG[g] = np.where(hidden, FLAG[twin] & (LOW[g][1] < 0.15), FLAG[g])   # its own depth is a guess
    MERGED = {}; MIRROR.clear()
    for g, flag in FLAG.items():
        pts, low, sp, lp = LOW[g]
        for i in range(1, T - 1):                                                 # close 1-3 frame gaps
            if not flag[i]:
                j = i
                while j < T and not flag[j] and j - i < 3: j += 1
                if j < T and flag[j] and flag[i - 1]: flag[i:j] = True
        rs = runs_of(flag, 8 if g.endswith(("hand", "foot")) else 30)            # kneeling/elbow planks last; pauses don't
        merged = []
        for i, e in rs:                        # same spot again after a short wobble (<1 s, stayed low, <8 cm away): one run
            if merged:
                pi, pe = merged[-1]
                hop = V1n[i, GROUPS[g]].mean(0) - V1n[pe, GROUPS[g]].mean(0); hop = np.linalg.norm(hop - (hop @ NRM) * NRM)
                if i - pe <= 30 and (low[pe:i + 1] < 0.15).all() and hop < 0.08: merged[-1] = (pi, e); continue
            merged.append((i, e))
        MERGED[g] = merged
    for g, merged in MERGED.items():           # a hidden limb also bridges gaps its planted twin bridges (its depth drifts)
        twin = ("r_" if g.startswith("l_") else "l_") + g[2:]
        cover = lambda i, e: any(a_ <= i and e <= b_ for a_, b_ in MERGED.get(twin, []))
        out = []
        for i, e in merged:
            if out and VIS[g][out[-1][1]:i + 1].mean() < 0.6 and cover(out[-1][1], i) and (LOW[g][1][out[-1][1]:i + 1] < 0.15).all():
                out[-1] = (out[-1][0], e); continue
            out.append((i, e))
        pts, low = LOW[g][0], LOW[g][1]
        for i, e in out:
            m = (i + e) // 2; RUNS.append((torch.tensor(pts[m]), i, e, NRM_t, D0_t))
            if VIS[g][i:e + 1].mean() < 0.4:  # hidden: keep its lateral offset symmetric to its planted twin's
                for a_, b_ in MERGED.get(twin, []):
                    lo_, hi_ = max(i, a_), min(e, b_)
                    if hi_ - lo_ >= 8: MIRROR.append((torch.tensor(pts[m]), torch.tensor(LOW[twin][0][(a_ + b_) // 2]), lo_, hi_))
            print(f"contact {g:10s} frames {FR[i]}-{FR[e]} patch {len(pts[m])} verts, stage-1 height {low[i:e + 1].mean() * 100:.1f} cm")

    # ---- props: solid boxes placed from the video, then contacts on their surfaces
    PROPS = []
    if PROP:
        W1 = (V1n - ORG) @ RW.T
        to_px = lambda pw: project(torch.tensor(pw @ RW + ORG, dtype=torch.float32)).numpy()
        SURF = []
        _px, _z = [], []                       # body front surface (nearest depth per pixel): the source shows it unoccluded
        for f in range(0, T, 8):
            uvf = project(V1[f, ::3]).numpy() / 2; ui = np.clip(uvf.astype(int), 0, [W // 2, H // 2])
            zb = np.full((H // 2 + 1, W // 2 + 1), np.inf); np.minimum.at(zb, (ui[:, 1], ui[:, 0]), V1n[f, ::3, 2])
            yy, xx = np.nonzero(np.isfinite(zb)); _px.append(np.stack([xx, yy], 1) * 2.0); _z.append(zb[yy, xx])
        SEEN = (np.concatenate(_px), np.concatenate(_z))
        if PROP == "chair":                    # seat height = where still hands/feet/seat rest above the floor
            near_prop = cv2.dilate(PROPMASK.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
            c = np.zeros((0, 3))               # ... and touch the visible chair in the image; sitting beats standing beats hands
            for gs in (("seat",), ("l_foot", "r_foot"), ("l_hand", "r_hand")):
                cg = []
                for g in gs:
                    _, lp, sp = still_lowest(V1n, NRM, GROUPS[g]); hh = lp @ NRM - D0
                    px = np.clip(project(torch.tensor(lp, dtype=torch.float32)).numpy().astype(int), 0, [W - 1, H - 1])
                    cg.append(((lp - ORG) @ RW.T)[(sp < 2 * STILL) & (hh > 0.25) & (hh < 0.75) & near_prop[px[:, 1], px[:, 0]]])
                cg = np.concatenate(cg)
                if len(cg) >= 5: c = cg; break
            hs = float(np.clip(np.median(c[:, 2]), 0.40, 0.50)) if len(c) >= 5 else 0.45
            xy0 = np.median(c[:, :2], 0) if len(c) >= 5 else W1[..., :2].mean((0, 1))
            iou, (hs, x, y, yaw) = props.fit_chair(np.clip(np.arange(hs - 0.06, hs + 0.061, 0.03), 0.40, 0.50),   # Seven chair seat ~0.45 m
                                                   xy0, PROPMASK, to_px, FIGURE,
                                                   body=W1[::4, ::25].reshape(-1, 3), support=c, person=W1[..., :2].mean((0, 1)),
                                                   seen=SEEN, to_depth=lambda pw: (pw @ RW + ORG)[:, 2])
            PROPS = props.chair(hs, x, y, yaw)
            print(f"chair seat {hs:.2f} m at ({x:.2f}, {y:.2f}) yaw {np.degrees(yaw):.0f}, score {iou:.2f}, {len(c)} support samples")
            co, si = np.cos(yaw), np.sin(yaw)
            def on_seat(pw, x=x, y=y, co=co, si=si):
                d = pw[..., :2] - (x, y); lx = co * d[..., 0] + si * d[..., 1]; ly = -si * d[..., 0] + co * d[..., 1]
                return (np.abs(lx) < 0.27) & (np.abs(ly) < 0.27)
            SURF.append(("seat", NRM, D0 + hs, on_seat))
        else:                                  # wall: behind the back (wall sit) or in front of the chest (wall push-ups)
            fw = (W1[:, GROUPS["chest"]].mean(1) - W1[:, GROUPS["back"]].mean(1)).mean(0); fw[2] = 0; fw /= np.linalg.norm(fw)
            best = (-1, None)
            for nw in (fw, -fw):               # n points from the wall to the body
                dw = float((W1[:, ::5] @ nw).min()); nc = RW.T @ nw; dc = dw + nc @ ORG; hits = 0
                for g in ("l_hand", "r_hand", "back", "seat"):
                    _, lp, sp = still_lowest(V1n, nc, GROUPS[g]); hits += int(((sp < STILL) & (np.abs(lp @ nc - dc) < 0.04)).sum())
                if hits > best[0]: best = (hits, (nw, dw))
            nw, dw = best[1]; PROPS = props.wall(nw[0], nw[1], dw)
            print(f"wall normal {nw.round(2)} offset {dw:.2f}, {best[0]} still body samples on it")
            nc = RW.T @ nw; SURF.append(("wall", nc, dw + nc @ ORG, None))
        BOXES_T[:] = props.to_tensors(PROPS)
        cap = cv2.VideoCapture(a.clip); ok, img = cap.read()                    # QA: prop mask red, fitted prop green
        img[PROPMASK] = (0.5 * img[PROPMASK] + (0, 0, 127)).astype(np.uint8)
        cs, _ = cv2.findContours(props.silhouette(PROPS, to_px, PROPMASK.shape), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(img, cs, -1, (0, 255, 0), 1)
        if PROP == "chair":
            for q in to_px(c): cv2.circle(img, tuple(int(x) for x in q), 3, (255, 128, 0), -1)
        cv2.imwrite(f"{a.out}/prop_qa.png", img)
        for sname, n_s, d_s, foot in SURF:      # contacts on prop surfaces: still, within 6 cm, on its footprint
            for g in ("l_hand", "r_hand", "l_foot", "r_foot", "seat", "back"):
                pts, lp, sp = still_lowest(V1n, n_s, GROUPS[g]); dist = lp @ n_s - d_s
                if foot is not None: dist = np.where(foot((lp - ORG) @ RW.T), dist, np.inf)
                for i, e in runs_of((sp < STILL) & (np.abs(dist) < 0.06), 8):
                    m = (i + e) // 2; RUNS.append((torch.tensor(pts[m]), i, e, torch.tensor(n_s, dtype=torch.float32), float(d_s)))
                    print(f"contact {g:10s} on {sname} frames {FR[i]}-{FR[e]}, stage-1 distance {np.abs(dist[i:e + 1]).mean() * 100:.1f} cm")
run(a.iters - a.iters // 2, 2e-3)

# ---- resample to every source frame (cubic in parameter space), close the loop, export world-space vertices
def wrapd(d, cols=slice(0, 3)):
    """differences with the root rotation (first 3 columns) wrapped to +-pi: a full turn is no difference."""
    d = d.copy(); d[..., cols] = (d[..., cols] + np.pi) % (2 * np.pi) - np.pi; return d
def find_loop(X, min_len=60, overlap=30):
    """period L and start s of the best repeat in X (frames x features), or (0, len) when the motion does not repeat."""
    n = len(X); lags = np.arange(min_len, n - overlap)
    if len(lags) == 0: return 0, n
    d = np.array([np.abs(wrapd(X[L:] - X[:-L])).mean() for L in lags])
    L = int(lags[np.argmin(d)])
    if d.min() > 0.35 * np.median(d): return 0, n                       # nothing repeats closely enough
    K = min(20, L // 4); dX = np.gradient(X, axis=0)
    cost = [np.abs(wrapd(X[s] - X[s + L])).mean() + 3 * np.abs(dX[s] - dX[s + L]).mean() for s in range(K, n - L)]
    return K + int(np.argmin(cost)), L

with torch.no_grad():
    P = (P0_t + dP).numpy(); t = (T0_t + dT).numpy()
    fo = np.arange(NF)
    Pf = CubicSpline(FR, P, axis=0)(np.clip(fo, FR[0], FR[-1])); tf = CubicSpline(FR, t, axis=0)(np.clip(fo, FR[0], FR[-1]))
    S0, LOOP = find_loop(np.concatenate([Pf[:, 3:], tf * 3], 1))
    if LOOP < NF:                              # blend the last K frames toward the same phase one period earlier
        K = min(20, LOOP // 4)
        for i in range(K):
            e = S0 + LOOP - K + i; w = 3 * ((i + 1) / K) ** 2 - 2 * ((i + 1) / K) ** 3
            tgt = Pf[e - LOOP].copy(); tgt[3:6] = euler_near(tgt[3:6], Pf[e, 3:6])
            Pf[e] += w * (tgt - Pf[e]); tf[e] += w * (tf[e - LOOP] - tf[e])
    else:                                      # no period (holds, one-offs): ramp the end so it flows into frame 0
        K = min(30, NF // 6)
        deltas = []
        for X in (Pf, tf):
            first = X[0].copy(); second = X[1].copy()
            if X is Pf: first[3:6] = euler_near(first[3:6], X[-1, 3:6]); second[3:6] = euler_near(second[3:6], first[3:6])
            deltas.append(first - X[-1] - (second - first))
        if np.abs(deltas[0][3:6]).max() < 0.35 and np.linalg.norm(deltas[1]) < 0.08:   # small: invent nothing big
            for X, delta in zip((Pf, tf), deltas):
                for i in range(K):
                    u = (i + 1) / K; X[NF - K + i] += (3 * u ** 2 - 2 * u ** 3) * delta
        else: print("loop: end is far from the start (e.g. a turn that lands elsewhere): left as is, QA flags the seam")
    Pf, tf = Pf[S0:S0 + LOOP], tf[S0:S0 + LOOP]
    print(f"loop: frames {S0}-{S0 + LOOP - 1} ({LOOP / fps:.2f} s)" if LOOP < NF else "loop: none found, full clip")
    V = []
    for s in range(0, LOOP, 40):
        V.append(verts_cam(torch.tensor(Pf[s:s + 40], dtype=torch.float32), torch.tensor(tf[s:s + 40], dtype=torch.float32)).numpy())
    V = np.concatenate(V)
    Vw = (V - ORG) @ RW.T
    lo = Vw[..., 2].min(1); print("lowest vertex per frame (cm): min", round(lo.min() * 100, 2), "max", round(lo.max() * 100, 2))
    Vw[..., 2] -= np.minimum(lo, 0)[:, None]                                 # last guard: never below the floor

faces = np.asarray(ch.mesh.faces)
np.save(f"{a.out}/verts.npy", Vw.astype(np.float32)); np.save(f"{a.out}/faces.npy", faces.astype(np.int32))
cam_pos = RW @ (np.zeros(3) - ORG)
json.dump({"focal_px": F, "width": W, "height": H, "fps": fps, "cam_pos": cam_pos.tolist(), "start": int(S0),
           "cam_rot_world_from_cv": RW.tolist()}, open(f"{a.out}/cam.json", "w"))
np.savez(f"{a.out}/fit.npz", pose=Pf, cam_t=tf, loop_start=S0, identity=ID.numpy(), shape=SHAPE.numpy(), RW=RW, ORG=ORG,
         contact_runs=np.array([(FR[r[1]], FR[r[2]]) for r in RUNS]), sam_frames=FR)
json.dump({"kind": PROP, "boxes": [[list(map(float, c)), list(map(float, h)), float(y)] for c, h, y in PROPS]}, open(f"{a.out}/props.json", "w"))
# ---- QA numbers for the batch sheet: floor penetration, planted-limb drift, loop seam jump (worst first in qa_sheet.py)
drift = 0.0
for patch, i, e, n_s, d_s in RUNS:
    f0, f1 = max(FR[i] - S0, 0), min(FR[e] - S0, LOOP - 1)        # run in exported (loop) frames
    if f1 - f0 < 4: continue
    c = Vw[f0:f1 + 1, patch.numpy()].mean(1); nw = RW @ n_s.numpy()
    c = c - (c @ nw)[:, None] * nw                                # in-plane part
    drift = max(drift, float(np.linalg.norm(c - c.mean(0), axis=1).max()))
steps = np.linalg.norm(np.diff(Vw, axis=0), axis=-1).max(1)
qa = {"penetration_cm": round(float(-min(lo.min(), 0)) * 100, 2), "drift_cm": round(drift * 100, 2),
      "seam_ratio": round(float(np.linalg.norm(Vw[0] - Vw[-1], axis=-1).max() / max(np.median(steps), 1e-6)), 2),
      "loop_s": round(LOOP / fps, 2), "periodic": bool(LOOP < NF), "contact_runs": len(RUNS), "prop": PROP}
json.dump(qa, open(f"{a.out}/qa.json", "w")); print("qa", qa)
print("wrote", a.out)
