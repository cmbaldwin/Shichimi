"""Figure mask for your own footage: compare each frame with a still of the empty room (the "plate").
The plate sits beside the clip as <clip>.plate.png, or plate.png for every clip in that folder. No plate, no change:
sam_extract.py keeps its flat-backdrop mask. usage (self-check): python script/seven/mask.py"""
import os, cv2, numpy as np

def find_plate(clip):
    stem = os.path.splitext(clip)[0]
    for p in (stem + ".plate.png", os.path.join(os.path.dirname(clip), "plate.png")):
        if os.path.exists(p): return cv2.imread(p)
    return None

def _lab(img): return cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)

def plate_mask(frame, plate, thresh=30.0, min_part=0.002):
    """1 where the frame differs from the empty room. Brightness counts half and colour double, so a soft shadow on the
    floor stays out of the figure while clothes of a similar brightness to the wall stay in."""
    if plate.shape != frame.shape: raise SystemExit(f"plate {plate.shape} and clip {frame.shape} differ: crop both the same way")
    d = np.abs(_lab(frame) - _lab(plate))
    m = ((0.5 * d[..., 0] + 2 * d[..., 1] + 2 * d[..., 2]) > thresh).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= min_part * m.size]
    return np.isin(lab, keep).astype(np.uint8)

if __name__ == "__main__":                        # synthetic room: noisy wall, a soft shadow, a "person"
    rng = np.random.default_rng(0)
    room = np.clip(np.full((480, 480, 3), (150, 165, 175)) + rng.normal(0, 4, (480, 480, 3)), 0, 255).astype(np.uint8)
    truth = np.zeros((480, 480), np.uint8); cv2.ellipse(truth, (240, 230), (60, 170), 0, 0, 360, 1, -1)
    fr = np.clip(room + rng.normal(0, 4, room.shape), 0, 255).astype(np.uint8)
    shadow = np.zeros((480, 480), np.uint8); cv2.ellipse(shadow, (330, 420), (90, 25), 0, 0, 360, 1, -1)
    fr[shadow > 0] = (fr[shadow > 0] * 0.8).astype(np.uint8)
    fr[truth > 0] = (60, 90, 230)
    m = plate_mask(fr, room)
    iou = (m & truth).sum() / (m | truth).sum(); spill = (m & shadow & (1 - truth)).sum() / shadow.sum()
    assert iou > 0.93 and spill < 0.05, (iou, spill)
    print("mask ok: overlap", round(float(iou), 3), "shadow picked up", round(float(spill), 3))
