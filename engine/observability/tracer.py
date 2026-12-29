"""Trace builder and lifecycle coordinator for PRE-SHIELD observability.

Phase 9: Implements PipelineTracer for tracking stage execution, calculating
durations, capturing diagnostic errors, and producing immutable PipelineRunTrace records.

Data Hygiene:
Strictly sanitizes metadata and diagnostic messages to prevent credential,
token, secret, or database connection string exposure.
"""

from datetime import datetime, timezone
import re
from uuid import UUID, uuid4

from engine.observability.models import AuditEvent, AuditStatus, PipelineRunTrace, PipelineStage
from engine.observability.repository import InMemoryTraceRepository, default_trace_repository

# Sensitive key keywords (case-insensitive substring matches)
_SENSITIVE_KEY_PATTERNS = (
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "auth",
    "bearer",
    "api_key",
    "apikey",
    "cookie",
    "session",
    "database_url",
    "db_url",
    "conn_str",
    "connection_string",
    "private_key",
    "credential",
)

# Sensitive value regex patterns to redact
_SENSITIVE_VALUE_REGEXES = [
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]+", re.IGNORECASE),
    re.compile(r"(?i)(postgresql|postgres|mysql|sqlite|oracle|mssql|mongodb)(\+[^:]+)?:\/\/[^\s]+", re.IGNORECASE),
    re.compile(r"(?i)(password|secret|token|api_key|key)\s*[:=]\s*['\"]?[^\s'\"]+", re.IGNORECASE),
]


def sanitize_text(text: str | None) -> str | None:
    """Scrub sensitive patterns such as tokens, passwords, and URLs from text.

    Args:
        text: Raw text string or None.

    Returns:
        Cleaned text string with sensitive patterns replaced by [REDACTED], or None.
    """
    if text is None:
        return None
    cleaned = text
    for pattern in _SENSITIVE_VALUE_REGEXES:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


def sanitize_metadata(metadata: dict[str, str] | None) -> dict[str, str]:
    """Sanitize metadata dictionary to enforce strict audit data hygiene.

    Excludes or redacts keys containing sensitive keywords (password, token,
    secret, db_url, auth, etc.) and scrubs sensitive patterns from values.

    Args:
        metadata: Raw dictionary of metadata strings or None.

    Returns:
        Cleaned dictionary free of sensitive credentials.
    """
    if not metadata:
        return {}

    cleaned: dict[str, str] = {}
    for k, v in metadata.items():
        if not isinstance(k, str) or not isinstance(v, str):
            continue
        lower_k = k.lower()
        if any(pat in lower_k for pat in _SENSITIVE_KEY_PATTERNS):
            cleaned[k] = "[REDACTED]"
        else:
            cleaned[k] = sanitize_text(v) or ""
    return cleaned


