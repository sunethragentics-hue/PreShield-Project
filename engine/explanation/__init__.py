"""Decision explanation and evidence traceability package.

Provides pure analytical explanation models and builders that summarize
pipeline results and preserve evidence traceability without modifying
underlying decision contracts.
"""

from engine.explanation.builder import DecisionExplanationBuilder
from engine.explanation.models import (
    DecisionExplanation,
    EvidenceTrace,
    ExplanationFactor,
    StateType,
)

__all__ = [
    "DecisionExplanation",
    "DecisionExplanationBuilder",
    "EvidenceTrace",
    "ExplanationFactor",
    "StateType",
]
