"""SQLAlchemy database model for baseline profiles."""

from datetime import datetime
import uuid
from sqlalchemy import DateTime, Float, Index, Integer, String, Uuid
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.database.session import Base


class BaselineProfileDB(Base):
    """SQLAlchemy ORM model representing persistent 'baseline_profiles' table.

    Stores descriptive historical statistical baseline profiles.
    Maintains strict separation from raw observation records.
    """

    __tablename__ = "baseline_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        nullable=False,
        doc="Primary key UUID for the baseline profile.",
    )
    site_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        doc="Geographic site identifier.",
    )
    parameter: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
        doc="Monitored hazard parameter (rainfall, water_level, soil_moisture).",
    )
    sample_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Number of valid observation samples included in the baseline calculation.",
    )
    mean: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Arithmetic mean value.",
    )
    standard_deviation: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Population standard deviation.",
    )
    minimum: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Minimum observed value in sample.",
    )
    maximum: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Maximum observed value in sample.",
    )
    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp of the earliest observation included in the baseline.",
    )
    end_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp of the latest observation included in the baseline.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp when the baseline profile was created.",
    )

    __table_args__ = (
        Index("ix_baseline_profiles_site_parameter", "site_id", "parameter"),
    )
