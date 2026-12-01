# Threat Model
- **Assets:** API credentials, tenant data (`org_id`), execution logs, downstream tools.
- **Trust Boundaries:** Client -> Gateway -> Sandbox -> Secret Manager / Storage.
- **Mitigations:** Strict schema validation, `org_id` tenant scoping, GCP Secret Manager + OIDC, `gitleaks` in CI.

## VeritasID Wave-1 scope (2026-12-01, eng review T9)

The generic tenant/GCP notes above describe the portfolio template, not
this service. Actual Wave-1 surface:

- **Assets:** uploaded media bytes (untrusted), C2PA manifests, dev signing
  certs. No tenant data, no persistence, no PII stored.
- **Trust boundaries:** Client -> FastAPI `POST /v1/verify` -> c2pa-python
  (native c2pa-rs) -> bundled/dev trust anchors. No remote calls: remote
  manifest fetch and OCSP verification are disabled via c2pa Context
  (`verify.remote_manifest_fetch=false`, `verify_ocsp=false`).
- **Abuse surface (D6 open endpoint):** arbitrary file upload -> parser
  DoS. Mitigations: 25MB cap enforced by mid-stream byte counting
  (Content-Length untrusted), magic-byte allowlist JPEG/PNG, per-IP rate
  limit (slowapi, 60/min default), no persistent writes. NOTE: Starlette
  `UploadFile` spools to an auto-cleaned temp file past ~1MB — accepted,
  documented; files are never written to durable storage.
- **Signing path:** dev/demo certs generated at fixture-build time; private
  keys never committed (AGENTS.md). Production cert custody out of scope.
- **Trust store:** c2pa-python version is pinned (`==0.39.0`); CAI trust
  anchors update procedure = bump pinned version + refresh
  `VERITAS_TRUST_ANCHORS_PATH` PEM, reviewed at release. Staleness metric
  (`trust_store_age_days`) is a Wave-2 observability item; Wave-1 runbook:
  INVALID_SIGNATURE/UNTRUSTED_SIGNER spikes -> check anchor freshness first.
- **Rate-limit bypass:** behind a reverse proxy, configure trusted proxy
  headers (uvicorn `--proxy-headers`) or X-Forwarded-For spoofing defeats
  per-IP limits. Multi-replica deploys MUST set
  `VERITAS_RATE_LIMIT_STORAGE=redis://` — in-process limiting is
  decorative at >1 replica (OV-6 launch gate).
