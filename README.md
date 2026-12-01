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
