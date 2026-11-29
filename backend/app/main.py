"""Application factory and router registration only."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response

from app.api import air, community, health, households, indoor, locations, plan, profile
from app.api.deps import create_services
from app.core.config import Settings, _production_missing, settings
from app.core.errors import install_error_handlers
from app.core.http import (
    ErrorBoundaryMiddleware,
    SecurityHeadersMiddleware,
    SlidingWindowLimitMiddleware,
)
from app.core.logging import RequestIdMiddleware, configure_logging
from app.core.rate_limit import install_rate_limiting

MONGO_INDEX_ERROR = "MongoDB indexes could not be created"


def _validate_startup_config(config: Settings) -> None:
    """Reject production startup settings that omit required operator values."""
    if config.app_env != "production":
        return
    missing = _production_missing(config)
    if missing:
        raise RuntimeError("Production configuration requires: " + ", ".join(missing))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize services and MongoDB indexes, then close the HTTP client on shutdown.

    Raises:
        RuntimeError: If index creation fails in production.

    """
    config: Settings = app.state.config
    _validate_startup_config(config)
    services = create_services(config)
    if services.mongo_client is not None:
        try:
            await services.mongo_client.create_indexes()
        except Exception as exc:
            await services.mongo_client.close()
            await services.http_client.aclose()
            if config.app_env == "production":
                raise RuntimeError(MONGO_INDEX_ERROR) from exc
            app.state.startup_warning = "MongoDB unavailable; using in-memory demo repositories"
            services = create_services(
                Settings.model_construct(**{**config.__dict__, "mongodb_uri": None})
            )
    app.state.services = services
    try:
        yield
    finally:
        await services.http_client.aclose()
        if services.mongo_client is not None:
            await services.mongo_client.close()


def _register_meta_routes(app: FastAPI, docs_url: str | None) -> None:
    """Register the root redirect, favicon, and API base-path links."""
    landing_url = docs_url or "/api/v1"

    @app.get("/", include_in_schema=False)
    async def root() -> RedirectResponse:
        """Redirect the root path to the available API landing page."""
        return RedirectResponse(url=landing_url)

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> Response:
        """Return an empty response for favicon requests."""
        return Response(status_code=204)

    @app.get("/api/v1", include_in_schema=False)
    async def api_base() -> dict[str, str]:
        """Return links to docs and health endpoints at the API base path."""
        links = {
            "name": "Urban Air Quality Assistant API",
            "health": "/api/v1/health",
            "status": "/api/v1/status",
        }
        if docs_url:
            links["docs"] = docs_url
        return links


def _add_middleware(app: FastAPI, config: Settings) -> None:
    """Install error, CORS, security-header, rate-limit, and request-id middleware."""
    origins = config.origins
    app.add_middleware(ErrorBoundaryMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials="*" not in origins,
        allow_methods=["GET", "POST", "PUT", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        SlidingWindowLimitMiddleware,
        limit=config.rate_limit_per_minute,
        trusted_proxies=config.trusted_proxy_ips,
    )
    app.add_middleware(RequestIdMiddleware)


def _include_routers(app: FastAPI) -> None:
    """Register the v1 API routers in their documented order."""
    for router in (
        health.router,
        locations.router,
        air.router,
        households.router,
        profile.router,
        plan.router,
        indoor.router,
        community.router,
    ):
        app.include_router(router, prefix="/api/v1")


def create_app(config: Settings = settings) -> FastAPI:
    """Build the FastAPI app with middleware, error handlers, and v1 routers."""
    configure_logging()
    docs_url = None if config.app_env == "production" else "/docs"
    app = FastAPI(
        title="Urban Air Quality Assistant API",
        version="1.0.0",
        description="Household decision planning for winter smog and urban air pollution.",
        lifespan=lifespan,
        docs_url=docs_url,
        redoc_url=docs_url,
        openapi_url=None if docs_url is None else "/openapi.json",
    )
    app.state.config = config
    app.state.startup_warning = ""
    _register_meta_routes(app, docs_url)
    _add_middleware(app, config)
    install_rate_limiting(app)
    install_error_handlers(app)
    _include_routers(app)
    return app


app = create_app()
