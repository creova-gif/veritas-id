"""FastAPI app factory for the VeritasID verify service."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from slowapi.errors import RateLimitExceeded

from api.middleware import rate_limit_exceeded_handler
from api.routes.verify import limiter, router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def create_app() -> FastAPI:
    app = FastAPI(title="VeritasID", version="0.1.0")
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.include_router(router)

    @app.get("/healthcheck")
    async def healthcheck() -> dict[str, str]:
        # c2pa is lazy-imported inside the verify path (D14), so this
        # stays fast and does not pay the native library cold-start cost.
        return {"status": "ok"}

    @app.get("/metrics")
    async def metrics() -> dict[str, object]:
        from api.routes.verify import _VERDICT_COUNTS, METRICS

        return {**METRICS, "verify_by_verdict": dict(_VERDICT_COUNTS)}

    return app


app = create_app()