class PipelineTracer:
    """Pure analytical tracer for PRE-SHIELD pipeline execution runs.

    Coordinates run lifecycle, stage transitions, timestamp calculations,
    error containment, and produces immutable PipelineRunTrace records.
    """

    def __init__(self, repository: InMemoryTraceRepository | None = None) -> None:
        """Initialize tracer with an optional in-memory repository.

        Args:
            repository: In-memory trace repository. Defaults to shared singleton.
        """
        self.repository = repository or default_trace_repository
        self._active_runs: dict[UUID, dict] = {}

    def start_run(self, site_id: str, disaster_type: str = "FLOOD") -> UUID:
        """Begin a new pipeline execution run.

        Args:
            site_id: Monitored site identifier.
            disaster_type: Hazard disaster type (FLOOD, LANDSLIDE, EARTHQUAKE).

        Returns:
            Unique run_id (UUID) assigned to this execution.
        """
        run_id = uuid4()
        now = datetime.now(timezone.utc)
        self._active_runs[run_id] = {
            "site_id": site_id,
            "disaster_type": disaster_type,
            "started_at": now,
            "events": [],
            "active_stages": {},
        }
        return run_id

    def start_stage(
        self,
        run_id: UUID,
        stage: PipelineStage,
        input_count: int | None = None,
        message: str | None = None,
    ) -> UUID:
        """Mark the beginning of a specific pipeline stage.

        Args:
            run_id: Correlation run identifier.
            stage: Topological PipelineStage.
            input_count: Optional count of input items.
            message: Optional status or diagnostic note.

        Returns:
            Unique event_id (UUID) representing this stage event.
        """
        event_id = uuid4()
        now = datetime.now(timezone.utc)
        run_state = self._active_runs.get(run_id)
        if run_state is not None:
            run_state["active_stages"][event_id] = {
                "stage": stage,
                "started_at": now,
                "input_count": input_count,
                "message": sanitize_text(message),
            }
        return event_id

    def complete_stage(
        self,
        run_id: UUID,
        event_id: UUID,
        output_count: int | None = None,
        message: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> AuditEvent:
        """Record the successful completion of an active stage.

        Args:
            run_id: Correlation run identifier.
            event_id: Stage event identifier returned by start_stage.
            output_count: Optional count of produced items.
            message: Optional completion summary note.
            metadata: Optional safe contextual key-values.

        Returns:
            Immutable AuditEvent record with AuditStatus.COMPLETED.
        """
        now = datetime.now(timezone.utc)
        run_state = self._active_runs.get(run_id)
        stage_info = run_state["active_stages"].pop(event_id, None) if run_state else None

        stage = stage_info["stage"] if stage_info else PipelineStage.OUTPUT
        started_at = stage_info["started_at"] if stage_info else now
        input_count = stage_info["input_count"] if stage_info else None
        initial_msg = stage_info.get("message") if stage_info else None

        duration_ms = max(0.0, (now - started_at).total_seconds() * 1000.0)

        clean_metadata = sanitize_metadata(metadata)
        clean_msg = sanitize_text(message) or initial_msg

        dt = run_state.get("disaster_type", "FLOOD") if run_state else "FLOOD"
        event = AuditEvent(
            event_id=event_id,
            run_id=run_id,
            disaster_type=dt,
            stage=stage,
            status=AuditStatus.COMPLETED,
            started_at=started_at,
            completed_at=now,
            duration_ms=duration_ms,
            message=clean_msg,
            input_count=input_count,
            output_count=output_count,
            error_type=None,
            error_message=None,
            metadata=clean_metadata,
            created_at=now,
        )
        if run_state is not None:
            run_state["events"].append(event)
        return event

    def fail_stage(
        self,
        run_id: UUID,
        event_id: UUID,
        error_type: str,
        error_message: str,
    ) -> AuditEvent:
        """Record the failure of an active stage.

        Args:
            run_id: Correlation run identifier.
            event_id: Stage event identifier returned by start_stage.
            error_type: Exception or error class identifier.
            error_message: Error description (will be sanitized for credentials).

        Returns:
            Immutable AuditEvent record with AuditStatus.FAILED.
        """
        now = datetime.now(timezone.utc)
        run_state = self._active_runs.get(run_id)
        stage_info = run_state["active_stages"].pop(event_id, None) if run_state else None

        stage = stage_info["stage"] if stage_info else PipelineStage.OUTPUT
        started_at = stage_info["started_at"] if stage_info else now
        input_count = stage_info["input_count"] if stage_info else None
        initial_msg = stage_info.get("message") if stage_info else None

        duration_ms = max(0.0, (now - started_at).total_seconds() * 1000.0)
        safe_error_msg = sanitize_text(error_message)

        dt = run_state.get("disaster_type", "FLOOD") if run_state else "FLOOD"
        event = AuditEvent(
            event_id=event_id,
            run_id=run_id,
            disaster_type=dt,
            stage=stage,
            status=AuditStatus.FAILED,
            started_at=started_at,
            completed_at=now,
            duration_ms=duration_ms,
            message=initial_msg,
            input_count=input_count,
            output_count=None,
            error_type=sanitize_text(error_type),
            error_message=safe_error_msg,
            metadata={},
            created_at=now,
        )
        if run_state is not None:
            run_state["events"].append(event)
        return event

    def skip_stage(
        self,
        run_id: UUID,
        event_id: UUID,
        message: str,
    ) -> AuditEvent:
        """Record an intentionally bypassed or skipped stage.

        Args:
            run_id: Correlation run identifier.
            event_id: Stage event identifier returned by start_stage.
            message: Explicit reason why the stage was bypassed.

        Returns:
            Immutable AuditEvent record with AuditStatus.SKIPPED.
        """
        now = datetime.now(timezone.utc)
        run_state = self._active_runs.get(run_id)
        stage_info = run_state["active_stages"].pop(event_id, None) if run_state else None

        stage = stage_info["stage"] if stage_info else PipelineStage.OUTPUT
        started_at = stage_info["started_at"] if stage_info else now
        input_count = stage_info["input_count"] if stage_info else None

        duration_ms = max(0.0, (now - started_at).total_seconds() * 1000.0)
        clean_msg = sanitize_text(message)

        dt = run_state.get("disaster_type", "FLOOD") if run_state else "FLOOD"
        event = AuditEvent(
            event_id=event_id,
            run_id=run_id,
            disaster_type=dt,
            stage=stage,
            status=AuditStatus.SKIPPED,
            started_at=started_at,
            completed_at=now,
            duration_ms=duration_ms,
            message=clean_msg,
            input_count=input_count,
            output_count=None,
            error_type=None,
            error_message=None,
            metadata={},
            created_at=now,
        )
        if run_state is not None:
            run_state["events"].append(event)
        return event

    def finish_run(
        self,
        run_id: UUID,
        status: AuditStatus = AuditStatus.COMPLETED,
    ) -> PipelineRunTrace:
        """Finalize a pipeline run and compile the aggregate PipelineRunTrace.

        Args:
            run_id: Correlation run identifier.
            status: Intended status. If any stage failed, automatically FAILED.

        Returns:
            Immutable PipelineRunTrace containing all stage events and metrics.
        """
        now = datetime.now(timezone.utc)
        run_state = self._active_runs.pop(run_id, None)
        if run_state is None:
            # Fallback if run was not found or already finished
            trace = PipelineRunTrace(
                run_id=run_id,
                site_id="UNKNOWN",
                started_at=now,
                completed_at=now,
                status=status,
                stage_events=[],
                completed_stage_count=0,
                failed_stage_count=0,
                skipped_stage_count=0,
                total_stage_count=0,
                duration_ms=0.0,
                error_count=0,
                created_at=now,
            )
            self.repository.save_trace(trace)
            return trace

        events: list[AuditEvent] = run_state["events"]
        started_at = run_state["started_at"]
        duration_ms = max(0.0, (now - started_at).total_seconds() * 1000.0)

        completed_count = sum(1 for e in events if e.status == AuditStatus.COMPLETED)
        failed_count = sum(1 for e in events if e.status == AuditStatus.FAILED)
        skipped_count = sum(1 for e in events if e.status == AuditStatus.SKIPPED)
        total_count = len(events)
        error_count = failed_count + sum(1 for e in events if e.error_message is not None and e.status != AuditStatus.FAILED)

        # Failure precedence: if any stage failed, overall run status is FAILED
        final_status = AuditStatus.FAILED if failed_count > 0 else status

        dt = run_state.get("disaster_type", "FLOOD")
        trace = PipelineRunTrace(
            run_id=run_id,
            site_id=run_state["site_id"],
            disaster_type=dt,
            started_at=started_at,
            completed_at=now,
            status=final_status,
            stage_events=events,
            completed_stage_count=completed_count,
            failed_stage_count=failed_count,
            skipped_stage_count=skipped_count,
            total_stage_count=total_count,
            duration_ms=duration_ms,
            error_count=error_count,
            created_at=now,
        )
        self.repository.save_trace(trace)
        return trace

    def get_trace(self, run_id: UUID) -> PipelineRunTrace | None:
        """Retrieve a stored PipelineRunTrace from repository.

        Args:
            run_id: Unique pipeline run identifier.

        Returns:
            PipelineRunTrace instance if found, else None.
        """
        return self.repository.get_trace(run_id)
