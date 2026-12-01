"""ML trust-score interface — Wave 2 gate scaffolding.

Contract (TODOS.md / D4): a trust score may ONLY reach callers after the
eval gate passes — >=0.96 ROC-AUC on FaceForensics++/ASVspoof, <=1%
false-positive rate on compressed authentic media, plus a reported OOD
slice. Until then every scorer returns ``None`` and ``/v1/verify`` keeps
emitting ``trust_score: null``.

Detectors are intentionally NOT implemented here. This module defines the
seam Wave 2 plugs into.
"""

from __future__ import annotations

import os
from typing import Protocol


class TrustScorer(Protocol):
    """Scores media bytes; returns a trust score in [0, 1] or None."""

    def score(self, data: bytes, mime_type: str) -> float | None: ...


class NullScorer:
    """Wave-1/Wave-2-pre-gate scorer: always abstains.

    This is the ONLY scorer permitted until benchmarks/eval_gate.py
    reports a passing gate on real datasets.
    """

    def score(self, data: bytes, mime_type: str) -> float | None:
        return None


def get_scorer() -> TrustScorer:
    """Return the active scorer.

    ``VERITAS_ML_ENABLED=1`` is reserved for post-gate Wave 2 and currently
    has no implementation — enabling it is a no-op that still returns
    NullScorer until a gated detector lands. This is deliberate: the env
    flag can never silently activate an unevaluated model.
    """
    if os.environ.get("VERITAS_ML_ENABLED") == "1":
        # Gate: a real scorer may only be returned here after
        # benchmarks/eval_gate.py passes on the required datasets.
        return NullScorer()
    return NullScorer()
