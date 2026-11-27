"""Uniform error envelope and exception handlers."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import request_id

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """An expected error that is safe to expose to clients."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def envelope(code: str, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "request_id": request_id.get()}}


def install_error_handlers(app: FastAPI) -> None:
    """Register handlers that never expose stack traces or connection strings."""

    @app.exception_handler(ApiError)
    async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope(exc.code, exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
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
        logger.exception(
            "Unhandled error request_id=%s type=%s", request_id.get(), type(exc).__name__
        )
        return JSONResponse(
            status_code=500,
            content=envelope("INTERNAL_ERROR", "An unexpected error occurred"),
        )
