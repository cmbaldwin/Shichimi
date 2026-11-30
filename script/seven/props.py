"""Props for the Seven fit: solid boxes (a chair is 6 boxes, a wall is 1) placed from the video.
World frame = fit.py's: z up (floor z = 0), units metres. A box is (centre[3], half[3], yaw) with yaw about +z."""
import json, os, numpy as np, cv2, torch

MANIFEST = json.load(open(os.path.join(os.path.dirname(__file__), "props.json")))

def chair(h, x, y, yaw):
    """seat top at height h, seat centre (x, y); the backrest is on the seat's local -y side."""
    s = 0.22; legh = h - 0.03                  # Seven's chair (step-ups clip): thin seat, thin legs, full-width 0.48 m back
    parts = [((0, 0, h - 0.015), (s, s, 0.015))]
    parts += [((sx * (s - 0.025), sy * (s - 0.025), legh / 2), (0.011, 0.011, legh / 2)) for sx in (-1, 1) for sy in (-1, 1)]
    parts += [((0, -s + 0.012, h + 0.24), (s, 0.012, 0.24))]
    c, sn = np.cos(yaw), np.sin(yaw)
    return [((x + c * px - sn * py, y + sn * px + c * py, pz), hf, yaw) for (px, py, pz), hf in parts]

def wall(nx, ny, d):
    """vertical plane n.p = d (n horizontal, pointing to the body), as a 10 cm thick slab behind it."""
    yaw = np.arctan2(ny, nx) - np.pi / 2                      # box local +y = n
    return [((nx * (d - 0.05), ny * (d - 0.05), 1.25), (2.5, 0.05, 1.25), yaw)]

def corners(box):
    (cx, cy, cz), (hx, hy, hz), yaw = box
    c, s = np.cos(yaw), np.sin(yaw)
    p = np.array([[sx * hx, sy * hy, sz * hz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    return np.stack([cx + c * p[:, 0] - s * p[:, 1], cy + s * p[:, 0] + c * p[:, 1], cz + p[:, 2]], 1)

FACES = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
def silhouette(boxes, to_px, shape):
    """filled image mask of the boxes; to_px maps (N,3) world points -> (N,2) pixels."""
    m = np.zeros(shape, np.uint8)
    for b in boxes:
        q = to_px(corners(b)).astype(np.int32)
        for f in FACES: cv2.fillConvexPoly(m, q[list(f)], 1)
    return m

def depth_map(boxes, to_px, to_depth, shape, scale=0.5):
    """nearest camera depth of the boxes per pixel (inf where empty), at `scale` resolution."""
    h, w = int(shape[0] * scale), int(shape[1] * scale); z = np.full((h, w), np.inf, np.float32); m = np.zeros((h, w), np.uint8)
    for b in boxes:
        c = corners(b); q = (to_px(c) * scale).astype(np.int32); dz = to_depth(c)
        for f in FACES:
            m[:] = 0; cv2.fillConvexPoly(m, q[list(f)], 1); sel = m > 0
            z[sel] = np.minimum(z[sel], dz[list(f)].mean())
    return z

def static_prop_mask(masks, body_px, near=16):
    """foreground that stays put (>= 90% of frames) minus the body: the prop. body_px (T,N,2) projected body vertices."""
    static = masks.mean(0) >= 0.9
    out = []
    for m, uv in zip(masks, body_px):
        b = np.zeros_like(m, np.uint8); ui = np.clip(uv.astype(int), 0, [m.shape[1] - 1, m.shape[0] - 1])
        b[ui[:, 1], ui[:, 0]] = 1; b = cv2.dilate(b, np.ones((2 * near + 1, 2 * near + 1), np.uint8))
        out.append(static & (b == 0))
    out = np.stack(out)
    n, lab, st, _ = cv2.connectedComponentsWithStats(out.any(0).astype(np.uint8))   # drop specks (static hair, toes)
    keep = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 400])
    return out & keep, static

def inside(boxes, pw, margin=0.0):
    """bool per world point: inside any box (shrunk by margin)."""
    r = np.zeros(len(pw), bool)
    for (cx, cy, cz), (hx, hy, hz), yaw in boxes:
        d = pw - (cx, cy, cz); c, s = np.cos(yaw), np.sin(yaw)
        lx, ly = c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1]
        r |= (np.abs(lx) < hx - margin) & (np.abs(ly) < hy - margin) & (np.abs(d[:, 2]) < hz - margin)
    return r

