"""C2PA manifest verification service.

Wraps c2pa-python (lazy-imported so /healthcheck and module import stay
fast and the native library load is isolated to the verify path — eng D14).
All c2pa Context/Settings/Reader objects are ManagedResource context
managers and are closed via ``with`` (eng D15).

Remote fetching is disabled explicitly (eng D16): no remote manifest or
OCSP fetches are performed regardless of upstream defaults.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from veritas_id.verdicts import Verdict

_MAX_MANIFEST_SUMMARY_KEYS = 32

# c2pa validation-results failure codes that mean "signature cryptographically
# bad" vs "signature fine but signer not trusted" (spike-verified on
# c2pa-python 0.39.0 / c2pa-rs 0.92).
_UNTRUSTED_CODES = frozenset({"signingCredential.untrusted"})


@dataclass(frozen=True)
class VerifyResult:
    verdict: Verdict
    manifest_summary: dict[str, Any] | None = None
    reason: str | None = None
    trust_score: float | None = None
    trust_score_detail: dict[str, Any] | None = None
    trust_store_freshness: str = "bundled"


@dataclass
class _TrustConfig:
    anchors_pem: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


def _load_trust_anchors() -> str | None:
    """Load PEM trust anchors from VERITAS_TRUST_ANCHORS_PATH, if set."""
    path = os.environ.get("VERITAS_TRUST_ANCHORS_PATH")
    if not path:
        return None
    return Path(path).read_text(encoding="utf-8")


def _build_context() -> Any:
    """Build a c2pa Context with trust anchors + remote fetch disabled."""
    import c2pa  # lazy: native lib load happens here only (D14)

    settings_config: dict[str, Any] = {
        "verify": {
            "remote_manifest_fetch": False,
            "verify_ocsp": False,
        }
    }
    anchors = _load_trust_anchors()
    if anchors is not None:
        settings_config["trust"] = {"trust_anchors": anchors}
    settings = c2pa.Settings.from_dict(settings_config)
    try:
        return c2pa.Context(settings=settings)
    finally:
        settings.close()


def _failure_codes(validation_results: dict[str, Any] | None) -> list[str]:
    if not isinstance(validation_results, dict):
        return []
    manifest = validation_results.get("activeManifest") or {}
    codes: list[str] = []
    for entry in manifest.get("failure") or []:
        code = entry.get("code")
        if isinstance(code, str):
            codes.append(code)
    return codes


def _map_verdict(validation_state: str | None, failure_codes: list[str]) -> Verdict:
    """Map c2pa validation outcome to the wire verdict enum.

    Fail-closed invariant (GAP-01): anything unrecognized maps to
    PARSE_ERROR-adjacent INVALID_SIGNATURE only when signature failures are
    present; otherwise VALID requires an explicit trusted/valid state AND
    zero failure codes. Unknown states never produce VALID.
    """
    if any(code in _UNTRUSTED_CODES for code in failure_codes):
        return Verdict.UNTRUSTED_SIGNER
    if validation_state == "Invalid":
        # Covers tampered content (assertion.hashedURI.mismatch etc.) and
        # bad signatures — both are INVALID_SIGNATURE to callers.
        return Verdict.INVALID_SIGNATURE
    if validation_state == "Trusted":
        return Verdict.VALID if not failure_codes else Verdict.INVALID_SIGNATURE
    if validation_state == "Valid":
        # Crypto-valid but not trusted and no explicit untrusted code:
        # still not VALID under our trust policy.
        return Verdict.UNTRUSTED_SIGNER if failure_codes else Verdict.VALID
    if failure_codes:
        return Verdict.INVALID_SIGNATURE
    # Unknown/None state with no failures: fail closed, never VALID.
    return Verdict.INVALID_SIGNATURE


def _manifest_summary(reader: Any) -> dict[str, Any] | None:
    try:
        raw = reader.json()
    except Exception:  # noqa: BLE001 - manifest summary is best-effort; verdict already determined
        return None
    if not isinstance(raw, str):
        return None
    import json

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return {k: data[k] for k in list(data)[:_MAX_MANIFEST_SUMMARY_KEYS]}


def verify_manifest(data: bytes, mime_type: str | None = None) -> VerifyResult:
    """Verify C2PA manifest in ``data`` (in-memory; seekable stream).

    Never raises for content problems — returns a VerifyResult verdict.
    Raises only for programmer/environment errors.
    """
    import io

    import c2pa  # lazy (D14)

    stream = io.BytesIO(data)
    try:
        with _build_context() as ctx:
            reader = c2pa.Reader.try_create(None, stream, context=ctx)
            if reader is None:
                return VerifyResult(verdict=Verdict.NO_MANIFEST)
            try:
                state = reader.get_validation_state()
                results = reader.get_validation_results()
                summary = _manifest_summary(reader)
            finally:
                reader.close()
    except c2pa.C2paError as exc:
        # c2pa-python exposes typed subclasses dynamically; classify by name.
        if "NotSupported" in type(exc).__name__:
            return VerifyResult(verdict=Verdict.UNSUPPORTED_FORMAT, reason=str(exc))
        return VerifyResult(verdict=Verdict.PARSE_ERROR, reason=str(exc))

    codes = _failure_codes(results)
    verdict = _map_verdict(state, codes)
    # Trust score seam (Wave 2, ADR-0002): scorer returns P(authentic);
    # verify_manifest blends it with the provenance constant. Scorer
    # abstains until eval_gate.py passes; trust_score stays null meanwhile.
    from veritas_id.scoring import (
        NO_SCORE_VERDICTS,
        combined_trust_score,
        get_scorer,
    )

    trust_score: float | None = None
    trust_score_detail: dict[str, Any] | None = None
    if verdict.value not in NO_SCORE_VERDICTS:
        scorer = get_scorer()
        authenticity = scorer.score(data, mime_type or "application/octet-stream")
        w_prov = float(getattr(scorer, "w_prov", 0.5))
        trust_score, trust_score_detail = combined_trust_score(
            authenticity, verdict.value, w_prov=w_prov
        )
        if trust_score_detail is not None:
            trust_score_detail["scorer_id"] = getattr(
                scorer, "scorer_id", type(scorer).__name__
            )
            trust_score_detail["scorer_version"] = getattr(
                scorer, "scorer_version", "unknown"
            )
    return VerifyResult(
        verdict=verdict,
        manifest_summary=summary,
        reason=None if verdict == Verdict.VALID else (codes[0] if codes else state),
        trust_score=trust_score,
        trust_score_detail=trust_score_detail,
    )
