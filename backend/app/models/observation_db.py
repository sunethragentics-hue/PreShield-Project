"""SQLAlchemy database model for canonical observations."""

from datetime import datetime
from typing import Any
import uuid
from sqlalchemy import DateTime, Float, Index, JSON, String, Uuid
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.database.session import Base


class ObservationDB(Base):
    """SQLAlchemy ORM model representing the persistent 'observations' table.

    Stores canonical observation records ingested from virtual simulators or
    physical IoT telemetry adapters.

    Database Indexes:
    - ix_observations_observation_id (PK): Fast single observation lookups and deduplication.
    - ix_observations_site_id: Fast filtering by monitoring site / basin.
    - ix_observations_timestamp: Temporal sorting and time-window queries.
    - ix_observations_site_timestamp: Primary query pattern for site-level sliding action windows.
    - ix_observations_sensor_id: Filtering by individual physical/virtual sensor channel.
    - ix_observations_parameter: Filtering by hazard variable (rainfall, water_level, soil_moisture).
    """

    __tablename__ = "observations"

    observation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True).with_variant(postgresql.UUID(as_uuid=True), "postgresql"),
        primary_key=True,
        index=True,
        nullable=False,
        doc="Globally unique UUID for the observation.",
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        doc="UTC timestamp when the physical or virtual observation occurred.",
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp when the observation was ingested into PRE-SHIELD.",
    )
    site_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        doc="Geographic or logical monitoring site identifier.",
    )
    source_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        doc="Ingestion source/adapter identifier (provenance).",
    )
    sensor_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
        doc="Specific sensor hardware or virtual channel identifier.",
    )
    parameter: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        index=True,
        doc="Monitored hazard parameter (rainfall, water_level, soil_moisture).",
    )
    value: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Numerical observation measurement value.",
    )
    unit: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        doc="Engineering unit (e.g. mm, mm/hr, m, %).",
    )
    quality_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Quality score normalized between 0.0 and 1.0.",
    )
    reliability_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Reliability score normalized between 0.0 and 1.0.",
    )
    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="WGS84 latitude coordinate in decimal degrees.",
    )
    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="WGS84 longitude coordinate in decimal degrees.",
    )
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSON().with_variant(postgresql.JSONB, "postgresql"),
        nullable=False,
        default=dict,
        doc="Extensible auxiliary metadata payload.",
    )

    __table_args__ = (
        Index("ix_observations_site_timestamp", "site_id", "timestamp"),
    )
