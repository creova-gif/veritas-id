# veritas-id — Execution Checklist

> **Deferral status (2026-12-01, CEO+eng review):** Wave 1 is Python-only —
> Rust SDK/WASM, ML trust score + eval gate, WebAuthn binding design, and
> API-key metering are DEFERRED; see TODOS.md and docs/adr/0001-python-only-wave1.md.
> "/v1/verify returning trust score" below means the reserved `trust_score`
> field (null until Wave 2); crypto status + provenance verdict ships now.

## Wave 1: Day 1–5 Setup
- [x] Initialize api/ (FastAPI) + docs/THREAT_MODEL.md — Python-only per ADR-0001 (Rust/WASM deferred)
- [x] Implement C2PA manifest signing & verification for JPEG/PNG assets
- [x] Expose POST /v1/verify returning cryptographic status + provenance verdict (trust_score reserved null; ML scoring -> Wave 2)
- [x] Ship demo comparing Signed vs. Tampered/Unverified outputs (demo/demo.py + fixtures; expanded to 10 assets in Wave 2)

## Wave 2: MVP & Eval Gate
- [x] Write ADR-001 in `docs/adr/` (docs/adr/0001-python-only-wave1.md)
- [x] ADR-0002: trust_score semantics + OOD threshold + serving policy (docs/adr/0002-trust-score-semantics.md)
- [x] Eval gate v2: manifest.jsonl contract, OOD AUC>=0.80/n>=200, --strict, gate-result.json artifact (benchmarks/eval_gate.py)
- [x] gate_passed() hard check — scorer activation requires fresh PASS artifact (src/veritas_id/scoring.py)
- [x] Dataset acquisition runbook (docs/EVAL_DATASETS.md)
- [x] Detector stack: UnivFD adapter (src/veritas_id/detectors/univfd.py, backbone via VERITAS_UNIVFD_MODEL) + train_head.py + ml extra; dev-eval matrix in docs/eval/DEV_EXPERIMENTS.md — best dev OOD 0.705 (CLIP ViT-L/14), gate correctly FAILs pending FF++
- [ ] eval_gate PASS on real FF++/OOD data — needs licensed datasets (docs/EVAL_DATASETS.md), then train head on FF++ train split and rerun gate
- [ ] Implement core pipeline + deterministic unit/eval tests
- [ ] Verify CI workflow passes (`ruff`/`mypy` or `cargo clippy`/`test` or `go test -race`)

## Wave 3: Launch & Design Partner Validation
- [x] Publish clean README with reproducible benchmark numbers (README.md Benchmarks section; site live at creova-gif.github.io/veritas-id)
- [ ] Run first external design-partner or open-source release
