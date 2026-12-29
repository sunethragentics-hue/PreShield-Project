"""PRE-SHIELD FastAPI Application Entrypoint.

Predictive Self-Learning Pre-Disaster State & Action-Window System.
"""

from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.v1.router import api_router
from backend.app.core.config import get_settings
from backend.app.core.errors import register_exception_handlers
from backend.app.core.logging import setup_logging

settings = get_settings()
logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for startup and shutdown routines."""
    logger.info(
        "PRE-SHIELD backend service starting up",
        extra={"version": settings.APP_VERSION, "environment": settings.ENVIRONMENT},
    )
    yield
    logger.info("PRE-SHIELD backend service shutting down")


def create_application() -> FastAPI:
    """Application factory for PRE-SHIELD FastAPI instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Predictive Self-Learning Pre-Disaster State & Action-Window System API.",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Enable CORS for frontend dashboard communication
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register centralized exception handlers
    register_exception_handlers(app)

    # Mount versioned API routes
    app.include_router(api_router, prefix=settings.API_V1_STR)

    # Root system status endpoint
    @app.get(
        "/",
        status_code=status.HTTP_200_OK,
        summary="System Root Status",
        description="Returns core system identification and operational status.",
        response_model=dict[str, Any],
        tags=["System"],
    )
    async def root() -> dict[str, str]:
        return {
            "system": settings.APP_NAME,
            "status": "running",
            "version": settings.APP_VERSION,
        }

    return app


app = create_application()
