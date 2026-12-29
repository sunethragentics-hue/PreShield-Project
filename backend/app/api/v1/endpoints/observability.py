"""API endpoints for PRE-SHIELD pipeline execution observability and run traces.

Phase 9: Observability, Audit & Run Trace Foundation.
Provides read-only access to in-memory execution run traces and stage audit events.
Operates statelessly from memory with zero database writes and zero external calls.
"""

from uuid import UUID
from fastapi import APIRouter, HTTPException, status

from engine.observability.models import PipelineRunTrace
from engine.observability.repository import default_trace_repository

router = APIRouter()


@router.get(
    "/runs/{run_id}",
    response_model=PipelineRunTrace,
    status_code=status.HTTP_200_OK,
    summary="Get Pipeline Run Trace by ID",
    description=(
        "Retrieve the complete execution run trace and stage audit events "
        "for a specific pipeline execution run ID. Operates entirely in-memory "
        "with zero database queries or external network calls."
    ),
)
def get_run_trace(run_id: UUID) -> PipelineRunTrace:
    """Retrieve an execution trace by run_id or return 404 if not found."""
    trace = default_trace_repository.get_trace(run_id)
    if trace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pipeline run trace '{run_id}' not found.",
        )
    return trace


@router.get(
    "/runs",
    response_model=list[PipelineRunTrace],
    status_code=status.HTTP_200_OK,
    summary="List Pipeline Run Traces",
    description=(
        "Retrieve all available pipeline execution traces currently stored "
        "in the in-memory repository. Useful for debugging, audit, and inspectability."
    ),
)
def list_run_traces() -> list[PipelineRunTrace]:
    """Return all recorded pipeline run traces currently in memory."""
    return default_trace_repository.list_traces()
