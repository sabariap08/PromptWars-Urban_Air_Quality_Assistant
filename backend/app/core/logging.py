"""Request-scoped identifiers and conservative logging setup."""

from __future__ import annotations

import logging
import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

request_id: ContextVar[str] = ContextVar("request_id", default="none")


def configure_logging() -> None:
    """Configure INFO-level logging with timestamps and logger names."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a request ID to logs and responses without recording credentials."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Set a request ID for logging and response headers, clearing it afterward."""
        token = request_id.set(uuid.uuid4().hex[:12])
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id.get()
            return response
        finally:
            request_id.reset(token)
