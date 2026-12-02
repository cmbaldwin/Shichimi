"""Regenerate a fit's vertex cache from fit.npz (pose, camera, identity are all stored there): fit_dir/verts.npy.
usage: python script/seven/verts.py fit_dir [--check]   (--check compares with an existing verts.npy and writes nothing)
verts.npy (~50 MB a clip) and the .pc2 render caches are transient: batch.sh/style.sh rebuild them before a render and
delete them after, so disk holds only fit.npz (~1 MB) per figure. Same maths as the export in fit.py."""
import sys, numpy as np, torch
from mhr.mhr import MHR

fit = sys.argv[1]
z = np.load(f"{fit}/fit.npz")
mhr = MHR.from_files(device=torch.device("cpu"), lod=1)
P, t = torch.tensor(z["pose"], dtype=torch.float32), torch.tensor(z["cam_t"], dtype=torch.float32)
ID, SH = torch.tensor(z["identity"], dtype=torch.float32), torch.tensor(z["shape"], dtype=torch.float32).reshape(1, -1)
FLIP = torch.tensor([1.0, -1.0, -1.0])
V = []
with torch.no_grad():
    for s in range(0, len(P), 40):
        p = P[s:s + 40]; B = len(p)
        v, _ = mhr(SH.expand(B, -1), torch.cat([p, ID[None].expand(B, -1)], 1), torch.zeros(B, 72))
        V.append((v / 100 * FLIP + t[s:s + 40, None]).numpy())
V = np.concatenate(V)
Vw = (V - z["ORG"]) @ z["RW"].T
Vw[..., 2] -= np.minimum(Vw[..., 2].min(1), 0)[:, None]           # same floor guard as fit.py
Vw = Vw.astype(np.float32)
if "--check" in sys.argv:
    old = np.load(f"{fit}/verts.npy"); print("max abs diff (mm):", float(np.abs(old - Vw).max()) * 1000)
else:
    np.save(f"{fit}/verts.npy", Vw); print("wrote", f"{fit}/verts.npy", Vw.shape)
