# Seven clips -> our own 3D exercise videos

Rebuilds each Seven demo clip (`seven-minute-workout-excercise-catalog/cropped/<clip>.mov`, gitignored) as our own
render: Meta SAM 3D Body reads the figure per frame, a whole-clip fit makes the motion smooth, grounded and loopable,
and Blender renders the MHR body (Apache-2.0) in our outfit. Media and `tmp/` are never committed.

## Stages (one clip)

| Stage | Script | Output (`tmp/seven/<clip>/`) |
|---|---|---|
| SAM 3D Body per frame (every 2nd frame) | `sam_extract.py` (venv `tmp/sam3d/sam-3d-body/.venv`) | `sam.npz` |
| Whole-clip fit: SAM 2D + joints, silhouette, smoothness, limits, floor, limb contacts, props, loop | `fit.py` | `fit/` (`verts.npy`, `fit.npz`, `cam.json`, `props.json`, `qa.json`, `prop_qa.png`, `stage1.npz`) |
| Outfit masks (garment from `outfit.json`) | `paint.py fit_dir` | `fit/masks.npy`, `fit/hair_shell.npy` |
| QA render (Workbench) / final (`--final`, Cycles) | `render.py` (Blender 4.4) | `ren/` or `final/` frames |
| Side by side + contact sheet | `compare.sh` | `tmp/seven/qa/<clip>.{mp4,png}` |
| Ranked QA (worst first) | `qa_sheet.py` | `tmp/seven/qa/summary.tsv`, `index.png` |

Props: `props.json` names the prop per clip (chair / wall); `props.py` places it from the video. Look: `outfit.json`
(part materials + garment cut heights); `measure_look.py` measures Seven's colours, waistband, hem and hair from a
fitted clip (also on our own renders, to calibrate).

## Batch across two machines

SAM needs the gated SAM 3D Body weights and runs only on this Mac. Escalante (always-on M1, 8 GB, no HF token or
other credential copied there) runs fit, paint and the QA render.

```sh
SAM_ONLY=1 script/seven/batch.sh > tmp/seven/batch_sam.log 2>&1 &      # this Mac: sam.npz for every clip
script/seven/escalante.sh setup                                         # once: Blender + venv under ~/seven-render
script/seven/escalante.sh push && script/seven/escalante.sh start 0/1   # Escalante: POST_ONLY batch, nice + nohup
while :; do script/seven/escalante.sh sync; sleep 900; done             # ship new sam.npz, pull results back
script/seven/escalante.sh status
```

`batch.sh` is resumable (a stage is skipped when its output exists) and shards with `SHARD=i/n`. `FIT_ARGS=--reuse-stage1`
reuses a clip's cached stage 1 when its start pose is unchanged. Vertex caches (`verts.npy`, ~50 MB a clip) stay on
the machine that fitted; anything can regenerate them from `fit.npz`.

## Outfit variants (no SAM, no fit)

`outfit.json` is the Seven-matched default. A variant is another outfit file plus a tag, so nothing is overwritten:
`paint.py fit --outfit outfit_style.json --tag style` writes `masks_style.npy`, and `render.py ... --outfit outfit_style.json
--tag style` reads it. `style.sh [clip ...]` does paint + Cycles final + QA for every fitted clip into `final_style/` and
`tmp/seven/qa/<clip>_style{,_loop}.{mp4,png}`; `YIELD=1` makes it wait while a base fit runs. On Escalante:
`escalante.sh style push-ups chair-squats` (now) and `escalante.sh style-queue` (all clips, nice 19, behind the base batch).
Cost: about 12.5 s a frame on Escalante (Cycles, 24 samples, 512 px), about 37 min a clip.

## Cloud archive (Cloudflare R2)

Local disks fill up (laptop 96%, Escalante 94% in Dec 2026), so the Seven data is archived to the private R2 bucket `shichimi-seven`
(created 2026-12-02, APAC, Standard). Decision: R2 over Google Cloud Storage because it costs about $0.40/month for ~35 GB (10 GB free, $0.015/GB after)
and has no egress fees, so a full restore is free. GCS Standard was ~$0.80/month plus ~$0.12/GB egress. Prices from memory, re-check before relying on them.
Contents: per-clip `sam.npz`, `fit*/` caches, final mp4/webp, QA sheets (`tmp/seven/**`) and the cropped clips. Render frames (`ren*/`, PNG/EXR) are not archived: regenerable.
Layout: `s3://shichimi-seven/seven/{tmp,cropped}`. Additive only: never add `--delete` to the sync.

One-time setup per machine (laptop and Escalante). The access key is yours to create; the agent never sees it:
1. Cloudflare dashboard, R2, Manage API tokens, Create: permission *Object Read & Write*, scope *only* `shichimi-seven`. Copy the Access Key ID, Secret and the account ID.
2. `~/.config/seven-r2.env` (chmod 600, never committed):
   ```
   R2_ACCOUNT_ID=...
   AWS_ACCESS_KEY_ID=...
   AWS_SECRET_ACCESS_KEY=...
   ```
3. The `aws` CLI is needed on the machine (laptop has it; Escalante: `brew install awscli` or the official pkg).
4. `script/seven/archive.sh push` (or `push <clip>`, `pull`, `ls`).
Safe to delete locally only after `ls` shows it uploaded: `fit*/verts.npy` of clips whose style renders are finished. Nothing pending may depend on it.

## TODO (planned 2026-12-02, do in a few days once the user'"'"'s token allocation resets): GPU pod for SAM + Cycles
User said "not now". Prepare, but do not rent anything or put credentials anywhere without the user:
1. `script/seven/pod/setup.sh`: CUDA PyTorch, the original facebook/sam-3d-body repo (the Mac uses an MPS port), Linux Blender 4.4, MHR model files, aws CLI. Reads the R2 creds from an env file.
2. `script/seven/pod/run.sh`: pull `cropped/` and any `sam.npz` from R2 (`archive.sh pull`), run SAM for the clips that lack it, render style/base frames with Cycles GPU, `archive.sh push` the results, then print "safe to delete the pod".
3. Checklist for the user: RunPod account and a Secure Cloud RTX 4090 pod (~$0.89/h; Community ~$0.34/h), a temporary read-only Hugging Face token (revoke afterwards), delete the pod when done (idle pods keep billing).
4. Measure real GPU speeds on one clip (SAM s/frame, Cycles s/frame) before the full run; the cost estimates (about $3-20 for every remaining render) are unmeasured guesses.
