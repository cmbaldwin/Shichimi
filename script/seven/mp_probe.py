"""Baseline: MediaPipe Pose on a cropped Seven clip -> overlay montage. usage: mp_probe.py clip.mov out.png"""
import sys, cv2, numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
opt = vision.PoseLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path="tmp/pose/pose_landmarker_heavy.task"),
                                   running_mode=vision.RunningMode.VIDEO, min_pose_detection_confidence=0.2, min_pose_presence_confidence=0.2)
det = vision.PoseLandmarker.create_from_options(opt)
cap = cv2.VideoCapture(sys.argv[1]); tiles = []; i = 0; hit = 0; tot = 0
E=[(11,13),(13,15),(12,14),(14,16),(11,12),(23,24),(11,23),(12,24),(23,25),(25,27),(24,26),(26,28),(27,31),(28,32),(0,11)]
while True:
    ok, fr = cap.read()
    if not ok: break
    i += 1
    rgb = cv2.cvtColor(cv2.resize(fr, (512, 512)), cv2.COLOR_BGR2RGB)
    r = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int(i * 1000 / 60))
    tot += 1
    img = cv2.resize(fr, (256, 256))
    if r.pose_landmarks:
        hit += 1; L = r.pose_landmarks[0]
        for a, b in E: cv2.line(img, (int(L[a].x*256), int(L[a].y*256)), (int(L[b].x*256), int(L[b].y*256)), (0, 255, 0), 2)
    if i % 30 == 1: tiles.append(img)
cv2.imwrite(sys.argv[2], np.hstack(tiles[:8]))
print(sys.argv[1], "detected", hit, "/", tot)
