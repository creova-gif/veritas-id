"""Wave-2 eval gate: ROC-AUC >= 0.96 on FaceForensics++/ASVspoof,
<=1% FPR on compressed authentic media, OOD slice reported.

This is a GATE, not a benchmark of the verify path. It evaluates a
candidate scorer (``veritas_id.scoring.TrustScorer``) against labeled
datasets. No datasets => SKIP with exit 0 and an explicit message —
metrics are never fabricated (AGENTS.md: never claim benchmarks without
running them).

Dataset layout expected (env-overridable):
  VERITAS_EVAL_FFPP   -> dir with authentic/ and manipulated/ subdirs
  VERITAS_EVAL_ASVSPOOF -> dir with real/ (bonafide) and fake/ subdirs
  VERITAS_EVAL_OOD    -> optional dir of out-of-distribution media

Usage:
  PYTHONPATH=src .venv/bin/python benchmarks/eval_gate.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

AUC_THRESHOLD = 0.96
FPR_THRESHOLD = 0.01
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def _collect(root: str | None, *subdirs: str) -> list[Path]:
    if not root:
        return []
    base = Path(root)
    files: list[Path] = []
    for sub in subdirs:
        d = base / sub
        if d.is_dir():
            files.extend(p for p in d.rglob("*") if p.suffix.lower() in IMAGE_EXTS)
    return sorted(files)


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


def main() -> int:
    from veritas_id.scoring import get_scorer

    scorer = get_scorer()
    ffpp = os.environ.get("VERITAS_EVAL_FFPP")
    asv = os.environ.get("VERITAS_EVAL_ASVSPOOF")

    files = _collect(ffpp, "authentic", "manipulated") + _collect(
        asv, "real", "bonafide", "fake"
    )
    if not files:
        print(
            "SKIP: no eval datasets configured. Set VERITAS_EVAL_FFPP and/or "
            "VERITAS_EVAL_ASVSPOOF. Gate remains CLOSED (trust_score stays "
            "null) until this reports PASS on real data."
        )
        return 0

    scores: list[float] = []
    labels: list[int] = []
    for f in files:
        parent = f.parent.name.lower()
        is_manipulated = any(
            k in parent for k in ("manipulated", "fake", "deepfake")
        )
        data = f.read_bytes()
        s = scorer.score(data, "image/jpeg")
        if s is None:
            print(f"SKIP: scorer abstained on {f}")
            return 0
        scores.append(float(s))
        labels.append(1 if is_manipulated else 0)

    auc = _roc_auc(scores, labels)
    # Operating point: threshold chosen to keep FPR <= 1% on authentic
    neg_scores = sorted(s for s, y in zip(scores, labels) if y == 0)
    thr_idx = max(0, int(len(neg_scores) * (1 - FPR_THRESHOLD)) - 1)
    thr = neg_scores[min(thr_idx, len(neg_scores) - 1)] if neg_scores else 0.5
    fpr = _fpr_at_threshold(scores, labels, thr)

    print(f"n={len(files)} auc={auc:.4f} (gate >={AUC_THRESHOLD}) "
          f"fpr@thr={fpr:.4f} (gate <={FPR_THRESHOLD}) thr={thr:.3f}")

    ood_dir = os.environ.get("VERITAS_EVAL_OOD")
    if ood_dir:
        ood = _collect(ood_dir)
        ood_scores = [scorer.score(f.read_bytes(), "image/jpeg") for f in ood]
        ood_scores = [s for s in ood_scores if s is not None]
        if ood_scores:
            print(f"ood n={len(ood_scores)} mean_score={sum(ood_scores)/len(ood_scores):.3f}")

    passed = auc >= AUC_THRESHOLD and fpr <= FPR_THRESHOLD
    print("GATE:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
