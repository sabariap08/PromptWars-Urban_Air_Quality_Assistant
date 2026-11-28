"""Uniform error envelope and exception handlers."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import request_id

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """An expected error that is safe to expose to clients."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        """Store a client-safe status code, code, and message for an expected error."""
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def envelope(code: str, message: str) -> dict[str, object]:
    """Build the standard error envelope including the current request ID."""
    return {"error": {"code": code, "message": message, "request_id": request_id.get()}}


def install_error_handlers(app: FastAPI) -> None:
    """Register handlers that never expose stack traces or connection strings."""

    @app.exception_handler(ApiError)
    async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
        """Convert an ``ApiError`` into a safe JSON response with its status code."""
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope(exc.code, exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        """Convert validation failures into a 422 response with up to ten field details."""
        errors = [
            {"field": ".".join(str(part) for part in err["loc"][1:]), "message": err["msg"]}
            for err in exc.errors()
        ][:10]
        return JSONResponse(
            status_code=422,
            content={
                **envelope("VALIDATION_ERROR", "Request validation failed"),
                "details": errors,
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_handler(_: Request, exc: Exception) -> JSONResponse:
        """Log the exception with a request ID and return a generic 500 envelope."""
        logger.exception(
            "Unhandled error request_id=%s type=%s", request_id.get(), type(exc).__name__
        )
        return JSONResponse(
            status_code=500,
            content=envelope("INTERNAL_ERROR", "An unexpected error occurred"),
        )
