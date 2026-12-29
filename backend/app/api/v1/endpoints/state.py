"""API endpoint for evaluating deterministic hazard state transitions."""

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from backend.app.core.errors import AppException
from engine.anomaly.models import AnomalyAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.state.engine import StateEngine
from engine.state.models import StateAssessment, StateLevel
from engine.state.transitions import StateTransitionError

router = APIRouter()


class StateEvaluateRequest(BaseModel):
    """Payload for requesting hazard state classification and transition validation."""

    evidence_snapshot: EvidenceSnapshot = Field(
        ...,
        description="Multi-sensor evidence snapshot synthesized across observation channels.",
    )
    anomaly_assessments: list[AnomalyAssessment] = Field(
        default_factory=list,
        description="Optional list of supporting anomaly assessments.",
    )
    previous_state: StateLevel | None = Field(
        default=None,
        description="Prior state level (S0-S5), or None for initial state classification.",
    )

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/evaluate",
    response_model=StateAssessment,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Hazard State Transition",
    description=(
        "Classifies a multi-sensor evidence snapshot into a candidate hazard state level (S0-S5) "
        "and validates state graph transition rules. "
        "This endpoint does NOT trigger alerts, send notifications, or predict disaster probabilities."
    ),
)
def evaluate_state_transition(request: StateEvaluateRequest) -> StateAssessment:
    """Evaluate hazard state level and validate transitions against state graph rules."""
    engine = StateEngine()
    try:
        return engine.evaluate(
            evidence_snapshot=request.evidence_snapshot,
            anomaly_assessments=request.anomaly_assessments,
            previous_state=request.previous_state,
        )
    except StateTransitionError as exc:
        raise AppException(
            message=str(exc),
            error_code="INVALID_STATE_TRANSITION",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc
