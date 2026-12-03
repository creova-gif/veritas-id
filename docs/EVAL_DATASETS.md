# Eval Dataset Runbook (T18)

How to acquire, license, manifest, and hash the datasets the Wave-2 eval
gate (`benchmarks/eval_gate.py`) requires. Contract: ADR-0002 §2.

## Datasets

| Env var | Dataset | License / access |
|---|---|---|
| `VERITAS_EVAL_FFPP` | FaceForensics++ | Research license — request access via the official form (faceforensics.com / github.com/ondyari/FaceForensics). Redistribution restricted; do NOT commit media. |
| `VERITAS_EVAL_ASVSPOOF` | ASVspoof 2019/5 (LA partition) | Free for research via Zenodo (doi:10.5281/zenodo.2520418 for 2019 LA). Audio — only usable if the detector stack scores audio; otherwise skip and rely on FF++ + OOD. |
| `VERITAS_EVAL_OOD` | Out-of-distribution set | Build from generators NOT in training data — e.g., DFDC sample, DeepfakeBench holdout generators, or commercial-generator outputs. n >= 200 scored files required for the gate. |

## Layout

```
<dataset-dir>/
  manifest.jsonl        # one JSON object per line
  <files...>            # referenced by "path" (relative to manifest dir)
```

`manifest.jsonl` row:

```json
{"path": "frames/vid001_f03.jpg", "label": "manipulated", "source": "ffpp_deepfakes", "generator": "Deepfakes"}
```

- `label`: `"authentic"`/`"real"`/`"bonafide"`/`0` → negative;
  `"manipulated"`/`"fake"`/`"deepfake"`/`1` → positive.
- `generator` (optional): records which forgery method produced the
  sample — needed for per-generator OOD analysis.
- `mime` (optional): overrides extension-derived MIME.
- Only `.jpg/.jpeg/.png` files are scored; others count as abstentions
  and FAIL the gate — keep manifests clean.

## Workflow

1. Download datasets to a local (uncommitted) dir, e.g. `~/datasets/`.
   Add `datasets/` to `.gitignore` — media must never enter the repo
   (AGENTS.md: no PII/PHI fixtures; dataset licenses forbid
   redistribution).
2. Build `manifest.jsonl` + extracted frames with
   `benchmarks/build_manifest.py` (requires `ffmpeg`/`ffprobe` on PATH):

   ```bash
   # FF++ (video -> frames; default 3 evenly-spaced frames/video)
   python benchmarks/build_manifest.py ffpp \
       --root ~/datasets/FaceForensics++ --out ~/datasets/ffpp \
       --frames-per-video 3
   # subset generators: --methods Deepfakes,Face2Face,FaceSwap,NeuralTextures

   # any existing real/fake image tree (e.g. OOD set)
   python benchmarks/build_manifest.py images --dir ~/datasets/ood_raw \
       --out ~/datasets/ood --real-name real --fake-name fake
   ```

   FF++ tips: keep `c23` (light compression) for the in-dist slice; add a
   `c40` manifest as a second slice if you want compression robustness.
   The `youtube-original` generator label marks real frames; manipulated
   rows carry the forgery method in `generator`.
3. Record `sha256sum manifest.jsonl` outputs in the PR description that
   first reports a gate PASS.
4. Run:

   ```bash
   VERITAS_EVAL_FFPP=~/datasets/ffpp \
   VERITAS_EVAL_OOD=~/datasets/ood \
   .venv/bin/python benchmarks/eval_gate.py --strict
   ```

5. On PASS, `docs/eval/gate-result.json` is written automatically —
   review it, then commit it as gate evidence.

## Dev subset

For local iteration before full datasets land: build a small synthetic
manifest (~50 authentic + 50 manipulated from any image source) to
exercise plumbing. It will NOT pass the gate (n too small for OOD,
metrics meaningless) — it exists only to smoke-test the harness.

## Detector weights (UnivFD adapter)

The `univfd` scorer needs two weight sources:

1. **CLIP backbone** — `openai/clip-vit-base-patch32` auto-downloads from
   Hugging Face on first `score()` (~600MB, cached in `~/.cache/huggingface`).
   Set `HF_HUB_OFFLINE=1` + pre-seed the cache for air-gapped deploys.
2. **Linear head** — `VERITAS_UNIVFD_HEAD=/path/to/head.pt`. Format:
   `state_dict` or `{"weight": [1,D], "bias": [1]}` where D matches the
   backbone's embedding dim (512 for ViT-B/32, 768 for ViT-L/14) and
   positive logit => fake. Train via `train_head.py` (below); do NOT
   commit weights to the repo — `sha256[:12]` is recorded in
   gate-result.json automatically.

**Backbone choice (dev-eval, `docs/eval/DEV_EXPERIMENTS.md`):**
`openai/clip-vit-large-patch14` is the current candidate — OOD AUC 0.705
vs 0.547 for ViT-B/32 on public substitute data. If L/14 is used, set
`VERITAS_UNIVFD_MODEL=openai/clip-vit-large-patch14` at serve time and
re-check the 400ms scored-path budget (D18) on production hardware.

`VERITAS_ML_ENABLED=1` activates scoring only when `gate_passed()`
authorizes the head's exact sha — see ADR-0002 §2.

## Training the head

`benchmarks/train_head.py` fits the linear probe on frozen CLIP features
from any manifest.jsonl dataset dir (same contract as eval_gate — use the
FF++ *train* split for training, keep test/OOD splits for the gate):

```bash
PYTHONPATH=src .venv/bin/python benchmarks/train_head.py \
    --manifest /path/to/ffpp-train --out /path/to/head.pt \
    --model openai/clip-vit-large-patch14 --epochs 150
```

(`--model` accepts any AutoModel vision encoder — CLIP and SigLIP
families verified; dev matrix in `docs/eval/DEV_EXPERIMENTS.md`.)

Features are cached to `<out>.features.npz` keyed by manifest sha256, so
re-runs are fast. Positive logit => manipulated, matching the adapter's
`P(authentic) = 1 - sigmoid(logit)` convention. The output's sha256[:12]
becomes `scorer_version` — record it when citing gate results.

**Train/eval split:** never split FF++ frames randomly — frames from the
same video must stay together or metrics inflate. Use the group-safe
split (keys on the manifest `video` field; per-file fallback for image
sets):

```bash
python benchmarks/build_manifest.py split \
    --manifest-dir ~/datasets/ffpp --out-train ~/datasets/ffpp-train \
    --out-eval ~/datasets/ffpp-eval --frac 0.2
```

## Artifact integrity note

`gate-result.json` records each dataset's `manifest_sha256` and counts —
that is the audit trail. `gate_passed()` enforces verdict/freshness/
scorer-id **and** requires the contracted dataset names (ffpp or
asvspoof + ood), but it cannot verify manifest *contents* are truly
FF++/ASVspoof. A PASS produced from substitute datasets under those env
names would mechanically activate the scorer — so only run
`eval_gate.py` against the contracted datasets when the artifact will
be used for activation. Dev runs should point `VERITAS_GATE_RESULT_PATH`
at a scratch location or accept that the artifact is dev-only.
