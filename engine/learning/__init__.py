"""PRE-SHIELD Continuous Adaptive Learning and Baseline Versioning Module.

Provides eligibility gating, exact incremental population statistics, proposal assembly,
approval policy enforcement, and provenance lineage tracking.
"""

from engine.learning.approval import BaselineApprovalPolicy
from engine.learning.eligibility import LearningEligibilityEvaluator
from engine.learning.incremental import IncrementalBaselineCalculator
from engine.learning.models import (
    BaselineStatistics,
    BaselineUpdateProposal,
    BaselineVersion,
    LearningDecision,
    LearningEligibility,
)
from engine.learning.proposal import BaselineProposalBuilder
from engine.learning.service import LearningService
from engine.learning.versioning import BaselineVersionManager

__all__ = [
    "LearningEligibility",
    "LearningDecision",
    "BaselineStatistics",
    "BaselineUpdateProposal",
    "BaselineVersion",
    "LearningEligibilityEvaluator",
    "IncrementalBaselineCalculator",
    "BaselineProposalBuilder",
    "BaselineApprovalPolicy",
    "BaselineVersionManager",
    "LearningService",
]
