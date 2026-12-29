"""API endpoint for evaluating statistical observation anomalies against baselines."""

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict
from backend.app.models.observation import Observation
from engine.anomaly.detector import AnomalyDetector
from engine.anomaly.models import AnomalyAssessment
from engine.baseline.models import BaselineProfile

router = APIRouter()


class AnomalyEvaluateRequest(BaseModel):
    """Payload for evaluating an observation against a baseline profile."""

    observation: Observation
    baseline: BaselineProfile

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/evaluate",
    response_model=AnomalyAssessment,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Anomaly Deviation",
    description=(
        "Evaluates a single canonical observation against a historical baseline profile "
        "and calculates statistical deviation (z-score) using synthetic prototype thresholds. "
        "This endpoint does NOT forecast disaster states or calculate flood risk."
    ),
)
def evaluate_anomaly(request: AnomalyEvaluateRequest) -> AnomalyAssessment:
    """Evaluate statistical deviation of an observation from an established baseline."""
    detector = AnomalyDetector()
    return detector.detect(request.observation, request.baseline)
