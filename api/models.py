"""Pydantic request/response models — module scope per prior learning
fastapi-get-type-hints-nested-models (nested models defined at import
time, never inside function signatures)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

from veritas_id.verdicts import Verdict

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25MB cap on file-part bytes (D8)
ALLOWED_MIME = frozenset({"image/jpeg", "image/png"})
_MAGIC = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
}


class ManifestSummary(BaseModel):
    claim_generator: str | None = None
    signature_issuer: str | None = None


class VerifyResponse(BaseModel):
    verdict: Verdict
    manifest_summary: dict[str, Any] | None = None
    reason: str | None = None
    # Reserved for Wave-2 ML scoring; typed float|None now so the schema
    # does not change when scoring lands (eng OV-F12 / D8).
    trust_score: float | None = None
    # ADR-0002 §1: additive audit detail, emitted only when trust_score
    # is non-null. Optional so pre-Wave-2 clients are unaffected.
    trust_score_detail: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    detail: str
    error_class: Literal[
        "validation", "payload_too_large", "unsupported_media", "rate_limited"
    ]
