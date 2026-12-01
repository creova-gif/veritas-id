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

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

_GATE_RESULT_ENV = "VERITAS_GATE_RESULT_PATH"
_DEFAULT_GATE_RESULT = Path("docs/eval/gate-result.json")
_GATE_MAX_AGE = timedelta(days=180)
_SUPPORTED_GATE_VERSIONS = {1}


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


def _gate_result_path() -> Path:
    override = os.environ.get(_GATE_RESULT_ENV)
    return Path(override) if override else _DEFAULT_GATE_RESULT


def gate_passed(*, scorer_id: str, scorer_version: str) -> bool:
    """Hard check (ADR-0002 §2): a non-Null scorer may serve traffic only
    when a fresh PASS artifact exists for exactly this scorer.

    Fails closed: missing file, unreadable JSON, unsupported gate_version,
    non-PASS verdict, stale timestamp, or scorer mismatch all return False.
    """
    try:
        raw = json.loads(_gate_result_path().read_text())
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(raw, dict) or raw.get("verdict") != "PASS":
        return False
    if raw.get("gate_version") not in _SUPPORTED_GATE_VERSIONS:
        return False
    if raw.get("scorer_id") != scorer_id or raw.get("scorer_version") != scorer_version:
        return False
    try:
        ts = datetime.fromisoformat(str(raw.get("timestamp", "")))
    except ValueError:
        return False
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    age = datetime.now(UTC) - ts
    return timedelta(0) <= age <= _GATE_MAX_AGE


def get_scorer() -> TrustScorer:
    """Return the active scorer.

    ``VERITAS_ML_ENABLED=1`` is reserved for post-gate Wave 2 and currently
    has no implementation — enabling it is a no-op that still returns
    NullScorer until a gated detector lands. Wave-2 detector constructors
    MUST call ``gate_passed(scorer_id=..., scorer_version=...)`` before
    registering a non-Null scorer; this is deliberate: the env flag can
    never silently activate an unevaluated model.
    """
    return NullScorer()
