"""POST /v1/verify — C2PA manifest verification endpoint.

Open + rate-limited per D6/D11. Upload contract (D8): multipart/form-data,
single field ``file``; 25MB cap enforced by byte-counting the stream
mid-read (Content-Length is untrusted — chunked requests carry none).
The 415 layer is the INNER file: outer request is always multipart.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import time
from typing import BinaryIO

from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status

from api.middleware import build_limiter
from api.models import _MAGIC, MAX_UPLOAD_BYTES, VerifyResponse
from veritas_id.verdicts import Verdict
from veritas_id.verify import verify_manifest

logger = logging.getLogger("veritas_id.verify")

router = APIRouter()
limiter = build_limiter()
RATE_LIMIT = os.environ.get("VERITAS_RATE_LIMIT", "60/minute")

# Minimal in-process metrics (Wave-1 floor; Prometheus export is Wave-2).
METRICS: dict[str, float] = {
    "verify_total": 0.0,
    "verify_errors_total": 0.0,
    "verify_latency_ms_sum": 0.0,
}
_VERDICT_COUNTS: dict[str, float] = {}

_CHUNK = 1024 * 1024


def _read_capped(fileobj: BinaryIO) -> bytes:
    """Read the uploaded file part, aborting with 413 past the cap.

    Counts actual bytes streamed — a chunked request has no
    Content-Length and a declared length can lie (eng OV-F4).
    """
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = fileobj.read(_CHUNK)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="file too large",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _sniff_mime(data: bytes) -> str | None:
    for mime, magics in _MAGIC.items():
        if any(data.startswith(m) for m in magics):
            return mime
    return None


@router.post("/v1/verify", response_model=VerifyResponse)
@limiter.limit(RATE_LIMIT)
async def verify(
    request: Request,
    file: UploadFile = File(...),  # noqa: B008 - FastAPI File() default idiom
) -> VerifyResponse:
    # Declared content-type is advisory only; magic bytes decide.
    data = _read_capped(file.file)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="empty file",
        )
    mime = _sniff_mime(data)
    if mime is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="unsupported media type",
        )
    start = time.perf_counter()
    # D18: scoring inference is blocking CPU work — run the whole verify
    # off the event loop so a slow detector cannot stall other requests.
    result = await asyncio.to_thread(verify_manifest, data, mime)
    latency_ms = (time.perf_counter() - start) * 1000
    METRICS["verify_total"] += 1
    METRICS["verify_latency_ms_sum"] += latency_ms
    _VERDICT_COUNTS[result.verdict.value] = _VERDICT_COUNTS.get(result.verdict.value, 0) + 1
    if result.verdict not in (Verdict.VALID, Verdict.NO_MANIFEST):
        METRICS["verify_errors_total"] += 1
    logger.info(
        "verify verdict=%s reason=%s sha256=%s latency_ms=%.1f bytes=%d",
        result.verdict.value,
        result.reason,
        hashlib.sha256(data).hexdigest(),
        latency_ms,
        len(data),
    )
    return VerifyResponse(
        verdict=result.verdict,
        manifest_summary=result.manifest_summary,
        reason=result.reason,
        trust_score=result.trust_score,
        trust_score_detail=result.trust_score_detail,
    )
