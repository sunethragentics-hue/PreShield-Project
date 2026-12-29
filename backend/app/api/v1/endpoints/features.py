"""API endpoint for computing temporal features over observation windows."""

from datetime import datetime
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.baseline_repository import BaselineRepository
from backend.app.services.observation_repository import ObservationRepository
from engine.anomaly.detector import AnomalyDetector
from engine.baseline.models import BaselineProfile
from engine.features.models import TemporalFeature
from engine.features.temporal import TemporalFeatureBuilder

router = APIRouter()


class TemporalFeatureRequest(BaseModel):
    """Payload for requesting temporal feature calculation."""

    site_id: str = Field(..., min_length=1, description="Monitoring site code.")
    parameter: ParameterType = Field(..., description="Target hazard parameter type.")
    start_time: datetime = Field(..., description="UTC start timestamp of the temporal window.")
    end_time: datetime = Field(..., description="UTC end timestamp of the temporal window.")

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/temporal",
    response_model=TemporalFeature,
    status_code=status.HTTP_200_OK,
    summary="Compute Temporal Feature",
    description=(
        "Retrieves observations within the requested time window and computes descriptive "
        "temporal features (trend direction, rate of change, anomaly counts). "
        "Results are in-memory analytical metrics and are NOT persisted to the database."
    ),
)
def compute_temporal_feature(
    request: TemporalFeatureRequest,
    db: Session = Depends(get_db),
) -> TemporalFeature:
    """Compute temporal feature metrics for a site, parameter, and window."""
    obs_repo = ObservationRepository(db)
    records = obs_repo.get_by_time_range(
        site_id=request.site_id,
        start_time=request.start_time,
        end_time=request.end_time,
        parameter=request.parameter.value,
        limit=1000,
    )

    observations = [
        Observation(
            observation_id=rec.observation_id,
            timestamp=rec.timestamp,
            received_at=rec.received_at,
            site_id=rec.site_id,
            source_id=rec.source_id,
            sensor_id=rec.sensor_id,
            parameter=ParameterType(rec.parameter),
            value=rec.value,
            unit=rec.unit,
            quality_score=rec.quality_score,
            reliability_score=rec.reliability_score,
            latitude=rec.latitude,
            longitude=rec.longitude,
            metadata=rec.metadata_json or {},
        )
        for rec in records
    ]

    # Retrieve existing baseline profile if present to compute anomaly assessments
    baseline_repo = BaselineRepository(db)
    base_records = baseline_repo.get_by_site_and_parameter(
        site_id=request.site_id,
        parameter=request.parameter.value,
        limit=1,
    )

    assessments = None
    if base_records:
        base_db = base_records[0]
        baseline = BaselineProfile(
            profile_id=base_db.id,
            site_id=base_db.site_id,
            parameter=ParameterType(base_db.parameter),
            sample_count=base_db.sample_count,
            mean=base_db.mean,
            standard_deviation=base_db.standard_deviation,
            minimum=base_db.minimum,
            maximum=base_db.maximum,
            start_time=base_db.start_time,
            end_time=base_db.end_time,
            created_at=base_db.created_at,
        )
        detector = AnomalyDetector()
        assessments = [detector.detect(obs, baseline) for obs in observations]

    builder = TemporalFeatureBuilder()
    return builder.build(
        observations=observations,
        anomaly_assessments=assessments,
        site_id=request.site_id,
        parameter=request.parameter,
        start_time=request.start_time,
        end_time=request.end_time,
    )
