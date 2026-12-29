"""Health check endpoint controller."""

from typing import Any
from fastapi import APIRouter, status

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Service Health Check",
    description="Returns the current operational health status of the PRE-SHIELD backend service.",
    response_model=dict[str, Any],
)
async def health_check() -> dict[str, str]:
    """Return health status."""
    return {
        "status": "healthy",
        "service": "pre-shield-backend",
    }
