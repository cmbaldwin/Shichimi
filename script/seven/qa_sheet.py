"""Batch QA: rank every fitted clip by its worst problem and stack the worst contact sheets first.
usage: python script/seven/qa_sheet.py [max_rows]   -> tmp/seven/qa/summary.tsv, tmp/seven/qa/index.png
Thresholds (score 1.0 = at the limit): floor penetration 1 cm, planted-limb drift 3 cm, loop seam jump 2x a normal
frame step. Clips without qa.json (not yet fitted with the current fit.py) are listed as 'missing'."""
import sys, json, glob, os, numpy as np, cv2

LIMITS = {"penetration_cm": 1.0, "drift_cm": 3.0, "seam_ratio": 2.0}
rows = []
for d in sorted(glob.glob("tmp/seven/*/")):
  c = os.path.basename(d.rstrip("/"))
  if c == "qa" or not os.path.exists(f"{d}sam.npz"): continue
  for fd in ["fit"] + [os.path.basename(x) for x in sorted(glob.glob(f"{d}fit_*")) if os.path.isdir(x)]:   # fit_female ...
    n = c + fd[3:]
    if fd != "fit" and not os.path.exists(f"{d}{fd}/qa.json"): continue
    q = json.load(open(f"{d}{fd}/qa.json")) if os.path.exists(f"{d}{fd}/qa.json") else None
    score = max(q[k] / v for k, v in LIMITS.items()) if q else -1
    flags = [k.split("_")[0] for k, v in LIMITS.items() if q and q[k] > v]
    rows.append((score, n, q, flags))
rows.sort(key=lambda r: -r[0])
with open("tmp/seven/qa/summary.tsv", "w") as f:
    f.write("clip\tscore\tflags\t" + "\t".join(LIMITS) + "\tloop_s\tprop\n")
    for score, n, q, flags in rows:
        f.write(f"{n}\t{score:.2f}\t{','.join(flags) or ('missing' if q is None else 'ok')}\t" +
                ("\t".join(str(q[k]) for k in LIMITS) + f"\t{q['loop_s']}\t{q['prop']}" if q else "\t\t\t\t") + "\n")
tiles = []
for score, n, q, flags in rows[:int(sys.argv[1]) if len(sys.argv) > 1 else 30]:
    p = f"tmp/seven/qa/{n}.png"
    if q is None or not os.path.exists(p): continue
    img = cv2.resize(cv2.imread(p), (1536, 384))
    head = np.zeros((36, 1536, 3), np.uint8); bad = bool(flags)
    txt = f"{n}  score {score:.2f}  " + "  ".join(f"{k} {q[k]}" for k in LIMITS) + ("  FLAG: " + ",".join(flags) if bad else "")
    cv2.putText(head, txt, (8, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (80, 80, 255) if bad else (200, 200, 200), 2)
    tiles += [head, img]
if tiles: cv2.imwrite("tmp/seven/qa/index.png", np.vstack(tiles))
print(f"{len(rows)} clips, {sum(1 for r in rows if r[3])} flagged, {sum(1 for r in rows if r[2] is None)} missing qa.json")
for score, n, q, flags in rows[:10]: print(f"  {n:32s} {score:5.2f} {','.join(flags) or ('missing' if q is None else 'ok')}")
