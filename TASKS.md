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
- [ ] ADR-0002: trust_score semantics + OOD threshold + serving policy (blocks detector work; see plan re-review D17–D20)
- [ ] Detector stack + dataset acquisition (FF++/ASVspoof manifest) + eval_gate OOD/artifact/--strict (T15/T18)
- [ ] Implement core pipeline + deterministic unit/eval tests
- [ ] Verify CI workflow passes (`ruff`/`mypy` or `cargo clippy`/`test` or `go test -race`)

## Wave 3: Launch & Design Partner Validation
- [ ] Publish clean README with reproducible benchmark numbers
- [ ] Run first external design-partner or open-source release
