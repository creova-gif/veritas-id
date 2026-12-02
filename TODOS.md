# TODOS

Deferred items from the 2026-11-30 CEO plan review (SCOPE REDUCTION mode).
Each entry records the decision answer and the requirement that must be
designed before implementation.

## Rust SDK crate + WASM bindings

- **Why deferred:** Wave 1 ships Python-only on `c2pa-python`, whose official
  bindings wrap the same `c2pa-rs` core — identical crypto path (D3 answer A).
- **Requirement before building:** measured need (e.g., browser/edge callers
  that cannot run Python, or a p95 budget the Python binding cannot meet).
- **Source:** PROJECT_SPEC.md:15 stack order deviation, recorded in ADR-001.

## ML trust score + detector stack + eval gate

- **Why deferred:** no unverified score reaches callers; the scorer, detector
  stack (PyTorch/NIM or pretrained), and the 0.96-AUC eval gate ship as ONE
  unit in Wave 2 (D4 answer A).
- **Requirement before building:** eval gate must include an OOD slice —
  in-distribution AUC on FaceForensics++/ASVspoof is a proxy; pure-ML
  detectors degrade to ~68% on unseen generators (D^3, CVPR'25).
- **Contract (amended 2026-12-01, eng re-review D17–D20):**
  `/v1/verify` already reserves `trust_score` (null). Wave 2 fills it
  only after the gate passes, and the score is a COMBINED
  provenance+authenticity signal (formula in ADR-002). Serving stays on
  `/v1/verify` sync with inference off the event loop; p95 re-baselined.
  The gate now includes an OOD pass/fail criterion and writes a recorded
  `docs/eval/gate-result.json` artifact that `get_scorer()` hard-checks —
  an unevaluated scorer cannot reach callers.
- **Wave-2 status (2026-12-02):** detector stack LANDED —
  `src/veritas_id/detectors/univfd.py` (frozen encoder + linear probe,
  backbone via `VERITAS_UNIVFD_MODEL`), `benchmarks/train_head.py`,
  `benchmarks/build_manifest.py`, hardened `gate_passed()`. Dev-eval on
  public substitute data: best OOD AUC 0.705 (CLIP ViT-L/14) vs the 0.80
  gate — matrix in `docs/eval/DEV_EXPERIMENTS.md`. Remaining: licensed
  FF++/OOD acquisition → retrain → `eval_gate.py --strict` → PASS
  activates `VERITAS_ML_ENABLED=1` automatically.

## WebAuthn attestation binding

- **Why deferred:** no wave task existed and the binding design is missing —
  nothing in the spec states what attests "this keyholder created/approved
  this artifact" (0A two-signal gap). Formalized per D5 answer A.
- **Requirement before building:** attestation MUST bind to the artifact
  hash — the WebAuthn signature/challenge must cover the C2PA asset digest,
  not just the API request. **Design doc now exists:**
  `docs/design/webauthn-binding.md` (challenge = domain-separated
  SHA-256 over asset+manifest digests+nonce; assertion verified
  server-side; attestation reported separately from trust_score).
  Remaining gate: implementation needs the credential-registration
  decision and a Python↔@simplewebauthn verification path (§7).
- **Stack note:** `@simplewebauthn` (Layer-1) remains the intended library.

## API-key auth + usage metering

- **Why deferred:** D6 chose open + rate-limited `/v1/verify` for Wave 1.
  Key issuance/storage is deferred with the unverified pricing model
  ($0.002/verification, $199/mo — premise table: unverified).
- **Requirement before building:** cost model proving unit economics;
  metering hooks should key on artifact hash + caller identity.
