"""High-level service coordinating pure continuous learning operations.

Architectural Rules:
- Pure analytical service coordinating proposal, approval, and versioning.
- ZERO database dependencies, framework imports, or network calls.
"""

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment
from engine.baseline.models import BaselineProfile
from engine.learning.approval import BaselineApprovalPolicy
from engine.learning.models import (
    BaselineStatistics,
    BaselineUpdateProposal,
    BaselineVersion,
)
from engine.learning.proposal import BaselineProposalBuilder
from engine.learning.versioning import BaselineVersionManager


class LearningService:
    """Coordinates proposal generation, approval evaluation, and version creation."""

    def __init__(
        self,
        proposal_builder: BaselineProposalBuilder | None = None,
        approval_policy: BaselineApprovalPolicy | None = None,
        version_manager: BaselineVersionManager | None = None,
    ) -> None:
        """Initialize learning service with analytical subcomponents."""
        self.proposal_builder = proposal_builder or BaselineProposalBuilder()
        self.approval_policy = approval_policy or BaselineApprovalPolicy()
        self.version_manager = version_manager or BaselineVersionManager()

    def propose_update(
        self,
        existing_baseline: BaselineProfile | BaselineVersion | BaselineStatistics | None,
        observations: list[Observation],
        anomaly_assessments: list[AnomalyAssessment] | None,
        site_id: str,
        parameter: ParameterType,
    ) -> BaselineUpdateProposal:
        """Evaluate candidate observations and generate a baseline update proposal."""
        return self.proposal_builder.build(
            existing_baseline=existing_baseline,
            observations=observations,
            anomaly_assessments=anomaly_assessments,
            site_id=site_id,
            parameter=parameter,
        )

    def approve_update(
        self,
        proposal: BaselineUpdateProposal,
    ) -> BaselineUpdateProposal:
        """Validate and approve/reject a baseline update proposal."""
        return self.approval_policy.approve(proposal=proposal)

    def create_version(
        self,
        approved_proposal: BaselineUpdateProposal,
        parent_version: BaselineVersion | None = None,
    ) -> BaselineVersion:
        """Construct a new immutable BaselineVersion from an approved proposal."""
        return self.version_manager.create_version(
            approved_proposal=approved_proposal,
            parent_version=parent_version,
        )
