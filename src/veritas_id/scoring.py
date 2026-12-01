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
# ADR-0002 §2: a PASS only counts when it was measured on the contracted
# datasets — at least one in-dist set (FF++/ASVspoof) plus the OOD slice.
_INDIST_NAMES = {"ffpp", "asvspoof"}
_REQUIRED_DATASET_NAMES = {"ood"}


class TrustScorer(Protocol):
    """Authenticity detector: returns P(media is authentic) in [0, 1].

    This is the RAW detector signal — the value eval_gate.py measures.
    The combined ``trust_score`` (ADR-0002 §1) is computed by
    ``verify_manifest``, not by the scorer. Detectors may expose
    ``scorer_id``, ``scorer_version``, ``formula_version`` and ``w_prov``
    attributes; ``eval_gate.py`` records them in gate-result.json.
    """

    def score(self, data: bytes, mime_type: str) -> float | None: ...


# ADR-0002 §1: provenance component per C2PA verdict.
PROVENANCE_BY_VERDICT: dict[str, float] = {
    "valid": 1.0,
    "untrusted_signer": 0.6,
    "invalid_signature": 0.2,
    "no_manifest": 0.5,
    "unsupported_format": 0.5,
    "parse_error": 0.5,
}

# ADR-0002 §1: verdicts that fail before the media decodes never invoke
# the scorer and emit trust_score=null.
NO_SCORE_VERDICTS = frozenset({"unsupported_format", "parse_error"})

DEFAULT_W_PROV = 0.5
FORMULA_VERSION = "fv1"


def combined_trust_score(
    authenticity: float | None,
    verdict: str,
    w_prov: float = DEFAULT_W_PROV,
) -> tuple[float | None, dict[str, float | str] | None]:
    """Blend detector authenticity with the provenance constant.

    Returns ``(trust_score, detail)``; both None when authenticity is
    None (honest abstention) or the verdict is in NO_SCORE_VERDICTS.
    """
    if authenticity is None or verdict in NO_SCORE_VERDICTS:
        return None, None
    prov = PROVENANCE_BY_VERDICT.get(verdict, 0.5)
    score = round(w_prov * prov + (1.0 - w_prov) * authenticity, 4)
    detail: dict[str, float | str] = {
        "formula_version": FORMULA_VERSION,
        "w_prov": w_prov,
        "authenticity": round(authenticity, 4),
        "provenance": prov,
    }
    return score, detail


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
    datasets = raw.get("datasets")
    names = {
        d.get("name")
        for d in datasets
        if isinstance(d, dict)
    } if isinstance(datasets, list) else set()
    if not (names & _INDIST_NAMES) or not _REQUIRED_DATASET_NAMES <= names:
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

    ``score()`` returns P(authentic) — the raw detector signal measured
    by the eval gate. Callers combine it via ``combined_trust_score``.

    ``VERITAS_ML_ENABLED=1`` activates the registered detector adapter
    (currently UnivFD ViT-B/32, D21) — but only when ``gate_passed()``
    authorizes its exact weights. Any missing prerequisite falls back to
    NullScorer: the flag can never activate an unevaluated model.
    """
    if os.environ.get("VERITAS_ML_ENABLED") != "1":
        return NullScorer()
    try:
        from veritas_id.detectors.univfd import create_univfd_scorer
    except ImportError:
        return NullScorer()
    scorer = create_univfd_scorer()
    return scorer if scorer is not None else NullScorer()
