"""Props for the Seven fit: solid boxes (a chair is 6 boxes, a wall is 1) placed from the video.
World frame = fit.py's: z up (floor z = 0), units metres. A box is (centre[3], half[3], yaw) with yaw about +z."""
import json, os, numpy as np, cv2, torch

MANIFEST = json.load(open(os.path.join(os.path.dirname(__file__), "props.json")))

def chair(h, x, y, yaw):
    """seat top at height h, seat centre (x, y); the backrest is on the seat's local -y side."""
    s = 0.22; legh = h - 0.04
    parts = [((0, 0, h - 0.02), (s, s, 0.02))]
    parts += [((sx * (s - 0.03), sy * (s - 0.03), legh / 2), (0.015, 0.015, legh / 2)) for sx in (-1, 1) for sy in (-1, 1)]
    parts += [((0, -s + 0.015, h + 0.22), (s - 0.01, 0.015, 0.22))]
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

def static_prop_mask(masks, body_px, near=8):
    """foreground that stays put (>= 90% of frames) minus the body: the prop. body_px (T,N,2) projected body vertices."""
    static = masks.mean(0) >= 0.9
    out = []
    for m, uv in zip(masks, body_px):
        b = np.zeros_like(m, np.uint8); ui = np.clip(uv.astype(int), 0, [m.shape[1] - 1, m.shape[0] - 1])
        b[ui[:, 1], ui[:, 0]] = 1; b = cv2.dilate(b, np.ones((2 * near + 1, 2 * near + 1), np.uint8))
        out.append(static & (b == 0))
    return np.stack(out), static

def fit_chair(h, xy0, prop_mask, to_px):
    """grid search seat centre and yaw so the chair's silhouette matches the static prop mask (IoU)."""
    tgt = prop_mask.astype(bool); best = (-1, None)
    def iou(b):
        s = silhouette(b, to_px, tgt.shape).astype(bool)
        return (s & tgt).sum() / max((s | tgt).sum(), 1)
    for step, span in ((0.06, 0.6), (0.02, 0.08)):
        cx, cy = xy0 if best[1] is None else best[1][:2]
        yaws = np.radians(np.arange(0, 360, 15)) if best[1] is None else best[1][2] + np.radians(np.arange(-12, 13, 3))
        for x in np.arange(cx - span, cx + span + 1e-6, step):
            for y in np.arange(cy - span, cy + span + 1e-6, step):
                for yaw in yaws:
                    v = iou(chair(h, x, y, yaw))
                    if v > best[0]: best = (v, (x, y, yaw))
        xy0 = best[1][:2]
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
    iou, (x, y, yaw) = fit_chair(0.46, (0.0, 0.0), m, K)
    assert iou > 0.9 and abs(x - 0.1) < 0.05 and abs(y - 0.2) < 0.08, (iou, x, y, np.degrees(yaw))
    vw = torch.tensor([[[0.1, 0.2, 0.44], [0.1, 0.2, 0.6]]]); assert penetration(vw, to_tensors(truth)) > 0
    print("props ok", round(iou, 3), round(x, 3), round(y, 3), round(float(np.degrees(yaw)), 1))
