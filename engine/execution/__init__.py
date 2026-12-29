"""PRE-SHIELD Execution History & Audit package.

Phase 9: Records every pipeline execution and makes historical
results queryable through the REST API.

Architectural Rules:
- engine/execution/ is a pure analytical summary layer.
- Zero database, fastapi, sqlalchemy, requests, httpx, or simulator imports.
- All values sourced from existing PipelineResult outputs.
"""

from engine.execution.models import ExecutionRecord, ExecutionStatus
from engine.execution.recorder import ExecutionRecorder

__all__ = [
    "ExecutionRecord",
    "ExecutionRecorder",
    "ExecutionStatus",
]
