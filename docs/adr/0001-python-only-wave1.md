# ADR-0001: Python-only Wave 1 — c2pa-python for sign+verify

- Status: Accepted (2026-11-30, eng review D3/D7-D16)
- Context: TASKS.md:5 requires C2PA manifest signing AND verification;
  PROJECT_SPEC.md:15 lists Rust/Python/WASM stacks. CEO review (D2 SCOPE
  REDUCTION, D3) deferred Rust SDK + WASM to TODOS.md.

## Decision

Wave 1 ships a single Python deployable: FastAPI service (`api/`) wrapping
the `veritas_id` package (`src/`), using the official `c2pa-python`
bindings (v0.39.0, c2pa-rs core) for both manifest signing and
verification. No Rust toolchain, no WASM, no ML scorer, no WebAuthn in
Wave 1 (deferrals recorded in TODOS.md with binding requirements).

## Consequences

- `POST /v1/verify` is open + rate-limited (D6); verdict enum is frozen
  lowercase-snake, versioned via `/v1/` path only.
- `trust_score` is reserved as `float | None` (null in Wave 1) so Wave-2
  ML scoring needs no schema change.
- Dev/demo signing uses generated CA+leaf certs and `ta_url=None`
  (spike-verified offline); production cert custody is out of scope.
- Rate limiting is in-process (slowapi) until the launch replica-count
  check; >1 replica requires `VERITAS_RATE_LIMIT_STORAGE=redis://`.
- Native crash containment is in-process exception guards; subprocess
  isolation is a launch-gate decision owned by the hosting choice (PEND-02).
- c2pa-python ships no `py.typed`; mypy strict uses a per-module override
  plus one targeted `type: ignore` in `sign.py`.

## Spike-verified API facts (c2pa-python 0.39.0)

- `Reader.try_create(None, stream, context=ctx)` auto-detects format,
  returns `None` for no-manifest, accepts seekable in-memory streams.
- `Builder.sign(signer, mime, src_stream, dest_stream)` returns MANIFEST
  bytes; the signed asset goes to `dest`.
- Signing requires EC P-256 PKCS#8 key, v3 cert chain (CA:TRUE CA + leaf),
  action with `digitalSourceType`; `ta_url=None` works offline.
- Trust anchors: `Settings.from_dict({"trust": {"trust_anchors": pem}})`;
  untrusted-but-valid shows state `Valid` + failure
  `signingCredential.untrusted` → verdict UNTRUSTED_SIGNER.
