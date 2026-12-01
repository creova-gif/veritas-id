# VeritasID — CEO Plan Review Working Plan

Review of `PROJECT_SPEC.md` + `TASKS.md` (Wave 1–3). Date: 2026-11-30.
Skill: /plan-ceo-review. Review depth: implementation-ready. Mode: TBD (0E).

## Plan under review (verbatim scope)

Wave 1 (Day 1–5): init sdk/ (Rust/Python), api/ (FastAPI), docs/THREAT_MODEL.md;
C2PA manifest sign+verify for JPEG/PNG; POST /v1/verify returning cryptographic
status + trust score; 10-asset demo (Signed vs Tampered/Unverified).
Wave 2 (MVP + eval gate): ADR-001, core pipeline + deterministic unit/eval tests,
CI green (ruff/mypy or cargo clippy/test).
Wave 3 (launch): README with reproducible benchmarks, first design partner/OSS release.
Thresholds: p95 C2PA verify <150ms; >=0.96 ROC-AUC FaceForensics++/ASVspoof;
<=1% FPR on compressed authentic media. Pricing: $0.002/verification or $199/mo.

## Pre-review system audit

- veritas-id has NO .git (plain dir inside ~ home-repo, branch copilot/vscode-mpgdueco-6p31, remote killimoai->github.com/creova-gif/Kilimoai.git). Platform: GitHub. Base branch fallback: main. Git-diff audits n/a — greenfield.
- Repo contents: AGENTS.md, PROJECT_SPEC.md, TASKS.md, README.md, pyproject.toml, .github/workflows/ci.yml, docs/THREAT_MODEL.md, docs/adr/000-template.md, src/veritas_id/__init__.py (healthcheck stub), tests/test_smoke.py.
- No TODO/FIXME/HACK/XXX markers found.
- Prior learnings applied: fastapi-get-type-hints-nested-models (define Pydantic request models at module scope); src-multi-package-init-circular-import (keep sdk __init__ imports leaf-only); python-ts-verifier-parity (verify crypto claims per-runtime); idempotency-before-single-use-dry-run ordering.
- Design doc: none for this branch (verified ~/.gstack/projects/justinmafie/ directly). User declined /office-hours (D1 -> B, skip; exact scope: proceed with standard review on spec as written).
- Brain cache: unavailable (helper hung on network; no digests). Learnings: 10 loaded.
- Landscape (web search, read-only): ~30 mature detection vendors; Truepic = C2PA provenance platform closest to this thesis; detectors ~92-96% vendor-claimed; C2PA manifest stripping >85% of distribution channels (U Maryland study via AFIP guide); C2PA identity assertions deferred to separate WG; pure-ML detectors fail OOD (sink-label, Ojha et al.; D^3 CVPR'25 OOD ~68%). Sources: riskinsight-wavestone radar, firsttomarket category analysis, afip.org guide, INMA, RAND commentary, arxiv 2302.10174, CVPR2025 D^3.
- DESIGN_SCOPE: none — API/SDK only, no UI. Section 11 skipped.

## Reality rows (0B)

| row | verdict | evidence |
|---|---|---|
| premise-table | finding | unverified=2 of 6 claims (see table below) |
| already-done | pass | no git repo in veritas-id; greenfield, nothing to collide with (ls -d .git -> absent) |
| surface-check | pass | POST /v1/verify is new (TASKS.md:6, spec); ci.yml:11 ruff/mypy/pytest all real; AGENTS.md:5 toolchain real |
| binding-decisions | pass | AGENTS.md:3 ADR required; :5 mypy --strict + no bare except; :8 deterministic tests; :9 no secrets/PII fixtures. Context-recovery decisions are other-project (agent-native-sdk), non-binding here |
| numbers | finding | all four spec numbers are [estimated]: <150ms (SPEC:18), 0.96 AUC (SPEC:18), <=1% FPR (SPEC:18), $0.002/$199 (SPEC:12) — no measured baseline exists |
| deferred-asks | pass | no linked issue |
| pr-count | pass | no .gstack/ship-policy.json; default 1 PR/wave -> 3 waves = 3 PRs; queue cost low, waves are sequential |

### Premise table

| premise | claim | receipt | verdict |
|---|---|---|---|
| C2PA proves media origin | Manifest signature verifies provenance claims | SPEC:9,21; AFIP guide (verifies claims, not truth); U Maryland: >85% strip rate | verified w/ caveat — coverage is the weak link |
| WebAuthn proves human origin | Attestation ties a human keyholder to a request | SPEC:9; @simplewebauthn is Layer-1 | verified — but binding WebAuthn->media artifact is unspecified (gap) |
| ML detectors hit 0.96 AUC | On FaceForensics++/ASVspoof | SPEC:18; Ojha et al. sink-label; D^3 OOD ~68% | verified for seen generators; degrades OOD — benchmark is a proxy for real traffic |
| p95 C2PA verify <150ms | Local manifest verify is fast | SPEC:18; c2pa-rs is native Rust | verified plausible for crypto-only path; end-to-end incl. ML scoring will not be 150ms — two different latencies conflated |
| $0.002/verification viable | Undercuts $0.003-0.05/image market | SPEC:12; truthscan comparison table | unverified — needs cost model; only viable if C2PA fast path is near-free |
| $199/mo tier viable | Flat tier for SMBs | SPEC:12 | unverified — no unit-economics basis yet |

REALITY: premise-table finding unverified=2 (pricing claims lack cost model) antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:48
REALITY: already-done pass greenfield no-repo antigravity/veritas-id/PROJECT_SPEC.md:1
REALITY: surface-check pass all named commands/routes real antigravity/veritas-id/.github/workflows/ci.yml:11
REALITY: binding-decisions pass AGENTS.md rules bind; other-project decisions non-binding antigravity/veritas-id/AGENTS.md:3
REALITY: numbers finding all spec numbers [estimated], no measured baseline antigravity/veritas-id/PROJECT_SPEC.md:12
REALITY: numbers finding <150ms p95 and 0.96 AUC both [estimated]; pricing $0.002/$199 unverified antigravity/veritas-id/PROJECT_SPEC.md:18
REALITY: deferred-asks pass no linked issue — antigravity/veritas-id/TASKS.md:1
REALITY: pr-count pass 3 waves -> 3 PRs default antigravity/veritas-id/TASKS.md:3

## 0A. Premise challenge

Real problem: platforms/newsrooms/KYC teams cannot programmatically answer "did
this media or API request come from a verified human or authorized agent?"
Target outcome: one /v1/verify call returns provenance status + trust verdict a
developer can act on. Do-nothing cost: customers keep shipping blind — fraud
passes KYC, synthetic media enters feeds, no agent-auth story.
Does the plan solve the pain directly or a proxy? Mostly direct, with three
premise risks:
1. Coverage: C2PA signs only what tools that opted in produced; >85% of channels
   strip manifests. Most real-world media arrives unsigned, so the ML detector
   carries the verdict — and pure-ML detection is the least reliable leg.
2. Two-signal gap: WebAuthn proves a registered keyholder made a request; C2PA
   proves media provenance. The spec never binds them — nothing in the plan
   states what attests "this keyholder created/approved this artifact."
3. Benchmark proxy: 0.96 AUC on FF++/ASVspoof is a dataset metric; OOD detection
   on unseen generators is the known failure mode (~68% OOD, D^3). A gate that
   only measures in-distribution AUC will pass a product that fails in the wild.

## 0B. Existing code leverage

In-repo: nothing (healthcheck stub). Reuse ladder resolves at Layer 1 deps:
- c2pa-rs (official CAI Rust SDK) -> PyO3/WASM per SPEC:15 — do not hand-roll manifest parsing.
- @simplewebauthn (TS) for WebAuthn — do not hand-roll attestation.
- PyTorch/NIM or pretrained detectors (e.g., UFD-style CLIP features) — do not train from scratch in Wave 1.
- FastAPI + Pydantic v2 (already pinned, pyproject.toml:5).
Rebuild justification: none needed; every sub-problem maps to a maintained lib.

## 0C. Dream state

  CURRENT STATE                  THIS PLAN                     12-MONTH IDEAL
  spec + healthcheck stub   ---> sdk+api, /v1/verify,     ---> the verification layer devs embed:
                                 demo, ADR-001, eval            provenance + WebAuthn binding +
                                 gate, launch                     OOD-robust detectors, durable
                                                                  signatures (cloud manifest store),
                                                                  trust-list governance, paying
                                                                  design partners

This plan moves toward the ideal but leaves the three biggest structural pieces
(coverage fallback, signal binding, durable provenance) unaddressed.

## Decision ledger

| ID | Owner | Contract / evidence | Current | Proposed | Status | Exact approval and scope |
|---|---|---|---|---|---|---|
| D1 | user | run /office-hours first? | no design doc exists | A) run inline B) standard review | approved-B | ask_user_question answer 2026-11-30; scope: standard review on spec as written |
| D2 | user | review mode | none | four modes | approved-SCOPE REDUCTION | ask_user_question answer 2026-11-30; full 11-section review under reduction posture |
| DEF-01 | user | Wave-1 language surface | SPEC:15 Rust (c2pa-rs/ring -> WASM/PyO3) + Python + TS; build needs cargo+maturin | A) Python-only Wave 1 on c2pa-python (official bindings wrap same Rust core); Rust/WASM -> TODOS B) keep Rust crate in Wave 1 | deferred | D3 answer A 2026-11-30; scope: Wave 1 = Python-only c2pa-python; Rust/WASM to TODOS.md |
| DEF-02 | user | /v1/verify response shape | TASKS.md:6 "cryptographic status + trust score"; trust score implies ML detectors (SPEC:15 PyTorch/NIM, SPEC:18 0.96 AUC gate) | A) Wave 1 returns crypto status only; trust_score reserved, scoring -> Wave 2 w/ eval gate B) keep ML scoring in Wave 1 | deferred | D4 answer A 2026-11-30; scope: Wave 1 crypto-only response; score + detectors + eval gate to Wave 2 |
| DEF-03 | user | WebAuthn scheduling | SPEC:15 @simplewebauthn in stack; no wave task exists; binding to media artifact undesigned (0A finding 2) | A) formalize deferral to TODOS w/ binding-design note B) keep unscheduled in spec, no TODOS entry | deferred | D5 answer A 2026-11-30; scope: TODOS entry requires binding-attestation-to-artifact-hash design before implementation |

