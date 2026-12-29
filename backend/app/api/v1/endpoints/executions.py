"""REST API endpoints for execution history and audit trail.

Phase 9: Read-only endpoints for querying historical pipeline execution records.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.services.execution_repository import ExecutionRepository
from engine.execution.schemas import ExecutionListResponse, ExecutionRecordResponse

router = APIRouter()


@router.get(
    "/{execution_id}",
    response_model=ExecutionRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Execution Record by ID",
    description=(
        "Retrieve a single pipeline execution audit record by its UUID. "
        "Returns 404 if the execution record is not found."
    ),
)
def get_execution(
    execution_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ExecutionRecordResponse:
    """Retrieve a pipeline execution audit record by its UUID."""
    repo = ExecutionRepository(session=db)
    record = repo.get_by_id(execution_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution record '{execution_id}' not found.",
        )
    return ExecutionRecordResponse.model_validate(record.model_dump())


@router.get(
    "/recent",
    response_model=ExecutionListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Recent Executions",
    description=(
        "Retrieve the most recent pipeline execution records across all sites, "
        "ordered newest-first."
    ),
)
def get_recent_executions(
    limit: int = Query(default=20, ge=1, le=200, description="Maximum number of records."),
    db: Session = Depends(get_db),
) -> ExecutionListResponse:
    """Retrieve the most recent pipeline executions across all sites."""
    repo = ExecutionRepository(session=db)
    records = repo.get_recent(limit=limit)
    return ExecutionListResponse(
        total=len(records),
        records=[ExecutionRecordResponse.model_validate(r.model_dump()) for r in records],
    )
