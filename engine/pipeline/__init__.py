"""PRE-SHIELD Analytical Pipeline Orchestration package.

Coordinates the end-to-end analytical evaluation from Canonical Observations
through Quality, Baselines, Anomalies, Temporal Features, Evidence Aggregation,
State Transitions, RAI, AWE, Decision Explanation, Alert Orchestration, and
Controlled Learning Proposals into a single PipelineResult.

Phase 8 adds:
- AlertService integration (alert event generation after explanation).
- LearningService integration (baseline update proposals for eligible observations).
- ProcessingSummary for compact traceability.
- PipelineStatus.COMPLETE canonical success status (SUCCESS is a backward-compatible alias).
"""

from engine.pipeline.models import (
    PipelineInput,
    PipelineResult,
    PipelineStatus,
    ProcessingSummary,
)
from engine.pipeline.orchestrator import PREShieldPipeline

__all__ = [
    "PREShieldPipeline",
    "PipelineInput",
    "PipelineResult",
    "PipelineStatus",
    "ProcessingSummary",
]
