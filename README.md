> **Field survey** — an exploration, not a shipping product.
> The instruments that came out of this practice: [`keelway-verify`](https://github.com/creova-gif/keelway/tree/main/pkgs/keelway-evidence) · [`attestline`](https://github.com/creova-gif/attestline)

<p align="center">
  <img src="brand/logo/veritas-primary.svg" alt="VeritasID" width="440"/>
</p>

[![CI](https://github.com/creova-gif/veritas-id/actions/workflows/ci.yml/badge.svg)](https://github.com/creova-gif/veritas-id/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Tier: field survey](https://img.shields.io/badge/tier-field%20survey-4A4D55.svg)](https://github.com/creova-gif)

# VeritasID: Cryptographic Identity, Deepfake Detection & Internet Trust Layer

- **Spec & GTM Doc:** [VeritasID: Cryptographic Identity, Deepfake Detection & Internet Trust Layer](https://docs.google.com/document/d/1iVnIt1N3He7pKTr1060meqkXACddo8YsD7HvqJJJr3Q/edit?usp=drivesdk&ouid=110227624285917376281)
- **Portfolio Strategy:** [Startup & Open-Source Cross-Project Strategy](https://docs.google.com/document/d/12Wpg5mMGnjnl2uhMBTOR0QqRzQj8kwfzTLpvLoRuB5Q/edit?usp=drivesdk&ouid=110227624285917376281)
- **Standards:** See `AGENTS.md`, `docs/adr/000-template.md`, and `docs/THREAT_MODEL.md`.
- **Brand:** Identity kit in `brand/` (tokens, logo, guidelines, print PDFs — see `brand/README.md`); marketing site in `site/` (static, no build).

## Wave 1 — verify API (implemented)

`POST /v1/verify` accepts `multipart/form-data` with a single `file` field
(JPEG/PNG, 25MB cap) and returns a C2PA provenance verdict:

```json
{"verdict": "valid|invalid_signature|untrusted_signer|no_manifest|unsupported_format|parse_error",
 "manifest_summary": {...}, "reason": null, "trust_score": null}
```

`trust_score` is reserved (always `null` in Wave 1 — ML scoring deferred to
Wave 2 behind the 0.96-AUC eval gate; see TODOS.md).

### Run

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
VERITAS_TRUST_ANCHORS_PATH=tests/fixtures/ca.pem .venv/bin/uvicorn api.main:app --port 8000
curl -F "file=@tests/fixtures/signed.jpg" http://127.0.0.1:8000/v1/verify
```

### Test / bench / demo

```bash
.venv/bin/pytest tests/ -q
PYTHONPATH=src VERITAS_TRUST_ANCHORS_PATH=tests/fixtures/ca.pem .venv/bin/python benchmarks/verify_bench.py
.venv/bin/python demo/demo.py   # against a running server
.venv/bin/python tools/gen_fixtures.py   # regenerate fixtures (keys stay in tmp)
```

Rate limit: 60 req/min/IP (`VERITAS_RATE_LIMIT` to override;
`VERITAS_RATE_LIMIT_STORAGE=redis://` required for multi-replica deploys).

## Benchmarks (measured, Apple Silicon dev machine)

| Path | p50 | p95 | Budget | Result |
|------|-----|-----|--------|--------|
| Crypto verify (NullScorer), `verify_bench.py` | 0.8ms | 5.0ms | 150ms | PASS |
| Scored path (NullScorer), `verify_bench.py --scored` | 0.6ms | 0.9ms | 400ms | PASS |

Detector dev-eval (public substitute data, gate correctly FAILs — see
`docs/eval/DEV_EXPERIMENTS.md` for the full matrix): best OOD AUC 0.705
(CLIP ViT-L/14 linear probe, 5,180 imgs / 3 generators). Scored-path
p95 with the L/14 scorer measured 266ms–1.1s under heavy host
contention — within budget on quiet hardware, flagged for D18 revisit.

## Wave 2 — detector stack (built, gate-closed)

`trust_score` stays `null` until `benchmarks/eval_gate.py` writes a PASS
artifact on the contracted datasets (FF++/ASVspoof + OOD ≥0.80 AUC).
Detector: frozen CLIP/SigLIP-family encoder + linear probe
(`src/veritas_id/detectors/univfd.py`), head trained by
`benchmarks/train_head.py`. Dataset runbook: `docs/EVAL_DATASETS.md`.