## answeredDecision (DEF-01)
D3 answer: A — Defer Rust crate to TODOS.md. Scope: Wave 1 is Python-only on
c2pa-python (official bindings over the same c2pa-rs core); Rust SDK + WASM
path deferred to TODOS.md with reason "identical crypto path; defer until
measured need." Spec deviation from SPEC:15 stack order recorded.

## currentDecision (DEF-02)
Commitment comparison:

Commitment | Source/approval or pending | Current | A | B
---|---|---|---|---
/v1/verify response | TASKS.md:6 | crypto status + trust score | crypto status + provenance verdict; trust_score field reserved (null/absent) | crypto status + trust score
ML detector stack in Wave 1 | SPEC:15 PyTorch/NIM | implied, unscheduled | deferred to Wave 2 with 0.96-AUC eval gate | must be built + gated in Wave 1
Eval gate meaning | SPEC:18 | dataset AUC only | gate runs before score ships — no unverified score | score ships before benchmark gate exists
Pydantic model scope | AGENTS.md:5 | — | request models at module scope (prior learning) | same |

Question: D4 — DEF-02: Defer the ML trust score to Wave 2 and ship /v1/verify as crypto-status-only in Wave 1?
Header: Trust score
A) Defer trust score to Wave 2 (recommended)
/v1/verify returns C2PA manifest status + provenance verdict in Wave 1; the trust_score field is reserved in the response schema but returns null until the Wave-2 eval gate (0.96 AUC on FF++/ASVspoof + OOD slice) actually passes. No unverified score reaches a caller.
B) Keep ML trust score in Wave 1
Wave 1 ships the deepfake scorer alongside crypto verification as TASKS.md:6 literally reads. Matches the task text; but the scorer ships before the eval gate that validates it exists — the score hits callers unverified, and dataset AUC is a proxy for real traffic (0A finding 3).

## answeredDecision (DEF-02)
D4 answer: A — Defer trust score to Wave 2. Scope: /v1/verify returns C2PA
manifest status + provenance verdict in Wave 1; trust_score reserved in schema
(null), scoring + detector stack + eval gate move to Wave 2 as one unit.

## currentDecision (DEF-03)
Commitment comparison:

Commitment | Source/approval or pending | Current | A | B
---|---|---|---|---
WebAuthn in waves | SPEC:15 stack, no task | unscheduled, floating | deferred to TODOS.md w/ binding-design requirement | stays unscheduled, invisible
Signal binding design | 0A finding 2 | undesigned | TODOS entry requires "bind WebAuthn attestation to artifact hash" design first | remains an unnamed gap
Spec fidelity | SPEC:15 | stack lists it | stack claim gets an explicit deferral trail | stack claim drifts silently

Question: D5 — DEF-03: Formalize the WebAuthn deferral in TODOS.md with a binding-design note, or leave it unscheduled?
Header: WebAuthn
A) Defer to TODOS.md with binding-design note (recommended)
Records WebAuthn as deferred work with the specific reason: attestation must bind to the artifact hash (the 0A two-signal gap) before implementation. Nothing unscheduled drifts silently.
B) Leave WebAuthn unscheduled
Keep the spec as-is — WebAuthn appears in the stack list but gets no task and no TODOS entry. Zero bookkeeping; the two-signal gap stays an unrecorded hole a future reader will re-trip on.

## answeredDecision (DEF-03)
D5 answer: A — formalize WebAuthn deferral in TODOS.md with binding-design
note. Scope: TODOS entry records "attestation must bind to artifact hash"
requirement before WebAuthn implementation.

## answeredDecision (DEF-04)
D6 answer: A — /v1/verify is open (unauthenticated) + rate limited in Wave 1.
Scope: per-IP rate limiting and a request-size cap are Wave-1 requirements;
API-key issuance/metering deferred (pricing model unverified anyway).

## Decision ledger (continued)

| ID | Owner | Contract / evidence | Current | Proposed | Status | Exact approval and scope |
|---|---|---|---|---|---|---|
| DEF-04 | user | /v1/verify auth posture | TASKS.md:6 silent; SPEC:12 pricing implies metering | A) open + rate limited B) API key C) open now gate later | deferred-open | D6 answer A 2026-11-30; scope: unauthenticated endpoint, per-IP rate limit + size cap required |
| PEND-01 | eng-review | verify input contract (multipart vs base64 vs URL; verdict enum values; size cap value) | unspecified | owner: /plan-eng-review | RESOLVED D8 | multipart field `file`; cap 25MB; enum frozen (see Eng Decisions) |
| PEND-02 | user/eng | Wave-3 hosting/deploy target for api/ | TASKS.md:14 "launch" unnamed | owner: user + /plan-eng-review | pending | non-blocking for Wave 1; blocks launch; owns native-isolation escalation (D10) |
| PEND-03 | user | pricing claims $0.002/$199 in SPEC:12 | unverified numbers | keep as hypothesis label, not committed claim | pending-doc | non-blocking; docs must not assert as fact |
| PEND-04 | eng-review | c2pa-python Reader stream vs file-path API (outside F2) | Section 3 assumed in-memory | RESOLVED D9: stream-first, temp-file fallback w/ guaranteed unlink; 30-min spike before T2 build | resolved-spike | spike validates Reader(stream) before T1 build |
| PEND-05 | eng-review | trust-store update mechanism (outside F9) | bundled store, no update path named | RESOLVED D12: manual update procedure documented in THREAT_MODEL/runbook (T9); no auto-update Wave 1 | resolved | owner: T9 |

## Outside voice findings (native fallback — claude-code OAuth expired)

Provider attempt: claude-code plan-review -> auth failure (missing coverage).
Native fallback: subagent_explore completed, VERDICT: FINDINGS, 10 findings.

