"""Wave-2 eval gate (ADR-0002 §2): AUC >= 0.96 in-dist, FPR <= 1%,
OOD AUC >= 0.80 with n >= 200 — all three required for PASS.

Scorer contract: ``score()`` returns P(authentic). Gate metrics are
computed on suspicion = 1 - P(authentic) so that label 1 (manipulated)
correlates with higher scores — otherwise a perfect detector would score
AUC ~0 and FAIL.

This is a GATE, not a benchmark of the verify path. It evaluates a
candidate scorer (``veritas_id.scoring.TrustScorer``) against labeled
datasets and writes ``docs/eval/gate-result.json`` — the artifact
``scoring.gate_passed()`` hard-checks before any non-Null scorer may
serve traffic. Metrics are never fabricated: no datasets => SKIP.

Dataset contract: each env-pointed dir contains ``manifest.jsonl`` with
one JSON object per line: {"path", "label", "source", "generator"?}.
``path`` is relative to the manifest dir; ``label`` is "authentic"/0 or
"manipulated"/1 ("real"/"fake"/"deepfake" accepted as aliases).
Optional "mime" overrides the extension-derived MIME type.

Env:
  VERITAS_EVAL_FFPP      -> dataset dir (manifest.jsonl)
  VERITAS_EVAL_ASVSPOOF  -> dataset dir (manifest.jsonl)
  VERITAS_EVAL_OOD       -> OOD dataset dir (manifest.jsonl, labeled)

Usage:
  PYTHONPATH=src .venv/bin/python benchmarks/eval_gate.py [--strict]
  --strict: SKIP exits 1 (CI mode once datasets are configured).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

AUC_THRESHOLD = 0.96
FPR_THRESHOLD = 0.01
OOD_AUC_THRESHOLD = 0.80
OOD_MIN_N = 200
GATE_VERSION = 1
# Output path honors the same env override scoring.gate_passed() reads,
# so dev runs can write a scratch artifact that never activates a scorer.
ARTIFACT_PATH = Path(
    os.environ.get(
        "VERITAS_GATE_RESULT_PATH",
        str(ROOT / "docs" / "eval" / "gate-result.json"),
    )
)
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
SCORED_P95_BUDGET_MS = 400.0  # ADR-0002 §3 scored-path budget
_SCORED_BENCH_N = 30
_POSITIVE = {"manipulated", "fake", "deepfake", 1, "1"}
_NEGATIVE = {"authentic", "real", "bonafide", 0, "0"}


def _load_manifest(dataset_dir: str, name: str) -> tuple[list[dict[str, Any]], str]:
    """Return (entries, manifest_sha256). Raises ValueError on bad input."""
    base = Path(dataset_dir)
    manifest = base / "manifest.jsonl"
    raw = manifest.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    entries: list[dict[str, Any]] = []
    for lineno, line in enumerate(raw.decode().splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{name}: manifest.jsonl:{lineno}: bad JSON") from exc
        if not isinstance(obj, dict) or "path" not in obj or "label" not in obj:
            raise ValueError(f"{name}: manifest.jsonl:{lineno}: needs path+label")
        label = obj["label"]
        if label in _POSITIVE:
            obj["_y"] = 1
        elif label in _NEGATIVE:
            obj["_y"] = 0
        else:
            raise ValueError(f"{name}: manifest.jsonl:{lineno}: bad label {label!r}")
        obj["_abspath"] = str((base / str(obj["path"])).resolve())
        # Metric slice key: generator alone, or generator@compression when
        # the manifest carries a compression axis (FF++ c23/c40/raw).
        gen = str(obj.get("generator") or "unknown")
        comp = obj.get("compression")
        obj["_group"] = f"{gen}@{comp}" if comp else gen
        entries.append(obj)
    if not entries:
        raise ValueError(f"{name}: empty manifest")
    return entries, sha


def _mime_for(entry: dict[str, Any]) -> str:
    mime = entry.get("mime")
    if isinstance(mime, str) and mime:
        return mime
    suffix = Path(str(entry["path"])).suffix.lower()
    return "image/png" if suffix == ".png" else "image/jpeg"


def _score_entries(
    scorer: Any, entries: list[dict[str, Any]], name: str
) -> tuple[list[float], list[int], list[str], int]:
    """Score entries; returns (scores, labels, generators, abstained)."""
    scores: list[float] = []
    labels: list[int] = []
    generators: list[str] = []
    abstained = 0
    for e in entries:
        p = Path(str(e["_abspath"]))
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            abstained += 1
            continue
        try:
            s = scorer.score(p.read_bytes(), _mime_for(e))
        except Exception:  # noqa: BLE001 - scorer failure counts as abstention
            abstained += 1
            continue
        if s is None:
            abstained += 1
            continue
        # score() returns P(authentic); metrics need suspicion scores.
        scores.append(round(1.0 - float(s), 4))
        labels.append(int(e["_y"]))
        generators.append(str(e.get("_group") or e.get("generator") or "unknown"))
    if abstained:
        print(f"WARN: {name}: {abstained} files missing/unscorable/abstained")
    return scores, labels, generators, abstained


def _per_generator_metrics(
    scores: list[float], labels: list[int], generators: list[str], thr: float
) -> dict[str, Any]:
    """Break metrics down by manifest ``generator`` field.

    FF++ manifests tag fakes with the manipulation method and reals with
    ``youtube-original``, so groups rarely contain both classes — report
    n_pos/n_neg, TPR@thr for manipulated groups, and AUC only where a
    group happens to have both.
    """
    groups: dict[str, dict[str, Any]] = {}
    for s, y, g in zip(scores, labels, generators):
        grp = groups.setdefault(g, {"scores": [], "labels": []})
        grp["scores"].append(s)
        grp["labels"].append(y)
    out: dict[str, Any] = {}
    for g, grp in sorted(groups.items()):
        gs, gy = grp["scores"], grp["labels"]
        n_pos = sum(gy)
        n_neg = len(gy) - n_pos
        entry: dict[str, Any] = {"n": len(gy), "n_pos": n_pos, "n_neg": n_neg}
        if n_pos:
            entry["tpr_at_threshold"] = round(
                sum(1 for s, y in zip(gs, gy) if y == 1 and s >= thr) / n_pos, 4
            )
        if n_neg:
            entry["fpr_at_threshold"] = round(
                sum(1 for s, y in zip(gs, gy) if y == 0 and s >= thr) / n_neg, 4
            )
        if n_pos and n_neg and len(gs) >= 4:
            try:
                entry["auc"] = round(_roc_auc(gs, gy), 4)
            except ValueError:
                pass
        out[g] = entry
    return out


def _roc_auc(scores: list[float], labels: list[int]) -> float:
    """Rank-based AUC (Mann-Whitney), no sklearn dependency."""
    pairs = sorted(zip(scores, labels), key=lambda p: p[0])
    n_pos = sum(labels)
    n_neg = len(labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("need both classes")
    rank_sum = 0.0
    i = 0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + j + 1) / 2
        rank_sum += avg_rank * sum(p[1] for p in pairs[i:j])
        i = j
    return (rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def _fpr_at_threshold(scores: list[float], labels: list[int], thr: float) -> float:
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not neg:
        return 0.0
    return sum(1 for s in neg if s >= thr) / len(neg)


def _write_artifact(
    verdict: str,
    scorer: Any,
    datasets: list[dict[str, Any]],
    metrics: dict[str, Any],
) -> None:
    payload = {
        "gate_version": GATE_VERSION,
        "timestamp": datetime.now(UTC).isoformat(),
        "verdict": verdict,
        "scorer_id": getattr(scorer, "scorer_id", type(scorer).__name__),
        "scorer_version": getattr(scorer, "scorer_version", "unknown"),
        "formula_version": getattr(scorer, "formula_version", "unversioned"),
        "w_prov": getattr(scorer, "w_prov", 0.5),
        "datasets": datasets,
        "metrics": metrics,
    }
    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    ARTIFACT_PATH.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"artifact: {ARTIFACT_PATH}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Wave-2 eval gate (ADR-0002)")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="SKIP exits 1 (CI mode once datasets are configured)",
    )
    args = parser.parse_args()

    # Eval mode: candidate scorers skip the gate_passed() check — the
    # gate exists to produce the PASS artifact, so it cannot require one.
    os.environ["VERITAS_EVAL_MODE"] = "1"

    from veritas_id.scoring import get_scorer

    scorer = get_scorer()
    dataset_dirs = {
        "ffpp": os.environ.get("VERITAS_EVAL_FFPP"),
        "asvspoof": os.environ.get("VERITAS_EVAL_ASVSPOOF"),
    }
    configured = {k: v for k, v in dataset_dirs.items() if v}
    if not configured:
        print(
            "SKIP: no eval datasets configured. Set VERITAS_EVAL_FFPP and/or "
            "VERITAS_EVAL_ASVSPOOF (each a dir with manifest.jsonl). Gate "
            "remains CLOSED (trust_score stays null) until PASS on real data."
        )
        _write_artifact("SKIP", scorer, [], {})
        return 1 if args.strict else 0

    datasets_meta: list[dict[str, Any]] = []
    all_scores: list[float] = []
    all_labels: list[int] = []
    total_abstained = 0
    try:
        gen_scores: list[float] = []
        gen_labels: list[int] = []
        gen_names: list[str] = []
        for name, d in configured.items():
            entries, sha = _load_manifest(d, name)
            s, y, g, ab = _score_entries(scorer, entries, name)
            total_abstained += ab
            datasets_meta.append(
                {
                    "name": name,
                    "manifest_sha256": sha,
                    "n_pos": sum(y),
                    "n_neg": len(y) - sum(y),
                    "n_scored": len(s),
                }
            )
            all_scores.extend(s)
            all_labels.extend(y)
            gen_scores.extend(s)
            gen_labels.extend(y)
            gen_names.extend(g)
    except (OSError, ValueError) as exc:
        print(f"FAIL: dataset error: {exc}")
        _write_artifact("FAIL", scorer, datasets_meta, {})
        return 1

    ood_auc: float | None = None
    ood_n = 0
    ood_dir = os.environ.get("VERITAS_EVAL_OOD")
    if ood_dir:
        try:
            ood_entries, ood_sha = _load_manifest(ood_dir, "ood")
            os_, oy, _og, oab = _score_entries(scorer, ood_entries, "ood")
            total_abstained += oab
            if len(os_) >= 2 and 0 < sum(oy) < len(oy):
                ood_auc = _roc_auc(os_, oy)
            ood_n = len(os_)
            datasets_meta.append(
                {
                    "name": "ood",
                    "manifest_sha256": ood_sha,
                    "n_pos": sum(oy),
                    "n_neg": len(oy) - sum(oy),
                    "n_scored": len(os_),
                }
            )
            print(f"ood n={ood_n} auc={ood_auc if ood_auc is None else f'{ood_auc:.4f}'}")
        except (OSError, ValueError) as exc:
            print(f"FAIL: OOD dataset error: {exc}")
            _write_artifact("FAIL", scorer, datasets_meta, {})
            return 1

    metrics: dict[str, Any] = {"ood_auc": ood_auc, "ood_n": ood_n}
    try:
        auc = _roc_auc(all_scores, all_labels)
        neg_scores = sorted(s for s, y in zip(all_scores, all_labels) if y == 0)
        # Operating threshold = smallest neg score with at most
        # FPR_THRESHOLD fraction of negatives at/above it. Count allowed
        # false positives explicitly — float quantile indexing overshoots
        # on small eval sets (600 negs -> 7/600 = 1.17% > 1%).
        allowed_fp = int(len(neg_scores) * FPR_THRESHOLD)
        thr_idx = max(0, len(neg_scores) - allowed_fp)
        thr = neg_scores[min(thr_idx, len(neg_scores) - 1)] if neg_scores else 0.5
        fpr = _fpr_at_threshold(all_scores, all_labels, thr)
    except ValueError as exc:
        print(f"FAIL: cannot compute metrics: {exc}")
        _write_artifact("FAIL", scorer, datasets_meta, metrics)
        return 1
    metrics.update(
        {"auc": round(auc, 4), "fpr_at_threshold": round(fpr, 4), "threshold": round(thr, 4)}
    )
    metrics["per_generator"] = _per_generator_metrics(
        gen_scores, gen_labels, gen_names, thr
    )

    # ADR-0002 §3: scored-path latency, recorded in the artifact. Runs
    # verify_manifest end-to-end so crypto + detector are both measured.
    scored_p95: float | None = None
    try:
        from veritas_id.verify import verify_manifest

        bench_data = (ROOT / "tests" / "fixtures" / "signed.jpg").read_bytes()
        ts: list[float] = []
        for _ in range(_SCORED_BENCH_N):
            t0 = time.perf_counter()
            # Route sniffs MIME before calling; mirror that here.
            verify_manifest(bench_data, "image/jpeg")
            ts.append((time.perf_counter() - t0) * 1000)
        ts.sort()
        scored_p95 = round(ts[min(len(ts) - 1, int(0.95 * len(ts)))], 1)
    except Exception as exc:  # noqa: BLE001 - bench failure is reported, not fatal
        print(f"WARN: scored-path bench failed: {exc}")
    metrics["scored_p95_ms"] = scored_p95
    if scored_p95 is not None:
        print(f"scored_p95_ms={scored_p95} (budget {SCORED_P95_BUDGET_MS})")

    print(
        f"n={len(all_scores)} auc={auc:.4f} (gate >={AUC_THRESHOLD}) "
        f"fpr@thr={fpr:.4f} (gate <={FPR_THRESHOLD}) thr={thr:.3f} "
        f"abstained={total_abstained}"
    )

    passed = (
        auc >= AUC_THRESHOLD
        and fpr <= FPR_THRESHOLD
        and ood_auc is not None
        and ood_auc >= OOD_AUC_THRESHOLD
        and ood_n >= OOD_MIN_N
        and total_abstained == 0
        and (scored_p95 is None or scored_p95 <= SCORED_P95_BUDGET_MS)
    )
    reasons = []
    if auc < AUC_THRESHOLD:
        reasons.append(f"auc {auc:.4f} < {AUC_THRESHOLD}")
    if fpr > FPR_THRESHOLD:
        reasons.append(f"fpr {fpr:.4f} > {FPR_THRESHOLD}")
    if ood_auc is None or ood_n < OOD_MIN_N:
        reasons.append(f"ood missing/small (n={ood_n}, need >={OOD_MIN_N})")
    elif ood_auc < OOD_AUC_THRESHOLD:
        reasons.append(f"ood_auc {ood_auc:.4f} < {OOD_AUC_THRESHOLD}")
    if total_abstained:
        reasons.append(f"{total_abstained} files abstained/unscorable")
    if scored_p95 is not None and scored_p95 > SCORED_P95_BUDGET_MS:
        reasons.append(f"scored_p95 {scored_p95}ms > {SCORED_P95_BUDGET_MS}ms")
    for r in reasons:
        print(f"FAIL reason: {r}")

    verdict = "PASS" if passed else "FAIL"
    print("GATE:", verdict)
    _write_artifact(verdict, scorer, datasets_meta, metrics)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
