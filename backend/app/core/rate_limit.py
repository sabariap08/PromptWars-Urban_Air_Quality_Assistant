"""Global and stricter LLM route rate limiting."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from limits import parse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.errors import ApiError, envelope

limiter = Limiter(key_func=get_remote_address, default_limits=[])
LLM_LIMIT = f"{settings.llm_rate_limit_per_minute}/minute"
GLOBAL_LIMIT = f"{settings.rate_limit_per_minute}/minute"


async def enforce_llm_limit(request: Request) -> None:
    """Dependency form of the strict limit; keeps route signatures intact for FastAPI."""
    config = request.app.state.config
    limit = parse(f"{config.llm_rate_limit_per_minute}/minute")
    key = f"llm:{get_remote_address(request)}"
    if not limiter.limiter.hit(limit, key):
        raise ApiError(429, "RATE_LIMITED", "Too many requests; please slow down")


async def rate_limit_handler(_: Request, _exc: RateLimitExceeded) -> JSONResponse:
    """Return a 429 envelope for slowapi rate-limit exceptions."""
    return JSONResponse(
        status_code=429,
        content=envelope("RATE_LIMITED", "Too many requests. Please try again shortly."),
        headers={"Retry-After": "60"},
    )


def install_rate_limiting(app: FastAPI) -> None:
    """Install the limiter, middleware, and exception handler on the app."""
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_exception_handler(RateLimitExceeded, rate_limit_handler)  # type: ignore[arg-type]