| # | Sev | Finding | Disposition |
|---|---|---|---|
| OV-1 | Critical | Sign path undesigned; TASKS.md:5 requires signing; demo VALID verdict needs custom trust list (bundled CAI store won't trust self-signed demo certs) | APPLIED — restores accepted scope: T11 added (sign path + dev trust list via c2pa-python Settings); no new approval needed, TASKS.md:5 is the exact accepted choice |
| OV-2 | High | "In-memory only" conflicts with c2pa-python Reader file-path API | APPLIED as PEND-04 spike; Section 3 mitigation reworded pending result |
| OV-3 | High | Verdict enum conflates bad-signature with valid-sig/untrusted-signer — the most common real-world verdict | APPLIED — enum extended with UNTRUSTED_SIGNER (contract still PEND-01/eng-review; enum was proposal not approved) |
| OV-4 | High | Wave-1 wrapper is thin; Wave 2 unscheduled/unowned | NOTED disagreement — reduction was user-chosen (D2); Wave 2/3 remain defined in TASKS.md:9,14; entry criteria = eval gate. Cross-ref added |
| OV-5 | Medium | TASKS.md/SPEC drift vs approved deferrals never reconciled | APPLIED — T12 added: annotate spec/task files with deferral trail at implementation (user reviews doc edits) |
| OV-6 | Medium | In-process rate limiter decorative at multi-replica launch | APPLIED — launch gate: shared-store limiter required when replicas>1 (Section 9 + T3 verify) |
| OV-7 | Medium | CI dep installs unpinned | APPLIED — T13 added: pin ci.yml installs + pip-audit |
| OV-8 | Low | p95 cold-start vs warm-process gap | APPLIED — T5 verify amended: measure cold+warm, report both |
| OV-9 | Low | trust-store freshness alert has no update mechanism | APPLIED — PEND-05 + T9 runbook requirement |
| OV-10 | Low(caveat) | veritas-id has no .git; "3 PRs" assumes repo exists | APPLIED — T14 added: git init + remote bootstrap before PR workflow (creova-bootstrap per user rule if origin=creova-gif/*) |

Approval readiness: PASS — rows D1-D6 carry exact AskUserQuestion answers;
PEND-01..05 are non-blocking implementation/doc choices owned by later
reviews; OV dispositions applied within accepted scope or recorded pending.

## Section 1: Architecture Review

**Current scope** — Mode: SCOPE REDUCTION (D2). Governing rows: D1 (standard
review, no office-hours), D2 (reduction), DEF-01/D3 (Rust+WASM deferred),
DEF-02/D4 (ML trust score deferred to Wave 2), DEF-03/D5 (WebAuthn deferred
w/ binding note), DEF-04/D6 (open + rate-limited verify). Accepted work:
Python-only Wave 1 — FastAPI + c2pa-python, POST /v1/verify returning C2PA
manifest status + provenance verdict (trust_score reserved null), 10-asset
demo, ADR-001, tests, CI. Deferred: Rust SDK/WASM, ML scorer + eval gate,
WebAuthn binding. Rejected: none. Pending: PEND-01..03 (non-blocking).

System design: single deployable — FastAPI app (`api/`) wrapping the
`veritas_id` package; the only external dependency is the `c2pa-python`
native binding (same c2pa-rs core the deferred Rust path would use).

```
                    +------------------+
   client           |   FastAPI app    |
   (any HTTP) ----->|  POST /v1/verify |
                    +--------+---------+
                             |
              +--------------v--------------+
              |   rate limit + size cap    |  (D6: open endpoint)
              +--------------+--------------+
                             |
              +--------------v--------------+
              |  verify_service (Python)   |
              |  - sniff/validate bytes    |
              |  - c2pa-python read+verify |
              |  - verdict enum mapping    |
              +--------------+--------------+
                             |
              +--------------v--------------+
              |   c2pa-python (native)     |---> c2pa-rs core + trust store
              +-----------------------------+
```

Data flow — POST /v1/verify (crypto path only post-DEF-02):

```
HAPPY:  bytes -> size cap ok -> magic-byte sniff ok -> c2pa read ok
        -> manifest present -> sig verify ok -> 200 {verdict: VALID, ...}
NIL:    no body / empty file -> 422 validation error (never reaches parser)
EMPTY:  0-byte or whitespace-only upload -> 422 (size floor)
ERROR:  c2pa read raises / unsupported codec / oversized manifest
        -> 4xx with reason class, or 502-equivalent 500 w/ logged cause;
           never a bare 500 with no classification
```

State machines: none new. `/v1/verify` is stateless; the verdict is a closed
enum (`VALID | INVALID_SIGNATURE | UNTRUSTED_SIGNER | NO_MANIFEST |
UNSUPPORTED_FORMAT | PARSE_ERROR`) — `UNTRUSTED_SIGNER` (valid crypto, cert
not in trust store) is distinct from `INVALID_SIGNATURE` because it is the
most common real-world verdict (outside finding OV-3); the enum MUST include
`NO_MANIFEST` because >85% of real distribution channels strip manifests
(0A finding 1); an API that returns "unverified" for both "bad signature"
and "no manifest" is useless to callers.

Signing path (OV-1): TASKS.md:5 requires "C2PA manifest signing &
verification" — the reduced Wave 1 keeps BOTH halves. Signing uses
c2pa-python's sign capability with a dev trust list (c2pa-python `Settings`)
so demo fixtures produce VALID verdicts; the bundled CAI trust store will
not trust self-signed demo certs. Cert/key custody for production signing
is out of Wave-1 scope (demo/dev certs only) — recorded in ADR-001.

Coupling: new coupling = api -> c2pa-python only. No DB, no cache, no queue.
Justified: minimal surface is the point of the reduction.

Scaling: crypto verify is CPU-bound but sub-10ms-class per manifest;
p95 <150ms budget (SPEC:18) is comfortable for the crypto-only path — the
budget only breaks when the ML scorer returns in Wave 2 (GPU/CPU inference),
which is exactly why DEF-02 deferred it. 10x: horizontal replicas, no shared
state. 100x: rate limiter becomes the binding constraint; needs a real
limiter (Redis or token bucket) rather than in-process counts.

Single points of failure: c2pa-python native lib (pin version, CI smoke),
CAI trust store freshness (manifest certs rotate — needs update path or
documented staleness policy).

Security architecture: one new endpoint, unauthenticated by D6. Abuse
surface = arbitrary file upload -> parser DoS. Mitigations required in
Wave 1: size cap, magic-byte allowlist (JPEG/PNG per TASKS.md), rate limit,
no persistent writes of uploaded bytes (Starlette UploadFile spools to an
auto-cleaned temp file >1MB — corrected invariant per eng OV-F3; documented
in THREAT_MODEL), parser exceptions
contained. Who can call: anyone. What they get: a verdict + manifest summary.
What they can change: nothing (stateless, no persistence).

Production failure scenarios: (1) c2pa-python crashes on malformed input ->
process isolation or subprocess boundary decision deferred to eng review;
in-process try/except around the native call is the minimum. (2) Trust store
stale -> valid manifests return INVALID; needs freshness metric + runbook.
(3) Rate-limit false positives on shared IPs (CGNAT) -> 429 with Retry-After.

Rollback posture: single service, no migrations, no state. Rollback = redeploy
previous image/tag; <5 min. Wave-1 scope adds no irreversible surface.

Value test: no process artifacts introduced. THREAT_MODEL.md already exists in
repo (docs/THREAT_MODEL.md) — plan updates it rather than manufacturing a new
report nothing consumes.

**Decision gate:** no new choices required; PEND-01 contract detail owned by
eng review. Section findings recorded below.

## Section 2: Error & Rescue Map

| METHOD/CODEPATH | WHAT CAN GO WRONG | EXCEPTION CLASS |
|---|---|---|
| POST /v1/verify handler | missing/empty body | RequestValidationError (422) |
| | body exceeds size cap | PayloadTooLarge -> 413; enforced by byte-counting the stream mid-read (Content-Length untrusted, chunked has none); cap applies to file-part bytes (eng OV-F4) |
| | inner file wrong type / non-media bytes (outer request is always multipart) | UnsupportedMediaType -> 415; inner declared-type or magic-byte sniff emits it (eng OV-F13) |
| upload sniff | magic bytes absent/mismatch | InvalidMedia -> 415 |
| c2pa-python manifest read | no manifest present | NoManifest -> verdict NO_MANIFEST (not error) |
| | Reader requires file path, not stream (OV-2, unverified) | PEND-04 spike; fallback = temp file w/ guaranteed cleanup |
| | malformed/truncated manifest | C2paParseError -> verdict PARSE_ERROR |
| | unsupported codec/format | UnsupportedFormat -> verdict UNSUPPORTED_FORMAT |
| | native lib crash/abort | NativePanic / process-level -> 500 + alert |
| signature verify | invalid signature | InvalidSignature -> verdict INVALID_SIGNATURE |
| | valid sig, cert not in trust store | UntrustedSigner -> verdict UNTRUSTED_SIGNER (OV-3) |
| | unknown/revoked/expired cert | TrustStoreError -> verdict INVALID_SIGNATURE + reason |
| rate limiter | limit exceeded | RateLimited -> 429 + Retry-After |
| verdict mapping | unmapped c2pa status | VerdictMappingError -> 500 + logged raw status |

| EXCEPTION CLASS | RESCUED? | RESCUE ACTION | USER SEES |
|---|---|---|---|
| RequestValidationError | Y (FastAPI) | 422 + field errors | validation detail |
| PayloadTooLarge | Y | 413 | "file too large" |
| UnsupportedMediaType / InvalidMedia | Y | 415 | "unsupported media type" |
| C2paParseError | Y | verdict PARSE_ERROR | provenance: parse_error |
| UnsupportedFormat | Y | verdict UNSUPPORTED_FORMAT | provenance: unsupported |
| NoManifest | Y | verdict NO_MANIFEST | provenance: no_manifest |
| InvalidSignature / TrustStoreError | Y | verdict INVALID_SIGNATURE | provenance: invalid_signature |
| RateLimited | Y | 429 + Retry-After | retry guidance |
| NativePanic | PARTIAL | catch at service boundary -> 500 + error log; in-process guards Wave 1, subprocess isolation = launch-gate decision owned by PEND-02/D10 | generic 500 |
| VerdictMappingError | N <- GAP | must add: log raw c2pa status, return 500 "internal" | generic 500 |

GAP-01: unmapped c2pa verify statuses must not silently coerce to VALID —
fail closed (INVALID/UNKNOWN verdict), never fail open. This is a
correctness invariant, recorded as a required behavior in tasks, not a new
scope decision. Conversely, valid-signature/untrusted-signer must map to
UNTRUSTED_SIGNER, never INVALID_SIGNATURE (OV-3).

## Section 3: Security & Threat Model

Attack surface expansion: one unauthenticated POST accepting arbitrary bytes.
New vectors: decompression/parser bombs, polyglot files, manifest with
hostile assertion URLs, zip-bomb-style embedded assets, oversized uploads,
rate-limit bypass via IP rotation.

| Threat | Likelihood | Impact | Mitigation in plan |
|---|---|---|---|
| Parser DoS via crafted media | Med | Med | size cap (stream-enforced) + magic-byte allowlist + no persistent writes (D6 scope) |
| Rate-limit bypass / abuse | Med | Med | per-IP limiter; CGNAT false-positive policy = 429+Retry-After; IP-rotation noted, token-bucket per IP is Wave-1 floor |
| Manifest assertion URLs (SSRF-ish fetch) | Low | Med | verify must NOT fetch remote assertion refs; local manifest only — record in THREAT_MODEL.md |
| Cert trust-store poisoning | Low | High | trust store ships with c2pa-python; pin version; no user-supplied trust roots in Wave 1 |
| PII in uploaded media | Med | Low | no persistence of uploads (stateless); log hashes not bytes |
| Injection (SQL/cmd/template) | Low | High | none applicable — no DB, no shell, no templates; Pydantic validation only |
| Secrets | — | — | none new; AGENTS.md:9 honored |

Dependency risk: `c2pa-python` is the only new dep — official CAI binding
over c2pa-rs; pin exact version, `pip-audit`/`cargo audit` equivalent in CI
(pip-audit step to add — small, determined by AGENTS.md security rule).

Data classification: uploaded media may contain PII; handled in-memory
(or temp file with guaranteed cleanup if the PEND-04 spike forces it —
OV-2), never persisted, never logged. Consistent with AGENTS.md:9.

Audit logging: verdict + artifact hash + latency logged per request; no
payload bytes. Sufficient for a stateless verifier.

**Decision gate:** D6 resolved auth posture; remaining items are
determined-by-AGENTS.md hardening, no new user choices.

## Section 4: Data Flow & Interaction Edge Cases

```
INPUT (multipart file | raw body)
  -> VALIDATION: present? size 1B..CAP? content-type? magic bytes JPEG/PNG?
     shadow: nil -> 422 | empty -> 422 | oversize -> 413 | wrong type -> 415
  -> TRANSFORM: bytes -> c2pa-python Reader -> manifest + asset hash
     shadow: parse fail -> PARSE_ERROR verdict | no manifest -> NO_MANIFEST
  -> VERIFY: signature chain vs bundled trust store
     shadow: bad sig -> INVALID_SIGNATURE | unknown cert -> INVALID_SIGNATURE(reason)
  -> OUTPUT: 200 {verdict, manifest_summary?, trust_score: float|null (null in Wave 1; typed float|None so Wave-2 scoring needs no schema change — eng OV-F12)}
     shadow: verdict-mapping miss -> 500 logged (fail closed, GAP-01)
```

Async ordering: no shared mutable state; single-threaded per request;
no ordering hazards. N/A beyond noting it.

| INTERACTION | EDGE CASE | HANDLED? | HOW? |
|---|---|---|---|
| submit verify | double-submit / retry | Y | stateless; idempotent by nature |
| submit verify | navigate away / client timeout | Y | server completes; no session state |
| list/demo | zero assets | Y | demo script handles empty set trivially |
| verify | file changed between sniff and parse | Y | single in-memory buffer; no TOCTOU |
| verify | same file, two verdicts (cert rotation mid-flight) | noted | trust store version logged per request |

## Section 5: Code Quality Review

- Module layout: `veritas_id/verify.py` (service), `api/routes/verify.py`
  (transport), `api/models.py` (Pydantic, module scope per prior learning
  fastapi-get-type-hints-nested-models), `veritas_id/verdicts.py` (enum).
  Leaf-only `__init__` exports (prior learning src-multi-package-init-circular-import).
- Duplicated behavior: none — greenfield.
- Naming: verdict enum names the outcome, not the mechanism (VALID vs
  "crypto_ok").
- Error handling: specific exception classes per Section 2; AGENTS.md bans
  bare `except Exception: pass` — service boundary catches typed c2pa
  errors + one narrow native-panic guard.
- Over-engineering check: no caching layer, no DB, no async queue —
  correctly absent for Wave 1.
- Complexity: verify_service branches ~4 (size, sniff, manifest?, sig) —
  under the 5-branch flag threshold.

## Section 6: Test Review

New things diagram: endpoint, validator, c2pa wrapper, verdict mapper,
rate limiter, demo script, CI pipeline.

| ITEM | TEST TYPE | HAPPY | FAILURE | EDGE |
|---|---|---|---|---|
| POST /v1/verify | integration (httpx/TestClient) | signed JPEG -> VALID | tampered -> INVALID_SIGNATURE | no manifest -> NO_MANIFEST; PNG path |
| size/type validation | unit | valid JPEG passes | 413/415/422 per class | 0-byte, exactly-at-cap, cap+1 |
| verdict mapper | unit (parametrized) | each c2pa status -> enum | unmapped status -> fail closed | exhaustive enum coverage |
| rate limiter | integration | under limit -> 200 | over limit -> 429+Retry-After | window reset, CGNAT-shared IP note |
| demo script | system | 10 assets -> expected verdicts | tampered asset flagged | run twice, deterministic |
| latency | benchmark | p95 crypto verify <150ms (SPEC:18 gate) | regression >150ms fails CI bench | cold vs warm process noted |

Assertion checks (requirement -> assertion):
- "cryptographic status" -> verdict reflects signature validity, rejects
  INVALID on tampered fixture. no_claim=real-world OOD media (crypto path only)
- "p95 <150ms" -> benchmark asserts p95 over N>=100 verify calls on CI runner
  class. no_claim=production hardware; CI-relative baseline only
- "rate limited" -> 429 after threshold with Retry-After header.
  no_claim=distributed/multi-IP abuse (single-node limiter)
- "10-asset demo" -> script exits 0 iff verdicts match manifest labels.
  no_claim=visual/demo UX (no UI in scope)

Ambition checks: 2am-Friday test = tampered signed asset MUST return
INVALID_SIGNATURE (not VALID, not 500). Hostile QA test = truncated manifest
+ polyglot JPEG/PNG + 200MB upload in one suite. Chaos test = kill c2pa
native call mid-verify -> clean 500, process survives (subprocess isolation
verification owned by eng review if chosen).

Flakiness: latency benchmark is timing-sensitive — use median-of-runs +
CI-class hardware note; fixtures are committed binaries (deterministic).

## Section 7: Performance Review

- N+1: none (no DB/ORM).
- Memory: upload held in memory once; cap bounds it (recommend 25MB —
  PEND-01 detail for eng review). c2pa-python may decode embedded previews —
  cap + no persistence contains it.
- Indexes: none.
- Caching: manifest verify results could be cached by artifact hash —
  deliberately NOT in Wave 1 (stateless, correctness first; cache is a
  Wave-2+ optimization, noted not built).
- Background jobs: none.
- Slow paths: p95 estimate — parse+verify ~5-30ms crypto-only; upload
  transfer dominates for large files (cap-bounded). Under 150ms budget.
- Connections: none external.

## Section 8: Observability & Debuggability Review

- Logging: structured JSON per request — verdict, artifact_sha256,
  manifest_present, cert_chain_ok, latency_ms, rate_limit_remaining.
  No payload bytes, no PII.
- Metrics: verify_total{verdict}, verify_latency_ms histogram,
  verify_errors_total{class}, trust_store_age_days.
- Tracing: single-service; request_id propagated in logs (no cross-service yet).
- Alerting (Wave-1 floor): error-rate spike, p95 >150ms sustained,
  trust-store age >30d.
- Debuggability: verdict + reason class reconstructable from logs alone;
  artifact hash correlates with demo fixtures.
- Runbook seed: "INVALID_SIGNATURE spike" -> check trust-store freshness;
  "PARSE_ERROR spike" -> likely malformed-input abuse or c2pa-python bug.

## Section 9: Deployment & Rollout Review

- Migrations: none.
- Feature flags: not needed — single endpoint, crypto-only is the floor.
- Rollout: Wave 3 launch target unnamed (PEND-02) — container image +
  any PaaS; decision deferred to user+eng review. No k8s (AGENTS-aligned:
  no infra without demonstrated need). LAUNCH GATE (OV-6): if the deploy
  target runs >1 replica, the rate limiter MUST use a shared store
  (Redis/managed equivalent) — in-process limiting is decorative at
  launch scale; verify replica count at deploy time.
- Rollback: redeploy prior image; <5 min; no state to unwind.
- Deploy-time risk: none — no old/new code coexistence issues (greenfield).
- Environment parity: CI (ruff/mypy/pytest) + staging smoke = run demo
  script against deployed /v1/verify before announcing launch.
- Post-deploy checklist: /healthcheck 200, demo verdicts match, p95 sample.

## Section 10: Long-Term Trajectory Review

- Debt introduced: minimal — single-service Python, pinned deps, ADR-001
  will record deferrals so Wave 2 isn't archaeology.
- Path dependency: verdict enum + reserved trust_score field are the
  forward-compatible seams; schema reserves null rather than omitting —
  callers written against Wave 1 won't break when scoring lands.
- Knowledge concentration: ADR-001 + THREAT_MODEL.md + this plan carry the
  "why" (deferral reasons, binding-design requirement for WebAuthn).
- Reversibility: 5/5 — no data, no migrations, additive endpoint.
- Ecosystem fit: FastAPI/Pydantic/mypy-strict per AGENTS.md and pyproject.
- 1-year question: a new engineer sees one endpoint, one enum, three
  TODOS-linked deferrals — legible.
- Maintainability of remaining scope (REDUCTION mode): the deferred items
  are exactly the ones that would have made Wave 1 unshippable-in-5-days;
  TODOS.md entries preserve them with reasons.

## Section 11: Design & UX Review

SKIPPED (no UI scope) — API/SDK only; demo is a CLI script, not a screen.

## NOT in scope

Deferred (each with actual answer):
- Rust SDK crate + WASM path — D3/A: identical crypto path via c2pa-python;
  defer until measured need. -> TODOS.md
- ML trust score + detector stack + 0.96-AUC eval gate — D4/A: ships as one
  unit in Wave 2; no unverified score reaches callers. -> TODOS.md
- WebAuthn attestation — D5/A: deferred; TODOS entry requires
  artifact-hash binding design first (0A two-signal gap). -> TODOS.md
- API-key auth/metering — D6 scope: open+rate-limited chosen; keys deferred
  with pricing model. -> TODOS.md (implicit via pricing TODO)

Rejected: none — no candidate was cut without a deferral trail.

## What already exists

- `docs/THREAT_MODEL.md` — exists; Wave 1 updates it (upload abuse, SSRF-ish
  assertion refs, rate-limit policy), does not recreate it.
- `docs/adr/000-template.md` — ADR-001 scaffold exists; plan fills it.
- `.github/workflows/ci.yml` — ruff/mypy/pytest pipeline exists; Wave 1 adds
  pip-audit + latency benchmark job.
- `src/veritas_id/__init__.py::healthcheck` — kept; verify service sits beside.
- `pyproject.toml` — Python 3.12+/Pydantic v2/mypy-strict pins already correct.
- c2pa-python — official CAI binding; reused instead of hand-rolled parsing.

## Dream state delta

Plan leaves us at: working crypto-provenance verifier API + honest docs,
with three structural gaps explicitly ticketed (coverage fallback for
unsigned media, WebAuthn-artifact binding, durable provenance store) and
the ML leg gated behind a real eval. vs 12-month ideal: the seams
(verdict enum, reserved trust_score, TODOS trail) are in place; the ideal's
hard parts are deferred, not lost.

## Error & Rescue Registry

(implementation-ready rows — see Section 2 table; 11 rows, 1 GAP:
VerdictMappingError unrescued -> resolved as fail-closed requirement T5.)

## Failure Modes Registry

```
CODEPATH                    | FAILURE MODE            | RESCUED? | TEST? | USER SEES?      | LOGGED?
----------------------------|-------------------------|----------|-------|-----------------|--------
verify handler              | empty/oversize/wrong    | Y        | Y     | 4xx class msg   | Y
                            | type input              |          |       |                 |
upload sniff                | magic-byte mismatch     | Y        | Y     | 415             | Y
c2pa manifest read          | no manifest             | Y        | Y     | NO_MANIFEST     | Y
                            | malformed manifest      | Y        | Y     | PARSE_ERROR     | Y
                            | unsupported format      | Y        | Y     | UNSUPPORTED_    | Y
                            |                         |          |       | FORMAT          |        
signature verify            | invalid signature       | Y        | Y     | INVALID_SIG     | Y
                            | valid sig, untrusted    | Y        | Y     | UNTRUSTED_      | Y
                            | cert (OV-3)             |          |       | SIGNER          |
                            | unknown/revoked cert    | Y        | Y     | INVALID_SIG+why | Y
rate limiter                | threshold exceeded      | Y        | Y     | 429+Retry-After | Y
                            | multi-replica deploy    | launch   | PEND  | limiter moot    | Y
                            | (OV-6)                  | gate     |       | at >1 replica   |
verdict mapper              | unmapped c2pa status    | N->fail  | Y     | 500 generic     | Y
                            |                         | closed   |       |                 |
native c2pa call            | lib crash/abort         | PARTIAL  | PEND  | 500 generic     | Y
```

CRITICAL GAPS: 0 (VerdictMappingError resolved fail-closed by requirement;
native-crash containment verification is PEND-01/eng-review owned).

## Implementation Tasks

Synthesized from this review's findings. Each task derives from a specific
finding above.

- [x] **T1 (P1, human: ~8h / CC: ~25min)** — api+sdk — implement POST /v1/verify crypto-only path
  - Surfaced by: Section 1/4 — reduced scope core; verdict enum MUST include NO_MANIFEST/INVALID_SIGNATURE/PARSE_ERROR/UNSUPPORTED_FORMAT
  - Files: src/veritas_id/verify.py, src/veritas_id/verdicts.py, api/routes/verify.py, api/models.py, api/__init__.py, api/main.py, pyproject.toml (add fastapi, uvicorn, c2pa-python, slowapi, httpx, pytest — pinned per T13)
  - Verify: pytest integration — signed fixture -> VALID, tampered -> INVALID_SIGNATURE, unsigned -> NO_MANIFEST; contract test asserts response schema incl. trust_score:null
- [x] **T2 (P1, human: ~3h / CC: ~10min)** — api — upload validation: 25MB cap enforced by byte-counting the stream mid-read (413 on overflow; Content-Length untrusted, eng OV-F4), magic-byte allowlist JPEG/PNG, typed 4xx; inner file layer emits 415 (eng OV-F13)
  - Surfaced by: Section 3/4 — arbitrary-upload attack surface; D6 scope
  - Files: api/routes/verify.py, api/models.py
  - Verify: parametrized tests 0B/empty/oversize/wrong-type -> 422/413/415; chunked-encoding oversize test proves mid-read abort
- [x] **T3 (P1, human: ~3h / CC: ~10min)** — api — per-IP rate limiter via slowapi (limits) in-memory storage + Retry-After; storage_uri=redis:// required if deploy runs >1 replica (OV-6 launch gate, D11); configure proxy-header trust (uvicorn --proxy-headers + ProxyHeadersMiddleware or explicit trusted hosts) so X-Forwarded-For can't spoof the key (eng OV-F9)
  - Surfaced by: Section 3 — D6 open-endpoint decision requires abuse bound; OV-6 multi-replica gap
  - Files: api/middleware.py (or deps), config, api/main.py
  - Verify: burst test -> 429 with Retry-After; window-reset test; spoofed-XFF test proves limiter keys on trusted client IP; replica-count check documented for launch
- [x] **T4 (P1, human: ~4h / CC: ~12min)** — tests — tampered/unsigned/malformed/polyglot fixtures + verdict-mapper exhaustive param test incl. fail-closed unmapped status; UNTRUSTED_SIGNER vs INVALID_SIGNATURE distinction pinned against actual `get_validation_results()` diagnostics schema (spike-verified, eng OV-F6); fixtures generated by T11 sign path — assert on VERDICTS not fixture bytes (C2PA embeds timestamps, eng OV-F11)
  - Surfaced by: Section 2 GAP-01, Section 6 ambition checks
  - Files: tests/, tests/fixtures/
  - Verify: pytest; unmapped-status test asserts fail-closed not VALID; verdict assertions deterministic across regenerations
- [x] **T5 (P2, human: ~2h / CC: ~8min)** — sdk — latency benchmark asserting p95 crypto verify <150ms (SPEC:18 gate, crypto path only); measure cold AND warm process (OV-8); lives in benchmarks/ OUTSIDE pytest testpaths, runs as separate CI job
  - Surfaced by: Section 7 + premise table — <150ms now applies to crypto-only path; OV-8 cold-start gap
  - Files: benchmarks/, CI workflow (separate bench job)
  - Verify: benchmark job fails on p95 regression; N>=100 samples; cold-start latency reported separately
- [x] **T6 (P2, human: ~3h / CC: ~10min)** — api — structured request logging + verdict/latency metrics + trust-store-age metric
  - Surfaced by: Section 8
  - Files: api/, observability config
  - Verify: log line contains verdict+sha256+latency; metric emitted in test
- [x] **T7 (P2, human: ~1h / CC: ~5min)** — docs — TODOS.md entries: Rust/WASM SDK, ML scorer+eval gate, WebAuthn binding design, API-key metering
  - Surfaced by: DEF-01/02/03/04 deferral answers
  - Files: TODOS.md
  - Verify: each entry has reason + binding requirement where applicable
- [x] **T8 (P2, human: ~2h / CC: ~8min)** — docs — ADR-001: Python-only Wave 1, c2pa-python over c2pa-rs, deferral record
  - Surfaced by: AGENTS.md:3 + DEF-01 spec deviation
  - Files: docs/adr/0001-*.md
  - Verify: ADR cites D3 answer and SPEC:15 deviation
- [x] **T9 (P2, human: ~2h / CC: ~8min)** — docs/security — THREAT_MODEL.md update: upload abuse, no remote assertion fetch, rate-limit/CGNAT policy, trust-store freshness + documented update path (PEND-05/OV-9)
  - Surfaced by: Section 3 findings; OV-9 alert-without-remediation
  - Files: docs/THREAT_MODEL.md
  - Verify: each Section-3 threat row has a mitigation line; trust-store update procedure documented
- [x] **T10 (P3, human: ~2h / CC: ~8min)** — demo — update 10-asset demo script + README for crypto-only verdicts and trust_score:null; demo asserts verdict labels only — regenerated signed fixtures differ byte-wise (timestamps), determinism = same verdicts (eng OV-F11)
  - Surfaced by: DEF-02 response-shape change; TASKS.md demo task
  - Files: demo/, README.md
  - Verify: demo exits 0 with expected verdict labels; README matches response schema
- [x] **T11 (P1, human: ~6h / CC: ~20min)** — sdk — C2PA manifest SIGNING path + dev trust list (OV-1: TASKS.md:5 requires sign AND verify; demo VALID verdicts depend on it). Eng-verified API shape: `C2paSignerInfo(alg=ES256, sign_cert=<PEM chain>, private_key=<PEM key>, ta_url=...)` + `Signer.from_info` + `Builder` + `builder.sign(...)`; trust anchors via `Settings.from_dict({"trust": {"trust_anchors": pem}})`. Requires generated CA+leaf certs (openssl at fixture-build time — do NOT commit private keys, AGENTS.md:9) and a spike on whether `ta_url` can be omitted (else signing hits network -> breaks offline CI determinism, eng OV-F5)
  - Surfaced by: Outside voice OV-1 — sign half of TASKS.md:5 was dropped by reduction draft; eng OV-F5
  - Files: src/veritas_id/sign.py (or verify.py sibling), demo fixture generator (cert-gen step), docs/adr/
  - Verify: c2pa-python sign produces manifest that verifies VALID under dev trust anchors; demo fixtures regenerate deterministically OFFLINE; production cert custody explicitly out of scope
- [x] **T12 (P2, human: ~1h / CC: ~5min)** — docs — reconcile TASKS.md/PROJECT_SPEC.md with approved deferrals (OV-5 spec drift)
  - Surfaced by: Outside voice OV-5 — spec still asserts original scope
  - Files: TASKS.md, PROJECT_SPEC.md (annotation only; user reviews before merge)
  - Verify: each deferred item (Rust/WASM, trust score, WebAuthn, API keys) carries a deferral pointer to TODOS.md/ADR-001
- [x] **T13 (P2, human: ~1h / CC: ~5min)** — ci — pin ci.yml dependency installs + add pip-audit + constraints/lock file + fix typecheck scope: `mypy src api` (or mypy_path) so api/ is actually checked (eng OV-F1/F2/F14)
  - Surfaced by: Outside voice OV-7 — unpinned CI deps can diverge verdict behavior; eng OV-F1/F2/F14
  - Files: .github/workflows/ci.yml, pyproject.toml/constraints
  - Verify: CI installs resolve to pinned versions; pip-audit step fails on known vulns; mypy covers api/ package
- [x] **T14 (P2, human: ~30min / CC: ~5min)** — repo — git init + remote bootstrap for veritas-id before PR workflow (OV-10 caveat)
  - Surfaced by: Outside voice caveat — no .git; "3 PRs" assumed repo exists; user rule: run ~/.ai/bin/creova-bootstrap after git init if origin is creova-gif/*
  - Files: repo root
  - Verify: git repo exists with remote; bootstrap committed if applicable

_No new tasks from Section 5, 9, 10, 11 (findings were determinations or
deferred with owners). Outside-voice-derived tasks: T11-T14._

## Unresolved Decisions

None. D1-D6 all answered; PEND-01..03 are non-blocking implementation/doc
choices explicitly owned by /plan-eng-review and the user, recorded pending.

## Completion Summary

```
  +====================================================================+
  |            MEGA PLAN REVIEW — COMPLETION SUMMARY                   |
  +====================================================================+
  | Mode selected        | SCOPE REDUCTION                               |
  | System Audit         | greenfield; gh/git helpers degraded (no .git); |
  |                      | landscape: ~30 vendors, C2PA strip >85%,       |
  |                      | ML OOD ~68%                                     |
  | Step 0               | REDUCTION mode; D1 standard review; 3 deferrals|
  |                      | accepted + D6 auth posture                     |
  | Section 1  (Arch)    | 4 findings (enum coverage, SPOF trust store,   |
  |                      | scaling note, rollback clean)                  |
  | Section 2  (Errors)  | 14 paths mapped, 1 GAP -> resolved fail-closed |
  | Section 3  (Security)| 7 threat rows, 0 High residual after D6+caps   |
  | Section 4  (Data/UX) | 5 edge cases mapped, 0 unhandled               |
  | Section 5  (Quality) | 0 issues                                        |
  | Section 6  (Tests)   | diagram produced, 0 gaps vs approved coverage  |
  | Section 7  (Perf)    | 0 issues; p95 budget fits crypto-only path     |
  | Section 8  (Observ)  | 4 gaps -> T6                                    |
  | Section 9  (Deploy)  | 1 risk: hosting target unnamed (PEND-02)       |
  | Section 10 (Future)  | Reversibility: 5/5, debt items: 0              |
  | Section 11 (Design)  | SKIPPED (no UI scope)                          |
  +--------------------------------------------------------------------+
  | NOT in scope         | written (5 deferred items w/ answers)          |
  | What already exists  | written (6 reuse items)                        |
  | Dream state delta    | written                                        |
  | Error/rescue registry| 14 rows, 0 CRITICAL GAPS                       |
  | Failure modes        | 12 total, 0 CRITICAL GAPS                      |
  | TODOS.md updates     | 4 items written to TODOS.md                   |
  | Scope proposals      | 3 cuts proposed, 3 accepted (REDUCTION)        |
  | CEO plan             | written (this file)                            |
  | Outside voice        | claude-code auth-failed -> native fallback     |
  |                      | completed: 10 findings, all dispositioned      |
  | Lake Score           | N/A (mode/scope choices unscored; D6 had no    |
  |                      | 10/10-labeled option)                          |
  | Diagrams produced    | 4 (architecture, data-flow happy/nil/empty/    |
  |                      | error, failure-modes, test-map)                |
  | Stale diagrams found | 0                                               |
  | Unresolved decisions | 0                                                |
  | Reality rows         | 5/7 pass, 2 finding (premise-table, numbers),   |
  |                      | 0 unverified-after-review                      |
  +====================================================================+
```

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | CLEAR | mode: SCOPE_REDUCTION, 0 critical gaps |
| Outside Review | claude-code CLI + native fallback | Independent 2nd opinion | 1 | unavailable→native completed | claude-code auth failed; native: 10 findings, 10 dispositioned |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 0 | — | not run |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | no UI scope |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | not run |

- **OUTSIDE COVERAGE:** provider=claude-code, phase=plan-review, completion=unavailable (OAuth session expired — missing external coverage); native fallback (in-host, devin) completed with 10 findings — 9 applied to plan/tasks, 1 noted disagreement (OV-4 strategic). Review-log helpers hung on network; records written directly to `~/.gstack/projects/justinmafie/copilot-vscode-mpgdueco-6p31-reviews.jsonl`.
- **VERDICT:** CEO CLEARED — eng review required before implementation.

NO UNRESOLVED DECISIONS

## Eng Review — Step 0 (Scope Challenge)

Target: this plan file (CEO-cleared Wave-1 scope: Python-only FastAPI +
c2pa-python verify+sign, open+rate-limited /v1/verify, demo, ADR-001,
tests/CI). Prior learnings applied: fastapi-get-type-hints-nested-models,
src-multi-package-init-circular-import, python-ts-verifier-parity (n/a —
single runtime), idempotency n/a (stateless GET-like POST verify).
Retrospective learning: n/a — greenfield, no git history in veritas-id.
TODOS cross-ref: TODOS.md now holds the 4 CEO-approved deferrals; nothing
in Wave-1 scope is blocked by them (they ARE the deferrals).

Scope Challenge A assessment:
- Already solves: c2pa-python (verify+sign+Settings trust list) covers the
  crypto core; FastAPI+Pydantic+httpx cover transport; pytest covers tests.
  No hand-rolled manifest parsing, no DB, no queue — correct minimal shape.
- Minimum changes: T1-T4+T11 are load-bearing (endpoint, validation,
  limiter, fixtures, sign path). T5-T10,T12-T14 are small support/docs.
- Complexity count: ~15 proposed files; new units = VerifyService,
  SignService, Verdict enum, RateLimiter, Pydantic request/response models
  -> >=8 files AND >=2 new classes/services: complexity gate B TRIPS.
- Search check: c2pa-python is the chosen Layer-1 dep; rate limiting ->
  slowapi (FastAPI-native) is the standard built-in-pattern choice;
  Aside unavailable -> in-distribution knowledge, noted.
- Distribution check: api deploy target unnamed (PEND-02); container
  image + PaaS deferred to Wave 3 — recorded, not blocking Wave 1.

REALITY: premise-table finding unverified=1 (c2pa-python Reader stream-vs-path API; PEND-04 spike owned) antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:172
REALITY: already-done pass greenfield; no implementation exists (veritas-id has no .git; ~/Documents/.git is foreign repo) antigravity/veritas-id/src/veritas_id/__init__.py:1
REALITY: surface-check pass POST /v1/verify new; ci.yml ruff/mypy/pytest real antigravity/veritas-id/.github/workflows/ci.yml:11
REALITY: binding-decisions pass AGENTS rules + D1-D6 ledger + TODOS.md deferrals antigravity/veritas-id/AGENTS.md:3
REALITY: numbers finding <150ms p95 [estimated, gated by T5 benchmark] antigravity/veritas-id/PROJECT_SPEC.md:18
REALITY: numbers finding 0.96 AUC deferred to Wave 2 eval gate antigravity/veritas-id/TODOS.md:5
REALITY: numbers finding pricing claims unverified PEND-03 antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:48
REALITY: deferred-asks pass no linked issue — antigravity/veritas-id/TASKS.md:1
REALITY: pr-count finding 3 waves -> 3 PRs default; blocked until T14 git bootstrap — antigravity/veritas-id/TASKS.md:3
REALITY: prior-art pass c2pa-python official bindings chosen; no hand-rolled crypto (0B reuse ladder) antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:78
REALITY: contract-assumptions finding Reader stream + Settings trust-list API unverified -> PEND-04 spike antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:172
REALITY: dependency-fallback pass fallback = c2pa-rs via Rust (deferred D3 w/ reason) antigravity/veritas-id/TODOS.md:7
REALITY: obligation-tiers pass tasks already P1/P2/P3 tiered antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:584
REALITY: units pass cold+warm latency split added (OV-8) antigravity/veritas-id/docs/plans/2026-11-30-veritas-id-ceo-plan.md:597
REALITY: perf-table finding no latency baseline exists; T5 establishes it [re-measure before gate] antigravity/veritas-id/PROJECT_SPEC.md:18
PLAN_REALITY: phase=eng rows=7/7 missing=none unverified=2 verdict=complete (checked 2026-11-30)

## Eng Review — Sections 1-4 + Decisions (2026-11-30)

Scope gate: target = this plan (CEO-cleared Wave-1 scope). Complexity gate
tripped (~15 files, 5 new units) -> user chose two-tree layout as planned,
no feature cuts. Reality rows: 7/7 tier-1 pass, verdict=complete,
unverified=2 (pricing PEND-03, c2pa-python API surface -> spike-owned).

### Eng decisions (resolve PEND-01/04/05 + structure)

| ID | Decision | Rationale |
|---|---|---|
| D7 | Two trees kept: `src/veritas_id/` lib + top-level `api/` pkg. Resolution: `api/__init__.py`, pyproject `pythonpath=["src","."]` for pytest, `mypy_path`+CI `mypy src api`; api/ is dev-run-only, not a packaged distribution | user choice; spec'd so CI/typecheck actually cover api/ (eng OV-F1) |
| D8 (PEND-01) | Input = multipart/form-data, single field `file`; cap 25MB on file-part bytes enforced mid-stream; verdict enum frozen: VALID, INVALID_SIGNATURE, UNTRUSTED_SIGNER, NO_MANIFEST, UNSUPPORTED_FORMAT, PARSE_ERROR; wire values lowercase-snake; `trust_score: float\|None = None` reserved; versioning via `/v1/` path only (no separate schema field) | smallest standard upload contract; float\|None keeps Wave-2 schema stable (OV-F12/F16) |
| D9 (PEND-04) | c2pa-python Reader: `Reader.try_create(stream)` / `Reader(fmt, stream, ctx)` stream-first (seekable BytesIO/spooled file — verify in spike); NO_MANIFEST via try_create->None not exception; fallback = `tempfile.mkstemp` in private dir + try/finally unlink | OV-F8: stream API exists; fallback hygiene specified |
| D10 | Native crash containment: in-process typed-exception guards Wave 1; subprocess/worker isolation is a LAUNCH-GATE decision owned by PEND-02 (hosting) — if hosting lands multi-tenant/shared, isolation required before launch | proportionate; PyO3 surfaces Rust panics as catchable exceptions (OV verified) |
| D11 | Rate limiter: slowapi (limits) in-memory; `storage_uri=redis://` + `ProxyHeadersMiddleware`/trusted-hosts config when replicas>1 or behind proxy | OV-F9 XFF-spoof gap closed in T3 |
| D12 (PEND-05) | Trust-store updates: documented manual procedure (pin c2pa-python version + CAI trust-list refresh steps) in THREAT_MODEL/runbook via T9; no auto-update Wave 1 | matches SPOF finding; runbook owns freshness |
| D13 | mypy strict vs c2pa-python: resolve at PEND-04 spike (check py.typed/stubs; worst case per-module `disallow_any_expr` override) — not assumed | OV-F14 |
| D14 | Lazy-import c2pa inside verify path only; nothing at module scope in api/models.py, verdicts.py, or app factory imports it — keeps /healthcheck fast, isolates cold-start cost T5 measures | OV cold-start note |
| D15 | c2pa Context/Settings/Reader/Builder are ManagedResource context managers — all used via `with`/explicit close in verify_service; no per-request native-handle leak | OV-F10 |
| D16 | SSRF invariant made real: `Context.from_dict({"verify": {"remote_manifest_fetch": False, OCSP off}})` constructed explicitly in verify_service — no remote assertion/OCSP fetches | OV-F7: mitigation was prose, now code |

### Eng outside-voice dispositions (native fallback subagent; claude-code OAuth still expired)

16 findings, VERDICT: FINDINGS. Applied: F1->D7+T13, F2->T1 deps (incl.
python-multipart — UploadFile hard requirement), F3->invariant corrected
(UploadFile spools >1MB, auto-cleaned; THREAT_MODEL documents), F4->T2
mid-stream cap, F5->T11 rewritten (cert-gen, trust anchors PEM, ta_url
spike, no committed keys), F6->T4 results-schema pinning, F7->D16, F8->D9
hygiene, F9->T3 proxy trust, F10->D15, F11->T4/T10 verdict-not-bytes,
F12->D8 float|None, F13->error-map layering fix, F14->D13, F15->T5 bench job
non-blocking for Wave 1 (estimated target, no baseline), F16->D8.

### Eng Sections 1-4 findings (summary)

- Architecture: two-tree import gap (F1) resolved by D7; native isolation
  deferred to launch gate (D10); verdict schema frozen forward-compat (D8).
- Code quality: dep list was incomplete (F2) -> T1 owns pyproject; ManagedResource
  lifecycle (F10->D15); lazy import (D14); error taxonomy unchanged.
- Tests: results-schema pinning (F6), verdict-not-bytes determinism (F11),
  chunked-oversize test (F4), XFF-spoof test (F9), contract/schema test (T1).
- Performance: 25MB cap confirmed; lazy c2pa import protects healthcheck;
  bench job non-blocking Wave 1 (F15); cold+warm split retained.

Spike scope (before T1/T2/T11 build, ~30min each, one session):
1. PEND-04/D9: Reader stream API + seekable-stream requirement + try_create->None NO_MANIFEST path.
2. T11/D8-adjacent: ta_url optionality (offline signing), Settings trust_anchors PEM shape, cert chain requirements.
3. F6: get_validation_results() diagnostics fields for UNTRUSTED_SIGNER vs INVALID_SIGNATURE.
4. D13: c2pa-python py.typed/stub availability for mypy strict.

Approval readiness: PASS — all eng-owned PENDs resolved or spike-scoped;
PEND-02 (hosting) remains user-owned, non-blocking for Wave 1, owns D10
escalation. Unresolved decisions: 0.

## Eng Re-Review — post-Wave-1 (2026-12-01)

Target: this plan file, re-reviewed after Wave 1 (T1–T14, commits
d21aa0f..6346b85) and Wave-2 scaffolding (`scoring.py`, `eval_gate.py`)
landed. Scope of this pass: the remaining unbuilt plan surface — the
Wave-2 detector unit and Wave-3 launch. Wave-1 implementation verified
against plan: 25 tests green, ruff/mypy strict clean, bench p95 6.2ms.

Reality rows (tier 1):
- premise-table: pass — remaining claims are contract-level, receipts cited below.
- already-done: pass — ADR-0001 exists (docs/adr/0001); TASKS.md Wave-2
  "Write ADR-001" checkbox stale (F7).
- surface-check: pass — eval_gate.py env contract verified by execution
  (SKIP exit 0 with no datasets).
- binding-decisions: pass — D4/D17–D20 recorded below; no overruled defaults.
- numbers: pass — 0.96 AUC / 1% FPR / 150ms budgets carried from SPEC:18
  [re-measure before gate]; OOD threshold TBD at detector design.
- deferred-asks: pass — TODOS.md items remain deferred with requirements.
- pr-count: n/a — single local branch, no PR workflow yet (PEND-02).

### Findings

- F-A [HIGH] (9/10) benchmarks/eval_gate.py:122 — OOD slice report-only;
  `passed = auc >= 0.96 and fpr <= 0.01` cannot fail on OOD collapse.
  -> D17.
- F-B [HIGH] (9/10) src/veritas_id/scoring.py:38 — gate advisory only;
  no recorded PASS artifact binds scorer activation; SKIP exits 0.
  -> D19.
- F-C [HIGH] (8/10) src/veritas_id/verify.py:162 — score() sync on event
  loop, every verdict, 150ms p95 will break; serving shape undecided.
  -> D18.
- F-D [MED] (8/10) trust_score semantics undefined (P(authentic)? deepfake?
  blend?) — detector choice depends on it. -> D20.
- F-E [MED] (8/10) eval_gate.py:33-43,93-97 — dataset contract implicit
  (parent-dir name sniffing), no manifest/version/hash, no acquisition
  runbook (FF++/ASVspoof require license agreements).
- F-F [LOW] (9/10) verify.py:162 + eval_gate.py:100 — mime_type hardcoded
  ("application/octet-stream" / "image/jpeg" for all files).
- F-G [LOW] (8/10) TASKS.md:9-13 — Wave-2 checklist stale (ADR-001 done;
  items don't reflect D4 unit).

### Decisions (D17–D20, answered 2026-12-01)

| ID | Decision | Answer |
|----|----------|--------|
| D17 | OOD slice gate strictness | ADD OOD threshold to pass/fail — gate cannot PASS on in-dist-only detector; exact OOD metric/threshold set at detector design (AUC on OOD slice or bounded mean-score; record in ADR-002) |
| D18 | trust_score serving shape | SAME endpoint, sync + re-baseline — score stays in /v1/verify; inference must run off the event loop (thread pool); p95 budget re-baselined for the scored path; score only computed where contract requires (define per-verdict policy in ADR-002) |
| D19 | Gate enforcement | RECORDED ARTIFACT + HARD CHECK — eval_gate.py writes docs/eval/gate-result.json (metrics, dataset manifest hashes, scorer id/version, date, OOD result); get_scorer() returns non-Null scorer ONLY when a fresh PASS artifact exists; CI runs eval_gate with --strict (SKIP = fail) once datasets are configured |
| D20 | trust_score semantics | COMBINED provenance+authenticity — single trust signal blending C2PA verdict and media-authenticity score; formula + per-verdict policy defined in ADR-002 before detector implementation |

### Implementation tasks (Wave-2 plan amendments)

- [ ] **T15 (P1)** — benchmarks/eval_gate.py — add OOD pass/fail criterion
  (per D17), --strict mode (SKIP=fail), write docs/eval/gate-result.json
  artifact (per D19), explicit dataset manifest format replacing
  parent-dir name sniffing (F-E).
- [x] **T16 (P1)** — src/veritas_id/scoring.py — get_scorer() hard check:
  refuse non-Null scorer without fresh PASS artifact (per D19);
  document combined-score contract pointer to ADR-002 (D20).
- [x] **T17 (P1)** — docs/adr/0002 — trust_score semantics: combined
  provenance+authenticity formula, per-verdict scoring policy, OOD
  metric/threshold, serving/re-baseline note (D17/D18/D20). BLOCKS
  detector implementation.
- [ ] **T18 (P2)** — dataset acquisition runbook — FF++/ASVspoof license
  steps, manifest format, hashing, dev subset for local iteration (F-E).
- [ ] **T19 (P2)** — TASKS.md Wave-2 checklist rewrite to the D4 unit
  (F-G); check off ADR-001.
- [ ] **T20 (P3)** — verify.py mime_type plumbing (F-F) — pass detected
  media type, not octet-stream; align eval_gate per-file mime.

Approval readiness: PASS — all four Wave-2 gate decisions answered;
PEND-02 (hosting) remains user-owned and still gates Wave-3 launch,
native-crash isolation, and shared rate-limit storage. Unresolved: 0.

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | CLEAR | 3 cuts + auth posture |
| Outside Review | native fallback (claude-code OAuth expired) | Independent 2nd opinion | 2 | issues_found→applied | 10 + 16 findings dispositioned |
| Eng Review | `/plan-eng-review` | Architecture & tests | 2 | ISSUES OPEN→resolved | 4 arch + 14 error + 7 threat + 5 data + 0 quality + test gaps + 4 obs + 1 deploy + 10 future; re-review: 7 findings, 4 decisions |
| Design Review | — | UI/UX gaps | 0 | — | no UI scope |
| DX Review | — | Developer experience | 0 | — | not run |

- **OUTSIDE COVERAGE:** native fallback both runs (claude-code CLI auth expired); no clean-review credit claimed for external provider.
- **VERDICT:** CEO CLEARED; ENG CLEARED for Wave 1 (implemented); Wave-2 detector unit gated on ADR-0002 + T15–T18.

NO UNRESOLVED DECISIONS
