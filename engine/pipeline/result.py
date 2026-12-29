"""Re-export module for PRE-SHIELD pipeline result models.

All canonical pipeline result types are defined in engine.pipeline.models.
This module provides a stable import path under engine.pipeline.result
for callers that prefer that convention.
"""

from engine.pipeline.models import (
    PipelineInput,
    PipelineResult,
    PipelineStatus,
    ProcessingSummary,
)

__all__ = [
    "PipelineInput",
    "PipelineResult",
    "PipelineStatus",
    "ProcessingSummary",
]
