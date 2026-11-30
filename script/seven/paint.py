"""Stage 2b: outfit masks on the MHR mesh. usage: python paint.py fit_dir [--outfit outfit.json] [--tag style]
The garment is part of the outfit, not of the clip: cut heights and shapes come from outfit.json "garment" and are
laid out on the neutral MHR rest mesh, so every clip wears the same clothes. Writes fit_dir/masks.npy (vertices x 3:
shirt, shorts, hair; soft 0..1, sharpened in the shader so borders run straight through triangles) and labels.npy.
ponytail: plain garments only; a user photo is a texture projected through the fit camera later, not a mask here."""
import os, sys, json, numpy as np, torch
from mhr.mhr import MHR

fit = sys.argv[1]
TAG = ("_" + sys.argv[sys.argv.index("--tag") + 1]) if "--tag" in sys.argv else ""   # outfit variant: masks_<tag>.npy
OUT = json.load(open(sys.argv[sys.argv.index("--outfit") + 1] if "--outfit" in sys.argv
                     else os.path.join(os.path.dirname(os.path.abspath(__file__)), "outfit.json")))
G = OUT["garment"]
m = MHR.from_files(device=torch.device("cpu"), lod=1); ch = m.character; JN = ch.skeleton.joint_names
with torch.no_grad(): v, sk = m(torch.zeros(1, 45), torch.zeros(1, 204), torch.zeros(1, 72))
VR = v[0].numpy() / 100; J = sk[0, :, :3].numpy() / 100           # rest pose: x lateral, y up, z forward (metres)
x, y, z = VR.T; NV = len(VR)
ix, w = np.asarray(ch.skin_weights.index), np.asarray(ch.skin_weights.weight)
dom = np.array([JN[i] for i in ix[np.arange(NV), w.argmax(1)]])
faces = np.asarray(ch.mesh.faces)
nb = [[] for _ in range(NV)]
for a, b, c in faces: nb[a] += [b, c]; nb[b] += [a, c]; nb[c] += [a, b]
nb = [np.unique(n) for n in nb]
def diffuse(f, n):                                               # smooth a 0/1 region along the surface
    for _ in range(n): f = np.array([0.4 * f[i] + 0.6 * f[nb[i]].mean() for i in range(NV)])
    return f
ss = lambda d, wd=0.006: np.clip(0.5 + d / (2 * wd), 0, 1)       # soft step across a few mm
J_ = lambda n: J[JN.index(n)]

thigh = np.char.startswith(dom, "l_upleg") | np.char.startswith(dom, "r_upleg") | (dom == "root")
if G["hem"] < 0.5: thigh = thigh | np.char.startswith(dom, "l_lowleg") | np.char.startswith(dom, "r_lowleg")   # leggings
shorts = ss(G["waist"] - y) * ss(y - G["hem"]) * diffuse(thigh.astype(float), 3)
neck_y = J_("c_neck")[1]; front = z > J_("c_spine3")[2]
skin_top = np.where(front, y > neck_y - G["neck_front"], y > neck_y - G["neck_back"])       # scoop neckline
strap = np.abs(np.abs(x) - G["strap_x"]) < G["strap_w"] / 2
body = (np.char.startswith(dom, "c_spine") | (dom == "root")) | (np.char.endswith(dom, "clavicle") & strap)
shirt = diffuse((body & (~skin_top | (strap & (y < neck_y + 0.02)))).astype(float), 6) * ss(y - G["waist"] + G["overlap"])
if G.get("sleeve"):                                  # fitted tee: sleeves this far down the upper arm from the shoulder
    for sd in ("l_", "r_"):
        arm = np.char.startswith(dom, sd + "uparm") | np.char.endswith(dom, sd + "clavicle")
        near = np.linalg.norm(VR - J_(sd + "uparm"), axis=1) < G["sleeve"]
        shirt = np.maximum(shirt, diffuse((arm & near).astype(float), 4) * ss(y - G["waist"] + G["overlap"]))
    shirt = np.maximum(shirt, diffuse((np.char.endswith(dom, "clavicle") & ~skin_top).astype(float), 4))   # shoulders covered
eye_y, head_z = J_("l_eye")[1], J_("c_head")[2]
head = np.char.startswith(dom, "c_head") | np.char.startswith(dom, "c_neck")
hair = head * np.maximum(ss(y - (eye_y + G["hairline_front"]), 0.008), ss(head_z - 0.03 - z, 0.01) * ss(y - (eye_y - G["hairline_back"]), 0.008))
M = np.stack([np.clip(shirt, 0, 1), shorts, hair], 1).astype(np.float32)
# head anchors for attached hair pieces (ponytail): back-of-head point at the given height, two neighbours across, crown, nape
hv = np.flatnonzero(head)
ph = hv[np.argmin(np.abs(y[hv] - (eye_y + G.get("ponytail_height", 0.03))) * 4 + VR[hv, 2])]   # most posterior near that height
side = hv[np.argsort(np.abs(y[hv] - y[ph]) + np.abs(VR[hv, 2] - VR[ph, 2]))]
lft = side[np.argmax(x[side[:40]])]; rgt = side[np.argmin(x[side[:40]])]
crown = hv[np.argmax(y[hv])]; nape = hv[np.argmin(y[hv] + 2 * np.abs(x[hv]) - VR[hv, 2])]
np.save(f"{fit}/head_ref{TAG}.npy", np.array([ph, lft, rgt, crown, nape], np.int64))
np.save(f"{fit}/masks{TAG}.npy", M)
np.save(f"{fit}/hair_shell{TAG}.npy", (hair * np.clip((y - eye_y) / 0.12, 0.25, 1)).astype(np.float32))   # volume: fuller on the crown
lab = np.zeros(NV, np.int8); lab[M[:, 1] > 0.5] = 1; lab[M[:, 0] > 0.5] = 2; lab[M[:, 2] > 0.5] = 3   # skin, shorts, shirt, hair
np.save(f"{fit}/labels{TAG}.npy", lab)
print("vertices: shirt", int((M[:, 0] > 0.5).sum()), "shorts", int((M[:, 1] > 0.5).sum()), "hair", int((M[:, 2] > 0.5).sum()))
