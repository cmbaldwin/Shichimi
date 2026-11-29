"""Crop the Seven app screen recordings (782x1676) to a square around the cartoon figure.
Figure = saturated pixels (teal shirt, skin, hair) above the carousel; text and UI are grey/white.
Usage: crop.py <in_dir> <out_dir>  (needs numpy + opencv; ffmpeg does the lossless crop)"""
import sys, subprocess, cv2, numpy as np
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2]); dst.mkdir(exist_ok=True)
Y0, Y1 = 225, 1250          # hero area: below the header buttons, above the "All Exercises" carousel
rows = []
for f in sorted(src.glob("*.mov")):
    cap = cv2.VideoCapture(str(f)); box = None; n = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        n += 1
        if n % 3: continue
        hsv = cv2.cvtColor(fr[Y0:Y1, 30:752], cv2.COLOR_BGR2HSV)
        m = (hsv[..., 1] > 70) & (hsv[..., 2] > 90)
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        ys, xs = np.nonzero(m)
        if len(xs) < 200: continue
        b = (xs.min() + 30, ys.min() + Y0, xs.max() + 30, ys.max() + Y0)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    if box is None: print("NO FIGURE", f.name); continue
    m = max(16, int(0.06 * max(box[2] - box[0], box[3] - box[1])))
    x0, y0 = max(10, box[0] - m), max(Y0, box[1] - m)
    x1, y1 = min(772, box[2] + m), min(Y1, box[3] + m)
    w, h = (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2
    side = max(w, h)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0); _, fr0 = cap.read()
    bg = fr0[y0 + 4, x0 + 4][::-1]   # background colour next to the crop corner (RGB)
    out = dst / f.name
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(f), "-an",
                    "-vf", f"crop={w}:{h}:{x0}:{y0},pad={side}:{side}:(ow-iw)/2:(oh-ih)/2:color=0x{bg[0]:02x}{bg[1]:02x}{bg[2]:02x}",
                    "-c:v", "libx264", "-crf", "0", "-preset", "veryslow", "-pix_fmt", "yuv444p", "-r", "60", str(out)], check=True)
    x, y = x0, y0
    rows.append(f"{f.stem}\t{side}\t{x}\t{y}\t{box}")
    print(rows[-1], flush=True)
(dst / "crop_boxes.tsv").write_text("\n".join(rows) + "\n")