def fit_chair(hs, xy0, prop_mask, to_px, hidden=None, body=None, support=None, person=None, seen=None, to_depth=None):
    """grid search seat height (from hs), centre and yaw so the chair's silhouette matches the static prop mask.
    Chair pixels inside `hidden` (where the body may cover it) are not counted against it; the chair may not contain
    `body` points (world, sampled over the clip) and `support` points should rest on its seat. With `person` (mean body
    xy) the seat front faces the person within +-60 deg. `seen` = (px, depth) of body samples that the
    source shows unoccluded: the chair may not be in front of them. Returns (score, (h, x, y, yaw))."""
    def facing(x, y):                         # local +y (front) towards the person
        return np.arctan2(-(person[0] - x), person[1] - y)
    tgt = prop_mask.astype(bool); hid = np.zeros_like(tgt) if hidden is None else hidden.astype(bool); best = (-1, None)
    def iou(b):
        s = silhouette(b, to_px, tgt.shape).astype(bool)
        v = (s & tgt).sum() / max((tgt | (s & ~hid)).sum(), 1)
        if body is not None: v -= 5 * inside(b, body, 0.02).mean()
        if seen is not None:
            z = depth_map(b, to_px, to_depth, tgt.shape); q = np.clip((seen[0] * 0.5).astype(int), 0, [z.shape[1] - 1, z.shape[0] - 1])
            v -= 3 * (z[q[:, 1], q[:, 0]] < seen[1] - 0.03).mean()
        if support is not None and len(support):
            top = b[0]; v -= 0.3 * (~inside([((top[0][0], top[0][1], top[0][2] + 0.03), (top[1][0] + 0.03, top[1][1] + 0.03, 0.06), top[2])], support)).mean()
        return v
    for first, (step, span) in zip((True, False), ((0.06, 0.6), (0.02, 0.08))):
        if first: cx, cy = xy0; hset = hs; dy = np.radians(np.arange(0, 360, 15) if person is None else np.arange(-60, 61, 15))   # roughly facing the person
        else: h0, cx, cy, y0 = best[1]; y0 = float(np.arctan2(np.sin(y0), np.cos(y0))); hset = np.clip([h0 - 0.02, h0, h0 + 0.02], min(hs), max(hs)); dy = np.radians(np.arange(-12, 13, 3))
        for h in hset:
            for x in np.arange(cx - span, cx + span + 1e-6, step):
                for y in np.arange(cy - span, cy + span + 1e-6, step):
                    base = (0.0 if person is None else facing(x, y)) if first else y0
                    for yaw in base + dy:
                        v = iou(chair(h, x, y, yaw))
                        if v > best[0]: best = (v, (h, x, y, yaw))
    return best

def penetration(vw, boxes_t):
    """vw (B,K,3) world points; boxes_t list of (centre, half, cos, sin) tensors -> mean squared depth inside any box."""
    tot = 0.0
    for c, hf, co, si in boxes_t:
        d = vw - c; lx = co * d[..., 0] + si * d[..., 1]; ly = -si * d[..., 0] + co * d[..., 1]
        depth = torch.stack([hf[0] - lx.abs(), hf[1] - ly.abs(), hf[2] - d[..., 2].abs()], -1).min(-1).values
        tot = tot + (depth.clamp(min=0) ** 2).mean()
    return tot

def to_tensors(boxes):
    return [(torch.tensor(c, dtype=torch.float32), torch.tensor(h, dtype=torch.float32),
             float(np.cos(y)), float(np.sin(y))) for c, h, y in boxes]

if __name__ == "__main__":                                   # self-check: chair silhouette search recovers a known chair
    K = lambda p: np.stack([300 + 400 * p[:, 0] / (p[:, 1] + 3), 300 - 400 * (p[:, 2] - 0.6) / (p[:, 1] + 3)], 1)
    truth = chair(0.46, 0.1, 0.2, np.radians(30)); m = silhouette(truth, K, (600, 600))
    iou, (h, x, y, yaw) = fit_chair([0.46], (0.0, 0.0), m, K)
    assert iou > 0.9 and abs(x - 0.1) < 0.05 and abs(y - 0.2) < 0.08, (iou, x, y, np.degrees(yaw))
    vw = torch.tensor([[[0.1, 0.2, 0.44], [0.1, 0.2, 0.6]]]); assert penetration(vw, to_tensors(truth)) > 0
    print("props ok", round(iou, 3), round(x, 3), round(y, 3), round(float(np.degrees(yaw)), 1))
