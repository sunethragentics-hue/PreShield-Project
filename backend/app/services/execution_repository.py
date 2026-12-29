"""Data access repository for execution audit records."""

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.app.models.execution_record_db import ExecutionRecordDB
from engine.execution.models import ExecutionRecord, ExecutionStatus
from engine.state.models import StateLevel


class ExecutionRepository:
    """Repository for persisting and querying ExecutionRecord audit entries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def _to_db(self, record: ExecutionRecord) -> ExecutionRecordDB:
        """Convert ExecutionRecord Pydantic model to ORM row."""
        return ExecutionRecordDB(
            id=record.execution_id,
            site_id=record.site_id,
            started_at=record.started_at,
            completed_at=record.completed_at,
            status=record.status.value,
            input_observation_count=record.input_observation_count,
            valid_observation_count=record.valid_observation_count,
            degraded_observation_count=record.degraded_observation_count,
            invalid_observation_count=record.invalid_observation_count,
            state=record.state.value if record.state is not None else None,
            previous_state=record.previous_state.value if record.previous_state is not None else None,
            state_changed=record.state_changed,
            alert_severity=record.alert_severity,
            alert_status=record.alert_status,
            anomaly_count=record.anomaly_count,
            evidence_coverage=record.evidence_coverage,
            rai_score=record.rai_score,
            rai_confidence=record.rai_confidence,
            awe_status=record.awe_status,
            awe_estimated_minutes=record.awe_estimated_minutes,
            explanation_id=record.explanation_id,
            alert_event_id=record.alert_event_id,
            learning_proposal_count=record.learning_proposal_count,
            processing_duration_ms=record.processing_duration_ms,
            created_at=record.created_at,
        )

    def _from_db(self, row: ExecutionRecordDB) -> ExecutionRecord:
        """Convert ORM row to ExecutionRecord Pydantic model."""
        state = StateLevel(row.state) if row.state else None
        previous_state = StateLevel(row.previous_state) if row.previous_state else None
        return ExecutionRecord(
            execution_id=row.id,
            site_id=row.site_id,
            started_at=row.started_at,
            completed_at=row.completed_at,
            status=ExecutionStatus(row.status),
            input_observation_count=row.input_observation_count,
            valid_observation_count=row.valid_observation_count,
            degraded_observation_count=row.degraded_observation_count,
            invalid_observation_count=row.invalid_observation_count,
            state=state,
            previous_state=previous_state,
            state_changed=row.state_changed,
            alert_severity=row.alert_severity,
            alert_status=row.alert_status,
            anomaly_count=row.anomaly_count,
            evidence_coverage=row.evidence_coverage,
            rai_score=row.rai_score,
            rai_confidence=row.rai_confidence,
            awe_status=row.awe_status,
            awe_estimated_minutes=row.awe_estimated_minutes,
            explanation_id=row.explanation_id,
            alert_event_id=row.alert_event_id,
            learning_proposal_count=row.learning_proposal_count,
            processing_duration_ms=row.processing_duration_ms,
            created_at=row.created_at,
        )

    def create(self, record: ExecutionRecord) -> ExecutionRecord:
        """Persist an ExecutionRecord and return it unchanged.

        Args:
            record: ExecutionRecord to persist.

        Returns:
            The same ExecutionRecord (persisted).
        """
        row = self._to_db(record)
        self.session.add(row)
        self.session.flush()
        return record

    def get_by_id(self, execution_id: uuid.UUID) -> ExecutionRecord | None:
        """Retrieve an ExecutionRecord by its UUID.

        Args:
            execution_id: Execution UUID to look up.

        Returns:
            ExecutionRecord if found, None otherwise.
        """
        row = self.session.get(ExecutionRecordDB, execution_id)
        if row is None:
            return None
        return self._from_db(row)

    def get_by_site(
        self,
        site_id: str,
        limit: int = 50,
    ) -> list[ExecutionRecord]:
        """Retrieve execution records for a specific site, ordered newest-first.

        Args:
            site_id: Monitoring site code.
            limit: Maximum number of records to return.

        Returns:
            List of ExecutionRecords ordered by started_at descending.
        """
        rows = (
            self.session.query(ExecutionRecordDB)
            .filter(ExecutionRecordDB.site_id == site_id)
            .order_by(ExecutionRecordDB.started_at.desc())
            .limit(limit)
            .all()
        )
        return [self._from_db(row) for row in rows]

    def get_recent(self, limit: int = 50) -> list[ExecutionRecord]:
        """Retrieve the most recent execution records across all sites.

        Args:
            limit: Maximum number of records to return.

        Returns:
            List of ExecutionRecords ordered by started_at descending.
        """
        rows = (
            self.session.query(ExecutionRecordDB)
            .order_by(ExecutionRecordDB.started_at.desc())
            .limit(limit)
            .all()
        )
        return [self._from_db(row) for row in rows]
