"""Stage 1: cropped Seven clip -> per-frame MediaPipe landmarks, smoothed. usage: mp_extract.py clip.mov out.npz
Saves world (N,33,3 metres, hip-centred, x right / y down / z away), img (N,33,2 normalised), vis (N,33), fps."""
import sys, cv2, numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

def smooth(a, sigma=2.0):                       # zero-phase gaussian along axis 0, reflect-padded
    r = int(sigma * 3); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    p = np.pad(a, [(r, r)] + [(0, 0)] * (a.ndim - 1), mode="reflect")
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, p)

det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path="tmp/pose/pose_landmarker_heavy.task"),
    running_mode=vision.RunningMode.VIDEO, min_pose_detection_confidence=0.2, min_pose_presence_confidence=0.2, min_tracking_confidence=0.2))
cap = cv2.VideoCapture(sys.argv[1]); fps = cap.get(cv2.CAP_PROP_FPS) or 60
W, I, V = [], [], []; n = 0
while True:
    ok, fr = cap.read()
    if not ok: break
    n += 1
    r = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(cv2.resize(fr, (512, 512)), cv2.COLOR_BGR2RGB)), int(n * 1000 / fps))
    if r.pose_world_landmarks:
        w, l = r.pose_world_landmarks[0], r.pose_landmarks[0]
        W.append([[p.x, p.y, p.z] for p in w]); I.append([[p.x, p.y] for p in l]); V.append([p.visibility for p in l])
    else:
        W.append(None); I.append(None); V.append(None)
def fill(L, shape):
    a = np.array([x if x is not None else np.full(shape, np.nan) for x in L], float)
    for j in np.ndindex(*shape):
        v = a[(slice(None),) + j]; ok = ~np.isnan(v)
        a[(slice(None),) + j] = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])
    return a
W, I, V = fill(W, (33, 3)), fill(I, (33, 2)), fill(V, (33,))
np.savez(sys.argv[2], world=smooth(W), img=smooth(I), vis=V, fps=fps, raw_world=W)
print(sys.argv[1], len(W), "frames")
