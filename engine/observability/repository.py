"""In-memory trace repository for PRE-SHIELD Observability & Audit Foundation.

Phase 9: Pure in-memory storage for pipeline execution traces.
Maintains execution audit records without database writes or external dependencies.
"""

from uuid import UUID

from engine.observability.models import PipelineRunTrace


class InMemoryTraceRepository:
    """Thread-safe and pure in-memory repository for PipelineRunTrace instances.

    Stores audit traces indexed by run_id with zero database persistence
    and zero external network communication.
    """

    def __init__(self) -> None:
        """Initialize empty in-memory trace storage."""
        self._traces: dict[UUID, PipelineRunTrace] = {}

    def save_trace(self, trace: PipelineRunTrace) -> None:
        """Store or update a PipelineRunTrace.

        Args:
            trace: Immutable PipelineRunTrace instance to record.
        """
        self._traces[trace.run_id] = trace

    def get_trace(self, run_id: UUID) -> PipelineRunTrace | None:
        """Retrieve a PipelineRunTrace by its run_id.

        Args:
            run_id: Unique identifier of the pipeline run.

        Returns:
            Matching PipelineRunTrace if found, otherwise None.
        """
        return self._traces.get(run_id)

    def list_traces(self) -> list[PipelineRunTrace]:
        """Return all stored PipelineRunTrace records in insertion order.

        Returns:
            List of all PipelineRunTrace instances currently in memory.
        """
        return list(self._traces.values())

    def clear(self) -> None:
        """Remove all stored trace records from memory."""
        self._traces.clear()


# Shared in-process singleton instance for pipeline runs and API endpoints
default_trace_repository = InMemoryTraceRepository()
