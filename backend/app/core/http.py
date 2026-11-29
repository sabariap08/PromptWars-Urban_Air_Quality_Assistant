"""Small HTTP middleware for security headers and global request throttling."""

from __future__ import annotations

import logging
from collections import OrderedDict, deque
from collections.abc import Collection, Sequence
from time import monotonic

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.config import settings
from app.core.errors import envelope
from app.core.logging import request_id

logger = logging.getLogger(__name__)

WINDOW_SECONDS = 60


def client_ip(request: Request, trusted_proxies: Collection[str]) -> str:
    """Return the forwarded client address only when the peer proxy is trusted."""
    peer = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for", "")
    if trusted_proxies and peer in trusted_proxies and forwarded:
        candidate = forwarded.split(",", 1)[0].strip()
        if candidate:
            return candidate
    return peer


class ErrorBoundaryMiddleware(BaseHTTPMiddleware):
    """Return a safe JSON envelope for unexpected errors inside the CORS stack."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Convert unhandled exceptions into structured responses with full headers."""
        try:
            return await call_next(request)
        except Exception as exc:
            logger.exception(
                "Unhandled error request_id=%s type=%s", request_id.get(), type(exc).__name__
            )
            return JSONResponse(
                status_code=500,
                content=envelope("INTERNAL_ERROR", "An unexpected error occurred"),
            )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach conservative security headers to every response."""

    def content_security_policy(self, request: Request) -> str:
        """Return the content-security policy appropriate for docs or application routes."""
        if request.url.path in {"/docs", "/redoc"}:
            return (
                "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://cdn.jsdelivr.net; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
            )
        return (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'"
        )

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Call the next handler and add security headers to its response."""
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), interest-cohort=(), payment=(), usb=()"
        )
        response.headers["Content-Security-Policy"] = self.content_security_policy(request)
        return response


class SlidingWindowLimitMiddleware(BaseHTTPMiddleware):
    """Coarse per-IP limit applied before routing; slowapi adds stricter per-route limits."""

    def __init__(
        self,
        app: ASGIApp,
        limit: int = settings.rate_limit_per_minute,
        trusted_proxies: Sequence[str] | None = None,
        max_entries: int = 10000,
    ) -> None:
        """Configure the per-client sliding-window limit and trusted proxy set."""
        super().__init__(app)
        self.limit = limit
        self.trusted_proxies = frozenset(
            settings.trusted_proxy_ips if trusted_proxies is None else trusted_proxies
        )
        self.max_entries = max(1, max_entries)
        self._hits: OrderedDict[str, deque[float]] = OrderedDict()

    def client_key(self, request: Request) -> str:
        """Return the forwarded client address only when the peer proxy is trusted."""
        return client_ip(request, self.trusted_proxies)

    def _bucket(self, key: str) -> deque[float]:
        bucket = self._hits.get(key)
        if bucket is None:
            while len(self._hits) >= self.max_entries:
                self._hits.popitem(last=False)
            bucket = deque()
            self._hits[key] = bucket
        else:
            self._hits.move_to_end(key)
        return bucket

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Return a 429 envelope when the client exceeds the window, else call next."""
        now = monotonic()
        bucket = self._bucket(self.client_key(request))
        while bucket and now - bucket[0] > WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return JSONResponse(
                status_code=429,
                content=envelope("RATE_LIMITED", "Too many requests. Please try again shortly."),
                headers={"Retry-After": "60"},
            )
        bucket.append(now)
        return await call_next(request)
