# veritas-id — Execution Checklist

## Wave 1: Day 1–5 Setup
- [ ] Initialize sdk/ (Rust/Python), api/ (FastAPI), and docs/THREAT_MODEL.md
- [ ] Implement C2PA manifest signing & verification for JPEG/PNG assets
- [ ] Expose POST /v1/verify returning cryptographic status + trust score
- [ ] Ship a 10-asset demo comparing Signed vs. Tampered/Unverified outputs

## Wave 2: MVP & Eval Gate
- [ ] Write ADR-001 in `docs/adr/`
- [ ] Implement core pipeline + deterministic unit/eval tests
- [ ] Verify CI workflow passes (`ruff`/`mypy` or `cargo clippy`/`test` or `go test -race`)

## Wave 3: Launch & Design Partner Validation
- [ ] Publish clean README with reproducible benchmark numbers
- [ ] Run first external design-partner or open-source release
