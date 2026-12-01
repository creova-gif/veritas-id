"""Rate limiting + middleware wiring.

slowapi (limits) with in-memory storage for Wave 1 (D11). When the deploy
target runs >1 replica or sits behind a proxy, set ``VERITAS_RATE_LIMIT_STORAGE=redis://...``
and ensure proxy headers are trusted (uvicorn --proxy-headers or
ProxyHeadersMiddleware) so X-Forwarded-For cannot spoof the limiter key
(eng OV-F9 / OV-6 launch gate).
"""

from __future__ import annotations

import os

from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.requests import Request
from starlette.responses import JSONResponse


def _key_func(request: Request) -> str:
    return get_remote_address(request)


def build_limiter() -> Limiter:
    storage = os.environ.get("VERITAS_RATE_LIMIT_STORAGE") or "memory://"
    # headers_enabled=False: endpoints return pydantic models, not Response
    # objects; slowapi's header injection requires a Response instance.
    # Retry-After on 429s still comes from rate_limit_exceeded_handler.
    return Limiter(key_func=_key_func, storage_uri=storage, headers_enabled=False)


async def rate_limit_exceeded_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "rate limit exceeded", "error_class": "rate_limited"},
        headers={"Retry-After": str(getattr(exc, "detail", "60"))},
    )
