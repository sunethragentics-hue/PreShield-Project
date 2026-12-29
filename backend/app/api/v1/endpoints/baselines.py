"""API endpoint for triggering historical baseline profile calculation."""

from datetime import datetime
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from backend.app.core.errors import AppException
from backend.app.database.session import get_db
from engine.baseline.models import BaselineProfile, InsufficientDataError
from engine.baseline.service import BaselineService

router = APIRouter()


class BaselineBuildRequest(BaseModel):
    """Payload for constructing historical baseline profiles."""

    site_id: str = Field(..., min_length=1, description="Target monitoring site code.")
    start_time: datetime | None = Field(
        default=None,
        description="Optional UTC start timestamp for historical observation window.",
    )
    end_time: datetime | None = Field(
        default=None,
        description="Optional UTC end timestamp for historical observation window.",
    )

    model_config = ConfigDict(extra="forbid")


class BaselineBuildResponse(BaseModel):
    """Response payload returning constructed baseline profiles."""

    site_id: str
    count: int
    profiles: list[BaselineProfile]

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/build",
    response_model=BaselineBuildResponse,
    status_code=status.HTTP_200_OK,
    summary="Build Baseline Profiles",
    description="Constructs descriptive statistical baseline profiles for valid observations at a site.",
)
def build_baseline_profiles(
    request: BaselineBuildRequest,
    db: Session = Depends(get_db),
) -> BaselineBuildResponse:
    """Build and persist baseline profiles for valid observations at the requested site."""
    service = BaselineService(db)
    try:
        profiles = service.compute_and_persist_baseline(
            site_id=request.site_id,
            start_time=request.start_time,
            end_time=request.end_time,
            persist=True,
        )
        return BaselineBuildResponse(
            site_id=request.site_id,
            count=len(profiles),
            profiles=profiles,
        )
    except InsufficientDataError as exc:
        raise AppException(
            message=str(exc),
            error_code="INSUFFICIENT_DATA",
            status_code=status.HTTP_404_NOT_FOUND,
        ) from exc
