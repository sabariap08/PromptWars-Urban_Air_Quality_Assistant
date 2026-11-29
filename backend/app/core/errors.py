"""Uniform error envelope and exception handlers."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import request_id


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


async def _api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    """Convert an ``ApiError`` into a safe JSON response with its status code."""
    return JSONResponse(
        status_code=exc.status_code,
        content=envelope(exc.code, exc.message),
    )


async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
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


def install_error_handlers(app: FastAPI) -> None:
    """Register expected-error handlers; the middleware owns generic 500 responses."""
    app.exception_handler(ApiError)(_api_error_handler)
    app.exception_handler(RequestValidationError)(_validation_handler)
