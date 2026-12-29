"""Canonical Observation ingestion endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.models.observation import (
    Observation,
    ObservationBatchCreateResponse,
    ObservationBatchRequest,
    ObservationCreateResponse,
)
from backend.app.services.observation_service import ObservationService

router = APIRouter(tags=["Observations"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ObservationCreateResponse,
    summary="Ingest Single Canonical Observation",
    description=(
        "Ingests and persists a single validated canonical observation. "
        "Rejects duplicates with HTTP 409 Conflict."
    ),
    responses={
        201: {"description": "Observation successfully validated and persisted."},
        400: {"description": "Invalid observation structure or values."},
        409: {"description": "Observation with identical observation_id already exists."},
        422: {"description": "Unprocessable entity - schema or type constraint validation failed."},
        503: {"description": "Database connectivity failure."},
    },
)
def ingest_observation(
    observation: Observation,
    db: Session = Depends(get_db),
) -> ObservationCreateResponse:
    """Ingest a single canonical observation record."""
    service = ObservationService(db)
    return service.ingest_single(observation)


@router.post(
    "/batch",
    status_code=status.HTTP_201_CREATED,
    response_model=ObservationBatchCreateResponse,
    summary="Ingest Batch of Canonical Observations",
    description=(
        "Ingests and persists a batch of validated canonical observations in a single transactional operation. "
        "Rejects duplicates with HTTP 409 Conflict."
    ),
    responses={
        201: {"description": "Batch of observations successfully validated and persisted."},
        400: {"description": "Empty batch or malformed payload."},
        409: {"description": "One or more observation_ids conflict with existing records or batch duplicates."},
        422: {"description": "Validation error within one or more observation elements."},
        503: {"description": "Database connectivity failure."},
    },
)
def ingest_observation_batch(
    batch_request: ObservationBatchRequest,
    db: Session = Depends(get_db),
) -> ObservationBatchCreateResponse:
    """Ingest a batch of canonical observation records."""
    service = ObservationService(db)
    return service.ingest_batch(batch_request)


@router.get(
    "",
    response_model=list[Observation],
    status_code=status.HTTP_200_OK,
    summary="List Canonical Observations",
    description="Retrieve recent canonical observation records from persistence.",
)
def list_observations(
    site_id: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
) -> list[Observation]:
    """Retrieve recent canonical observations with optional site filter."""
    from backend.app.models.observation import ParameterType
    from backend.app.services.observation_repository import ObservationRepository

    repo = ObservationRepository(db)
    if site_id:
        records = repo.get_by_site_id(site_id=site_id, limit=limit)
    else:
        records = repo.get_by_time_range(limit=limit)

    return [
        Observation(
            observation_id=r.observation_id,
            timestamp=r.timestamp,
            received_at=r.received_at,
            site_id=r.site_id,
            source_id=r.source_id,
            sensor_id=r.sensor_id,
            parameter=ParameterType(r.parameter),
            value=r.value,
            unit=r.unit,
            quality_score=r.quality_score,
            reliability_score=r.reliability_score,
            latitude=r.latitude,
            longitude=r.longitude,
            metadata=r.metadata_json or {},
        )
        for r in records
    ]
