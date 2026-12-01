# ADR-0002: trust_score semantics, eval-gate enforcement, and serving policy

- Status: Accepted (2026-12-01, eng re-review D17–D20)
- Blocks: all Wave-2 detector implementation (T15–T18)

## Context

Wave-2 scaffolding landed (`src/veritas_id/scoring.py`,
`benchmarks/eval_gate.py`) with `trust_score` reserved as `float | None`.
The eng re-review found four undecided contracts that detector work depends
on: what the score means, whether OOD can fail the gate, how an unevaluated
scorer is mechanically blocked, and how scoring fits the 150ms p95 budget.
Decisions D17–D20 (plan file, Eng Re-Review section) resolved the direction;
this ADR fixes the concrete contract.

## Decision

### 1. Semantics — combined provenance+authenticity (D20)

`trust_score` is a single float in `[0, 1]`:

```
trust_score = w_prov * provenance + (1 - w_prov) * authenticity
```

- `authenticity` = detector's P(media is authentic), `1.0` = real. `None`
  if the detector abstains → `trust_score` stays `null`.
- `provenance` is a fixed per-verdict constant:

  | verdict | provenance |
  |---|---|
  | `valid` | 1.0 |
  | `untrusted_signer` | 0.6 |
  | `invalid_signature` | 0.2 |
  | `no_manifest` | 0.5 |
  | `unsupported_format` / `parse_error` | 0.5 |

- `w_prov` defaults to `0.5` and is CALIBRATED on the eval gate data; the
  chosen value, formula version, and per-dataset metrics are recorded in
  `docs/eval/gate-result.json` (`formula_version` field). Changing the
  formula or weights requires a new `formula_version` and a fresh gate PASS.
- Scoring policy: the authenticity component runs on every request whose
  bytes decode as an allowlisted image type, regardless of verdict —
  provenance and authenticity are independent signals. Verdicts that fail
  before decode (`unsupported_format`, oversize, bad magic) return
  `trust_score: null` without invoking the scorer.
- Response gains an optional additive field `trust_score_detail`:
  `{model_id, formula_version, authenticity, provenance}` — non-breaking;
  emitted only when `trust_score` is non-null.

### 2. Eval gate — OOD can FAIL, artifact enforced (D17, D19)

`benchmarks/eval_gate.py` pass criteria (all required):

- ROC-AUC >= 0.96 on the in-distribution set (FF++ and/or ASVspoof).
- FPR <= 1% at the chosen operating threshold on authentic media.
- **OOD slice: ROC-AUC >= 0.80 with n >= 200**, computed the same way as
  in-dist. 0.80 is deliberately below the in-dist bar — OOD is harder —
  but far above the ~0.5–0.68 collapse the requirement exists to catch.
- Dataset contract: each eval dir contains a `manifest.jsonl`
  (`{"path", "label", "source", "generator"?}` per line). Parent-directory
  name sniffing is removed. Each dataset's manifest sha256 is recorded.

Gate artifact `docs/eval/gate-result.json` (written on every run):

```json
{"gate_version": 1, "timestamp": "...", "verdict": "PASS|FAIL|SKIP",
 "scorer_id": "...", "scorer_version": "...",
 "formula_version": "...", "w_prov": 0.5,
 "datasets": [{"name": "...", "manifest_sha256": "...", "n_pos": 0, "n_neg": 0}],
 "metrics": {"auc": 0.0, "fpr_at_threshold": 0.0, "threshold": 0.0,
             "ood_auc": 0.0, "ood_n": 0}}
```

Enforcement: `get_scorer()` returns a non-Null scorer ONLY when a
`gate-result.json` exists with `verdict == "PASS"`, `gate_version`
supported, `timestamp` < 180 days old, and `scorer_id`/`scorer_version`
matching the scorer being constructed. Otherwise it returns `NullScorer`
(soft-fail: score stays null, verify unaffected). `eval_gate.py --strict`
exits non-zero on SKIP or FAIL; CI runs `--strict` once datasets are
configured.

### 3. Serving — same endpoint, sync shape, re-baselined budget (D18)

- `trust_score` stays on `POST /v1/verify`; no separate endpoint.
- Inference runs off the event loop (`asyncio.to_thread` / thread-pool
  executor); the C2PA crypto path is untouched.
- Budgets: crypto path keeps p95 < 150ms (verified 6.2ms). The SCORED path
  gets its own benchmark (`benchmarks/verify_bench.py --scored`) with
  p95 target < 400ms CPU on the reference fixture — re-measured and
  recorded in `gate-result.json` (`metrics.scored_p95_ms`). If the chosen
  detector cannot meet it, the detector choice is wrong, not the budget.

## Alternatives Considered

- **Separate `/v1/score` endpoint or async job** (rejected, D18): splits
  the trust signal from the verdict callers already consume; adds API
  surface and a second round-trip for the common case.
- **OOD report-only** (rejected, D17): lets a detector PASS on
  in-distribution AUC while collapsing on unseen generators — the exact
  failure the OOD requirement exists to catch.
- **Manual gate discipline** (rejected, D19): relies on reviewers
  remembering; an artifact + hard check makes "unevaluated scorer reached
  callers" mechanically impossible.
- **trust_score = P(authentic) only** (rejected, D20): ignores the
  provenance signal we already compute; combined score is the product's
  actual claim.

## Consequences & Failure Modes

- Detector abstention on adversarial/corrupt-but-decodable input →
  `trust_score: null` (honest abstention, never a fabricated score).
- Stale gate artifact (>180d) → scorer auto-disables to NullScorer;
  monitoring should alert on `trust_score` null-rate spikes.
- `w_prov` calibration happens once at gate time; formula_version bump
  requires re-gating — prevents silent semantic drift.
- Sync inference still adds latency to every scored request; the 400ms
  scored-path budget is the contract, and per-verdict policy means
  undecodable inputs never pay it.
- OOD n>=200 requirement means small OOD sets SKIP rather than silently
  pass — intended.
