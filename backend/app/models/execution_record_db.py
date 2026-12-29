"""SQLAlchemy database model for execution audit records."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Uuid
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.session import Base


class ExecutionRecordDB(Base):
    """SQLAlchemy ORM model for the 'execution_records' audit table.

    Persists a descriptive summary of each completed pipeline execution.
    Contains NO new analytical intelligence — all values copied from PipelineResult.
    """

    __tablename__ = "execution_records"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        nullable=False,
        doc="Primary key — ExecutionRecord.execution_id.",
    )
    site_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        doc="Monitoring site identifier.",
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        doc="UTC timestamp when pipeline execution began.",
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="UTC timestamp when pipeline execution completed.",
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        index=True,
        doc="ExecutionStatus value.",
    )
    input_observation_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Total observations submitted.",
    )
    valid_observation_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="VALID observations count.",
    )
    degraded_observation_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="DEGRADED observations count.",
    )
    invalid_observation_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="INVALID observations count.",
    )
    state: Mapped[str | None] = mapped_column(
        String(4),
        nullable=True,
        doc="Evaluated hazard state level (S0-S5).",
    )
    previous_state: Mapped[str | None] = mapped_column(
        String(4),
        nullable=True,
        doc="Previous hazard state level.",
    )
    state_changed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        doc="Whether state changed in this execution.",
    )
    alert_severity: Mapped[str | None] = mapped_column(
        String(16),
        nullable=True,
        doc="Alert severity level.",
    )
    alert_status: Mapped[str | None] = mapped_column(
        String(16),
        nullable=True,
        doc="Alert lifecycle status.",
    )
    anomaly_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Total ANOMALOUS observations.",
    )
    evidence_coverage: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        doc="Evidence coverage ratio [0.0, 1.0].",
    )
    rai_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Synthetic RAI score.",
    )
    rai_confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Synthetic RAI confidence.",
    )
    awe_status: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        doc="Synthetic AWE status.",
    )
    awe_estimated_minutes: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Synthetic AWE estimated minutes.",
    )
    explanation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        nullable=True,
        doc="Linked DecisionExplanation UUID.",
    )
    alert_event_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        nullable=True,
        doc="Linked AlertEvent UUID.",
    )
    learning_proposal_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Number of learning proposals generated.",
    )
    processing_duration_ms: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Processing duration in milliseconds.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp when this audit record was created.",
    )

    __table_args__ = (
        Index("ix_execution_records_site_started", "site_id", "started_at"),
        Index("ix_execution_records_status", "status"),
    )
