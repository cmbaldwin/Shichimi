"""Stage 1b: cropped Seven clip -> SAM 3D Body (MHR) per frame. Figure mask/bbox come from the flat navy background,
or from an empty-room plate beside your own footage (mask.py, FILMING.md).
usage (venv tmp/sam3d/sam-3d-body/.venv, PYTHONPATH=tmp/sam3d/sam-3d-body, PYTORCH_ENABLE_MPS_FALLBACK=1):
  python script/seven/sam_extract.py clip.mov out.npz [--step 2]
Saves per processed frame: frame index, MHR model params / pose / shape / scale / hand, global rots, joint coords,
3D+2D keypoints, cam_t, focal, plus the figure masks (for analysis-by-synthesis later)."""
import sys, time, argparse, cv2, numpy as np, torch
from sam_3d_body import load_sam_3d_body, SAM3DBodyEstimator
from mask import find_plate, plate_mask

ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("out")
ap.add_argument("--step", type=int, default=2)   # fit.py optimises at 30 fps anyway
ap.add_argument("--ckpt", default="tmp/sam3d/ckpt")
a = ap.parse_args()

def figure_mask(fr):
    bg = np.median(np.concatenate([fr[:8].reshape(-1, 3), fr[-8:].reshape(-1, 3)]), 0)
    m = (np.abs(fr.astype(int) - bg).sum(-1) > 40).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 200]      # drop specks (UI dust, compression)
    return np.isin(lab, keep).astype(np.uint8)

dev = "mps" if torch.backends.mps.is_available() else "cpu"
model, cfg = load_sam_3d_body(f"{a.ckpt}/model.ckpt", device=dev, mhr_path=f"{a.ckpt}/assets/mhr_model.pt")
est = SAM3DBodyEstimator(sam_3d_body_model=model, model_cfg=cfg, human_detector=None, human_segmentor=None, fov_estimator=None)

cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 60
frames = []
while True:
    ok, fr = cap.read()
    if not ok: break
    frames.append(fr)
keys = ("pred_keypoints_3d", "pred_keypoints_2d", "pred_vertices", "pred_cam_t", "focal_length", "global_rot", "body_pose_params",
        "hand_pose_params", "scale_params", "shape_params", "expr_params", "pred_joint_coords", "pred_global_rots", "mhr_model_params")
R = {k: [] for k in keys}; idx, masks, boxes = [], [], []
t0 = time.time()
PLATE = find_plate(a.clip)                               # own footage: a still of the empty room beside the clip
for i in range(0, len(frames), a.step):
    rgb = cv2.cvtColor(frames[i], cv2.COLOR_BGR2RGB); m = figure_mask(frames[i]) if PLATE is None else plate_mask(frames[i], PLATE)
    ys, xs = np.nonzero(m); pad = 20
    bb = np.array([[max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, m.shape[1]), min(ys.max() + pad, m.shape[0])]], np.float32)
    o = est.process_one_image(rgb, bboxes=bb, masks=m[None])[0]
    for k in keys: R[k].append(np.asarray(o[k]))
    idx.append(i); masks.append(np.packbits(m)); boxes.append(bb[0])
    print(f"{i}/{len(frames)} {time.time() - t0:.0f}s", flush=True)
np.savez_compressed(a.out, frame=np.array(idx), fps=fps, n_frames=len(frames), size=np.array(frames[0].shape[:2]), bbox=np.array(boxes),
                    mask_bits=np.array(masks), **{k: np.stack(v) for k, v in R.items()})
print("saved", a.out, len(idx), "frames")
