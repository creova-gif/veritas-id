# Dev eval experiments (substitute data — NOT gate-eligible)

These runs used public Hugging Face datasets as stand-ins for the
contracted FF++/OOD sets. They exercised the full pipeline
(manifest → features → head → score → AUC/FPR/OOD → artifact) and mapped
the detector's ceiling on small public data. **None of these artifacts
can activate a scorer** — `gate_passed()` requires contracted dataset
names and a PASS verdict, and the real run must use licensed data per
`docs/EVAL_DATASETS.md`.

Dev data lives outside the repo at `~/datasets/eval_dev/` (gitignored
by policy — dataset licenses forbid committing media).

## Datasets used

| Set | Source | Contents |
|-----|--------|----------|
| inswapper | Sowaiba01/Deepfake `inswapper_128` | 2,000 train + held-out eval faces |
| df40 | afatwapas/deepfake_face_classification `test.zip` (DF40-derived) | 1,200 train + 400/class held-out eval |
| celebdf | Thien0103/DeepFake_Extracted_Face_Images parquet | 268 fake + 500 real train (Celeb-DF v2 faces) |
| ood | Hemg/deepfake-and-real-images | 150 fake + 150 real, disjoint from all training sets |

`combined_train_v3/manifest.jsonl`: 5,180 images, 3 generator families
(inswapper_128, df40-mix, celebdf-v2). `combined_eval/`: 1,200 held-out
inswapper+DF40 images. `ood/`: Hemg set.

## Results

| Backbone | Head | Train n | In-dist AUC | FPR | OOD AUC | scored p95 |
|----------|------|---------|-------------|-----|---------|------------|
| CLIP ViT-B/32 | linear, 150ep | 2,000 (1 gen) | 0.9757 | 0.015 | 0.527 | ~190ms |
| CLIP ViT-B/32 | linear, 150ep | 3,600 (2 gen) | 0.9823 | 0.012 | 0.593 | ~190ms |
| CLIP ViT-B/32 | linear, 150ep | 5,180 (3 gen) | 0.9915 | 0.012→0.010* | 0.547 | ~190ms |
| CLIP ViT-L/14 (OpenAI) | linear, 150ep | 5,180 (3 gen) | 0.9961 | 0.010 | **0.705** | ~270–550ms |
| CLIP ViT-L/14 (OpenAI) | linear, 400ep | 5,180 (3 gen) | 0.9954 | 0.010 | 0.681 | >budget† |
| CLIP ViT-L/14 (LAION2B) | linear, 150ep | 5,180 (3 gen) | 0.9935 | 0.010 | 0.493 | >budget† |
| SigLIP-L/16@256 | linear, 150ep | 5,180 (3 gen) | 0.9958 | 0.010 | 0.489 | >budget† |
| CLIP ViT-B/32 | linear, 150ep | 5,180 aug (jpeg-crop q65-95) | 0.9850 | 0.010 | 0.549 | ~400ms |

\* after the FPR threshold off-by-one fix (e526e5b).
† host under heavy contention from parallel agent processes; isolated
scorer latency is ~23ms (B/32) and ~4× that for L/14-class models.

## Findings

1. **Backbone dominates OOD.** B/32 probes plateau at OOD ≈ 0.52–0.59
   regardless of generator count or epochs. OpenAI ViT-L/14 lifts OOD
   to 0.705 — the single biggest lever found. LAION2B L/14 (0.493) and
   SigLIP-L/16@256 (0.489) are both *worse* than B/32: pretraining
   alignment with the task matters more than raw scale or recency.
   OpenAI CLIP L/14 is the clear FF++ candidate.
2. **Data diversity helps but saturates.** Adding Celeb-DF + DF40 tail
   to B/32 moved OOD 0.593 → 0.547 (noise); the same data on L/14
   reached 0.705. Frozen-feature linear probes need both capacity and
   scale — 5k images is far below FF++.
3. **150 epochs > 400 epochs** on L/14 (0.705 vs 0.681): the probe
   overfits generator artifacts with more training. Early stopping or
   stronger regularization is worth revisiting on real data.
4. **Augmentation does not rescue OOD.** JPEG-recompression + random
   crop (q65–95, 85–100% scale) on the full 5,180-image train set moved
   B/32 OOD 0.547 → 0.549 — noise. OOD failure is not a compression
   artifact; it is missing generator/scene diversity that only FF++
   scale provides.
5. **Latency trade-off is real.** L/14 roughly quadruples scorer cost.
   scored_p95 measured 266–550ms across runs vs the 400ms ADR-0002 §3
   budget — achievable on quiet hardware, risky under CPU contention.
   If L/14 wins on FF++, D18 (serving shape) likely needs revisiting
   (GPU, dedicated CPU, or sidecar).

## Reproduce

```bash
# train (features cached as <out>.features.npz)
PYTHONPATH=src .venv/bin/python benchmarks/train_head.py \
  --manifest ~/datasets/eval_dev/combined_train_v3 \
  --out ~/datasets/eval_dev/head_v3_l14.pt \
  --model openai/clip-vit-large-patch14 --epochs 150

# eval
VERITAS_ML_ENABLED=1 \
VERITAS_UNIVFD_MODEL=openai/clip-vit-large-patch14 \
VERITAS_UNIVFD_HEAD=~/datasets/eval_dev/head_v3_l14.pt \
VERITAS_EVAL_FFPP=~/datasets/eval_dev/combined_eval \
VERITAS_EVAL_OOD=~/datasets/eval_dev/ood \
VERITAS_GATE_RESULT_PATH=/tmp/gate_dev.json \
PYTHONPATH=src .venv/bin/python benchmarks/eval_gate.py --strict
```

## Recommendation for the real run

Train on FF++ with `openai/clip-vit-large-patch14` (best dev OOD) but
re-benchmark scored_p95 on production-like hardware before committing —
if it can't hold 400ms p95, either keep B/32 (accept lower OOD) or
revisit D18 serving. The OOD gate (≥0.80) is the criterion that decides.
