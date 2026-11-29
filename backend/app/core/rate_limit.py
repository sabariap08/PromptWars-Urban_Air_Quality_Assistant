"""Global and stricter LLM route rate limiting."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from limits import parse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.core.errors import ApiError, envelope
from app.core.http import client_ip

limiter = Limiter(key_func=get_remote_address, default_limits=[])


def _under_limit(rate: str, key: str) -> bool:
    """Consume one slot from a named rate-limit window."""
    return bool(limiter.limiter.hit(parse(rate), key))


async def enforce_llm_limit(request: Request) -> None:
    """Apply per-minute and per-day LLM limits for the resolved client IP."""
    config = request.app.state.config
    address = client_ip(request, config.trusted_proxy_ips)
    windows = (
        (f"{config.llm_rate_limit_per_minute}/minute", f"llm:{address}:minute"),
        (f"{config.llm_rate_limit_per_day}/day", f"llm:{address}:day"),
    )
    if not all(_under_limit(rate, key) for rate, key in windows):
        raise ApiError(429, "RATE_LIMITED", "Too many requests; please slow down")


async def rate_limit_handler(_: Request, __: Exception) -> JSONResponse:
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
    app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
