"""API endpoints for adaptive baseline learning, proposal evaluation, and versioning."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.baseline_version_repository import BaselineVersionRepository
from engine.anomaly.models import AnomalyAssessment
from engine.baseline.models import BaselineProfile
from engine.learning.models import (
    BaselineStatistics,
    BaselineUpdateProposal,
    BaselineVersion,
    LearningDecision,
)
from engine.learning.service import LearningService

router = APIRouter()


class LearningEvaluateRequest(BaseModel):
    """Request payload for evaluating an observation's baseline learning eligibility."""

    observation: Observation = Field(
        ...,
        description="Candidate canonical observation to evaluate.",
    )
    anomaly_assessment: AnomalyAssessment | None = Field(
        default=None,
        description="Optional evaluated anomaly assessment for the observation.",
    )
    expected_site_id: str | None = Field(
        default=None,
        description="Optional expected site identifier.",
    )
    expected_parameter: ParameterType | None = Field(
        default=None,
        description="Optional expected hazard parameter.",
    )

    model_config = ConfigDict(extra="forbid")


class LearningProposalRequest(BaseModel):
    """Request payload for formulating a baseline update proposal."""

    existing_baseline: BaselineStatistics | BaselineVersion | BaselineProfile | None = Field(
        default=None,
        description="Current baseline state (Statistics, Version, or Profile), or None.",
    )
    observations: list[Observation] = Field(
        ...,
        description="List of candidate observations to incorporate.",
    )
    anomaly_assessments: list[AnomalyAssessment] | None = Field(
        default=None,
        description="Optional anomaly assessments for candidate observations.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Target monitoring site code.",
    )
    parameter: ParameterType = Field(
        ...,
        description="Target hazard parameter.",
    )

    model_config = ConfigDict(extra="forbid")


class BaselineApprovalRequest(BaseModel):
    """Request payload for approving or rejecting a baseline update proposal."""

    proposal: BaselineUpdateProposal = Field(
        ...,
        description="Baseline update proposal to validate.",
    )

    model_config = ConfigDict(extra="forbid")


class BaselineVersionRequest(BaseModel):
    """Request payload for committing an approved proposal to a versioned baseline."""

    approved_proposal: BaselineUpdateProposal = Field(
        ...,
        description="Approved baseline update proposal.",
    )
    parent_version: BaselineVersion | None = Field(
        default=None,
        description="Optional parent baseline version for lineage chaining.",
    )

    model_config = ConfigDict(extra="forbid")


@router.post(
    "/evaluate",
    response_model=LearningDecision,
    status_code=status.HTTP_200_OK,
    summary="Evaluate Learning Eligibility",
    description="Tests an observation against strict baseline learning eligibility gates (quality, anomaly, site, parameter).",
)
def evaluate_learning(request: LearningEvaluateRequest) -> LearningDecision:
    """Evaluate learning eligibility with zero database persistence."""
    service = LearningService()
    decision = service.proposal_builder.evaluator.evaluate(
        observation=request.observation,
        anomaly_assessment=request.anomaly_assessment,
        expected_site_id=request.expected_site_id,
        expected_parameter=request.expected_parameter,
    )
    return decision


@router.post(
    "/propose",
    response_model=BaselineUpdateProposal,
    status_code=status.HTTP_200_OK,
    summary="Propose Baseline Update",
    description="Evaluates a candidate batch of observations and generates an auditable BaselineUpdateProposal.",
)
def propose_baseline(request: LearningProposalRequest) -> BaselineUpdateProposal:
    """Formulate a baseline update proposal with zero database persistence."""
    service = LearningService()
    return service.propose_update(
        existing_baseline=request.existing_baseline,
        observations=request.observations,
        anomaly_assessments=request.anomaly_assessments,
        site_id=request.site_id,
        parameter=request.parameter,
    )


@router.post(
    "/approve",
    response_model=BaselineUpdateProposal,
    status_code=status.HTTP_200_OK,
    summary="Approve Baseline Proposal",
    description="Validates a BaselineUpdateProposal against deterministic software approval rules.",
)
def approve_baseline(request: BaselineApprovalRequest) -> BaselineUpdateProposal:
    """Validate a baseline update proposal without database persistence."""
    service = LearningService()
    return service.approve_update(proposal=request.proposal)


@router.post(
    "/version",
    response_model=BaselineVersion,
    status_code=status.HTTP_200_OK,
    summary="Create & Persist Baseline Version",
    description="Constructs a BaselineVersion from an approved proposal and commits it to the database.",
)
def create_baseline_version(
    request: BaselineVersionRequest,
    db: Session = Depends(get_db),
) -> BaselineVersion:
    """Create and persist an auditable baseline version."""
    service = LearningService()
    version = service.create_version(
        approved_proposal=request.approved_proposal,
        parent_version=request.parent_version,
    )
    repo = BaselineVersionRepository(db=db)
    repo.create(version)
    return version
