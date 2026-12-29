"""ExecutionRecorder: extracts ExecutionRecord from PipelineResult.

Architectural Rules:
- Translates existing PipelineResult data into structured ExecutionRecord objects.
- Performs ZERO new analytical calculations (no risk, anomaly score, RAI, AWE, state).
- Pure Python/Pydantic; zero database, framework, or network dependencies.
"""

from datetime import datetime, timezone

from engine.anomaly.models import AnomalyStatus
from engine.execution.models import ExecutionRecord, ExecutionStatus
from engine.pipeline.models import PipelineResult, PipelineStatus
from engine.quality.models import QualityStatus
from engine.state.models import StateLevel


class ExecutionRecorder:
    """Translates PipelineResult into an auditable ExecutionRecord.

    Prototype Disclaimer:
    Recorder produces software prototype audit records from synthetic analytical results.
    It does NOT perform any analytical computation; it only reads from existing results.
    """

    def record_result(
        self,
        result: PipelineResult,
        started_at: datetime,
    ) -> ExecutionRecord:
        """Construct an ExecutionRecord from a completed PipelineResult.

        Args:
            result: Completed PipelineResult from the orchestration pipeline.
            started_at: UTC timestamp when pipeline execution was initiated.

        Returns:
            Immutable ExecutionRecord summarizing the execution.
        """
        completed_at = result.completed_at

        # Duration from timestamps
        duration_ms: float | None = None
        try:
            duration_ms = (completed_at - started_at).total_seconds() * 1000.0
        except Exception:  # noqa: BLE001
            duration_ms = None

        # Map PipelineStatus -> ExecutionStatus
        status_map = {
            PipelineStatus.COMPLETE: ExecutionStatus.COMPLETED,
            PipelineStatus.PARTIAL: ExecutionStatus.PARTIAL,
            PipelineStatus.INSUFFICIENT_DATA: ExecutionStatus.PARTIAL,
            PipelineStatus.FAILED: ExecutionStatus.FAILED,
        }
        exec_status = status_map.get(result.status, ExecutionStatus.COMPLETED)

        # Count degraded and invalid observations from quality_assessments
        degraded_count = sum(
            1 for qa in result.quality_assessments
            if qa.status == QualityStatus.DEGRADED
        )
        invalid_count = sum(
            1 for qa in result.quality_assessments
            if qa.status == QualityStatus.INVALID
        )

        # Count anomalous assessments from existing anomaly_assessments
        anomaly_count = sum(
            1 for a in result.anomaly_assessments
            if a.status == AnomalyStatus.ANOMALOUS
        )

        # Extract state-related fields
        state: StateLevel | None = None
        previous_state: StateLevel | None = None
        state_changed = False
        if result.state_assessment is not None:
            state = result.state_assessment.state
            previous_state = result.state_assessment.previous_state
            state_changed = result.state_assessment.state_changed

        # Extract alert fields
        alert_severity: str | None = None
        alert_status: str | None = None
        alert_event_id = None
        if result.alert_event is not None:
            alert_severity = result.alert_event.severity.value
            alert_status = result.alert_event.status.value
            alert_event_id = result.alert_event.alert_id

        # Extract evidence coverage
        evidence_coverage = 0.0
        if result.evidence_snapshot is not None:
            evidence_coverage = result.evidence_snapshot.coverage_ratio

        # Extract RAI fields
        rai_score: float | None = None
        rai_confidence: float | None = None
        if result.rai_assessment is not None:
            rai_score = result.rai_assessment.rai_score
            rai_confidence = result.rai_assessment.confidence

        # Extract AWE fields
        awe_status: str | None = None
        awe_estimated_minutes: float | None = None
        if result.awe_assessment is not None:
            from enum import Enum
            raw_status = result.awe_assessment.status
            awe_status = raw_status.value if isinstance(raw_status, Enum) else str(raw_status)
            awe_estimated_minutes = result.awe_assessment.estimated_window_minutes

        # Extract explanation ID
        explanation_id = None
        if result.explanation is not None:
            explanation_id = result.explanation.explanation_id

        return ExecutionRecord(
            site_id=result.site_id,
            started_at=started_at,
            completed_at=completed_at,
            status=exec_status,
            input_observation_count=result.observation_count,
            valid_observation_count=result.valid_observation_count,
            degraded_observation_count=degraded_count,
            invalid_observation_count=invalid_count,
            state=state,
            previous_state=previous_state,
            state_changed=state_changed,
            alert_severity=alert_severity,
            alert_status=alert_status,
            anomaly_count=anomaly_count,
            evidence_coverage=evidence_coverage,
            rai_score=rai_score,
            rai_confidence=rai_confidence,
            awe_status=awe_status,
            awe_estimated_minutes=awe_estimated_minutes,
            explanation_id=explanation_id,
            alert_event_id=alert_event_id,
            learning_proposal_count=len(result.learning_proposals),
            processing_duration_ms=duration_ms,
        )

    def record_failure(
        self,
        site_id: str,
        started_at: datetime,
        error: str | None = None,
    ) -> ExecutionRecord:
        """Create a FAILED ExecutionRecord for a pipeline that could not complete.

        Args:
            site_id: Monitoring site identifier.
            started_at: UTC timestamp when execution was initiated.
            error: Optional error description.

        Returns:
            Immutable FAILED ExecutionRecord.
        """
        completed_at = datetime.now(timezone.utc)
        duration_ms = (completed_at - started_at).total_seconds() * 1000.0

        return ExecutionRecord(
            site_id=site_id,
            started_at=started_at,
            completed_at=completed_at,
            status=ExecutionStatus.FAILED,
            input_observation_count=0,
            valid_observation_count=0,
            degraded_observation_count=0,
            invalid_observation_count=0,
            state=None,
            previous_state=None,
            state_changed=False,
            alert_severity=None,
            alert_status=None,
            anomaly_count=0,
            evidence_coverage=0.0,
            rai_score=None,
            rai_confidence=None,
            awe_status=None,
            awe_estimated_minutes=None,
            explanation_id=None,
            alert_event_id=None,
            learning_proposal_count=0,
            processing_duration_ms=duration_ms,
        )
