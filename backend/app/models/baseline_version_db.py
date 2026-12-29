"""SQLAlchemy database model for baseline versions table."""

from datetime import datetime
import uuid
from sqlalchemy import DateTime, Float, Index, Integer, JSON, String, Uuid
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.session import Base


class BaselineVersionDB(Base):
    """SQLAlchemy ORM model representing persistent 'baseline_versions' table.

    Maintains an auditable, versioned history of adaptive baseline iterations.
    Coexists with baseline_profiles without modifying Phase 4A functionality.
    """

    __tablename__ = "baseline_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        nullable=False,
        doc="Primary key UUID for the baseline version.",
    )
    site_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        doc="Geographic monitoring site identifier.",
    )
    parameter: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
        doc="Monitored hazard parameter (rainfall, water_level, soil_moisture).",
    )
    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Sequential version number for this (site_id, parameter).",
    )
    sample_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Number of valid, normal observation samples included in this baseline version.",
    )
    mean: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Population arithmetic mean value.",
    )
    standard_deviation: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Population standard deviation.",
    )
    minimum: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Minimum observed value in the baseline sample distribution.",
    )
    maximum: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Maximum observed value in the baseline sample distribution.",
    )
    source_observation_ids: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        doc="List of observation UUID strings that contributed to this baseline version.",
    )
    parent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        nullable=True,
        index=True,
        doc="Reference to parent baseline version ID, or None for initial version (v1).",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp when this baseline version was registered.",
    )

    __table_args__ = (
        Index("ix_baseline_versions_site_parameter", "site_id", "parameter"),
    )
