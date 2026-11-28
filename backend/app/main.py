"""Application factory and router registration only."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response

from app.api import air, community, health, households, indoor, locations, plan
from app.api.deps import create_services
from app.core.config import Settings, settings
from app.core.errors import install_error_handlers
from app.core.http import SecurityHeadersMiddleware, SlidingWindowLimitMiddleware
from app.core.logging import RequestIdMiddleware, configure_logging
from app.core.rate_limit import install_rate_limiting


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize services and MongoDB indexes, then close the HTTP client on shutdown.

    Raises:
        RuntimeError: If index creation fails in production.

    """
    config: Settings = app.state.config
    services = create_services(config)
    if services.mongo_client is not None:
        try:
            await services.mongo_client.create_indexes()
        except Exception as exc:
            if config.app_env == "production":
                raise RuntimeError("MongoDB indexes could not be created") from exc
            app.state.startup_warning = "MongoDB unavailable; using in-memory demo repositories"
            await services.http_client.aclose()
            services = create_services(
                Settings.model_construct(**{**config.__dict__, "mongodb_uri": None})
            )
    app.state.services = services
    try:
        yield
    finally:
        await services.http_client.aclose()


def create_app(config: Settings = settings) -> FastAPI:
    """Build the FastAPI app with middleware, error handlers, and v1 routers."""
    configure_logging()
    app = FastAPI(
        title="Urban Air Quality Assistant API",
        version="1.0.0",
        description="Household decision planning for winter smog and urban air pollution.",
        lifespan=lifespan,
    )
    app.state.config = config
    app.state.startup_warning = ""
    origins = config.origins

    @app.get("/", include_in_schema=False)
    async def root() -> RedirectResponse:
        """Redirect the root path to the interactive API documentation."""
        return RedirectResponse(url="/docs")

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> Response:
        """Return an empty response for favicon requests."""
        return Response(status_code=204)

    @app.get("/api/v1", include_in_schema=False)
    async def api_base() -> dict[str, str]:
        """Return links to docs and health endpoints at the API base path."""
        return {
            "name": "Urban Air Quality Assistant API",
            "docs": "/docs",
            "health": "/api/v1/health",
            "status": "/api/v1/status",
        }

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
    install_rate_limiting(app)
    install_error_handlers(app)
    for router in (
        health.router,
        locations.router,
        air.router,
        households.router,
        plan.router,
        indoor.router,
        community.router,
    ):
        app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
