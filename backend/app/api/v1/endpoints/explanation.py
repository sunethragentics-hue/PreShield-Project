"""API endpoint for constructing synthetic prototype decision explanations and evidence traceability."""

from uuid import UUID
from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from engine.decision.models import AWEAssessment, RAIAssessment
from engine.explanation.builder import DecisionExplanationBuilder
from engine.explanation.models import DecisionExplanation
from engine.features.evidence import EvidenceSnapshot
from engine.state.models import StateAssessment

router = APIRouter()


class ExplanationBuildRequest(BaseModel):
    """Request payload for constructing a decision explanation."""

    state_assessment: StateAssessment = Field(
        ...,
        description="Hazard state assessment from Phase 4C StateEngine.",
    )
    evidence_snapshot: EvidenceSnapshot = Field(
        ...,
        description="Multi-sensor evidence snapshot from Phase 4B EvidenceAggregator.",
    )
    rai_assessment: RAIAssessment | None = Field(
        default=None,
        description="Optional evaluated synthetic prototype RAI assessment from Phase 4D.",
    )
    awe_assessment: AWEAssessment | None = Field(
        default=None,
        description="Optional evaluated synthetic prototype AWE assessment from Phase 4D.",
    )
    observation_ids: list[UUID] | None = Field(
        default=None,
        description="Optional list of canonical observation UUIDs contributing to the evaluation.",
    )

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/build",
    response_model=DecisionExplanation,
    status_code=status.HTTP_200_OK,
    summary="Build Decision Explanation & Traceability",
    description=(
        "Constructs a structured, human-readable and machine-readable explanation of "
        "pipeline decision outputs (state, evidence, trends, RAI, AWE) with observation traceability. "
        "Performs zero database writes and triggers zero external alerts."
    ),
)
def build_explanation(request: ExplanationBuildRequest) -> DecisionExplanation:
    """Build a deterministic DecisionExplanation record with zero database persistence."""
    builder = DecisionExplanationBuilder()
    return builder.build(
        state_assessment=request.state_assessment,
        evidence_snapshot=request.evidence_snapshot,
        rai_assessment=request.rai_assessment,
        awe_assessment=request.awe_assessment,
        observation_ids=request.observation_ids,
    )
