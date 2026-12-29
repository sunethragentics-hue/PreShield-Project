"""API endpoint for evaluating synthetic prototype RAI and AWE decisions."""

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from engine.decision.awe import AWEEstimator
from engine.decision.models import AWEAssessment, RAIAssessment
from engine.decision.rai import RAICalculator
from engine.features.evidence import EvidenceSnapshot
from engine.state.models import StateAssessment

router = APIRouter()


class DecisionEvaluateRequest(BaseModel):
    """Payload for evaluating RAI and AWE analytical decision indicators."""

    state_assessment: StateAssessment = Field(
        ...,
        description="Hazard state assessment from Phase 4C StateEngine.",
    )
    evidence: EvidenceSnapshot = Field(
        ...,
        description="Multi-sensor evidence snapshot from Phase 4B EvidenceAggregator.",
    )

    model_config = ConfigDict(extra="forbid")


class DecisionEvaluateResponse(BaseModel):
    """Response containing synthetic prototype RAI and AWE assessments."""

    rai: RAIAssessment = Field(
        ...,
        description="Evaluated synthetic Risk/Action Intelligence (RAI) assessment.",
    )
    awe: AWEAssessment = Field(
        ...,
        description="Evaluated synthetic Action Window Estimation (AWE) assessment.",
    )

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/evaluate",
    response_model=DecisionEvaluateResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Synthetic Decision Indicators (RAI & AWE)",
    description=(
        "Calculates synthetic prototype Risk/Action Intelligence (RAI) score and "
        "Action Window Estimation (AWE) duration from state and evidence contexts. "
        "This endpoint does NOT trigger real-world alerts, evacuation orders, or flood predictions."
    ),
)
def evaluate_decision(request: DecisionEvaluateRequest) -> DecisionEvaluateResponse:
    """Evaluate synthetic prototype RAI and AWE indicators with zero database persistence."""
    rai_calculator = RAICalculator()
    rai_assessment = rai_calculator.calculate(
        state_assessment=request.state_assessment,
        evidence=request.evidence,
    )

    awe_estimator = AWEEstimator()
    awe_assessment = awe_estimator.estimate(
        state_assessment=request.state_assessment,
        evidence=request.evidence,
        rai=rai_assessment,
    )

    return DecisionEvaluateResponse(
        rai=rai_assessment,
        awe=awe_assessment,
    )
