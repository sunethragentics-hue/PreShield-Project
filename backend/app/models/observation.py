"""Canonical Observation Contract.

This module defines the standardized contract between telemetry sources (simulators,
IoT edge devices, external feeds) and the PRE-SHIELD core engine.

Architectural Rule:
The core engine MUST strictly consume this canonical contract. Source-specific
logic or telemetry formats must be adapted before reaching this layer.
"""

from datetime import datetime, timezone
from enum import Enum
import math
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ParameterType(str, Enum):
    """Supported physical hazard observation parameters."""

    RAINFALL = "rainfall"
    WATER_LEVEL = "water_level"
    SOIL_MOISTURE = "soil_moisture"
    GROUND_TILT = "ground_tilt"
    GROUND_DISPLACEMENT = "ground_displacement"
    GROUND_ACCELERATION = "ground_acceleration"
    SEISMIC_VIBRATION = "seismic_vibration"


class Observation(BaseModel):
    """Canonical Observation data contract for PRE-SHIELD hazard monitoring."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    observation_id: UUID = Field(
        ...,
        description="Globally unique UUID identifier for this observation record.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC timestamp when the physical or virtual observation occurred.",
    )
    received_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the observation was ingested into PRE-SHIELD.",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Geographical or organizational monitoring site identifier (e.g., 'BASIN_NORTH_01').",
    )
    source_id: str = Field(
        ...,
        min_length=1,
        description="Identifier of the ingestion source or adapter (e.g., 'sim_flood_01', 'iot_station_alpha').",
    )
    sensor_id: str | None = Field(
        default=None,
        description="Optional sensor identifier producing this measurement.",
    )
    parameter: ParameterType = Field(
        ...,
        description="The monitored parameter type: rainfall, water_level, or soil_moisture.",
    )
    value: float = Field(
        ...,
        description="Numerical measurement value.",
    )
    unit: str = Field(
        ...,
        min_length=1,
        description="Engineering unit of the measurement (e.g., 'mm', 'm', '%').",
    )
    quality_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Data quality score normalized between 0.0 (unusable) and 1.0 (pristine).",
    )
    reliability_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Sensor hardware/channel reliability score normalized between 0.0 and 1.0.",
    )
    latitude: float | None = Field(
        default=None,
        ge=-90.0,
        le=90.0,
        description="WGS84 latitude coordinate in decimal degrees (-90.0 to 90.0).",
    )
    longitude: float | None = Field(
        default=None,
        ge=-180.0,
        le=180.0,
        description="WGS84 longitude coordinate in decimal degrees (-180.0 to 180.0).",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Extensible metadata payload for source-agnostic auxiliary context.",
    )

    @field_validator("sensor_id")
    @classmethod
    def validate_sensor_id(cls, v: str | None) -> str | None:
        """Validate that sensor_id, if provided, is not empty or whitespace."""
        if v is not None and not v.strip():
            raise ValueError("sensor_id cannot be an empty or whitespace string")
        return v

    @field_validator("value")
    @classmethod
    def validate_finite_value(cls, v: float) -> float:
        """Ensure observation value is a finite real number (not NaN or Inf)."""
        if math.isnan(v) or math.isinf(v):
            raise ValueError("Observation value must be a finite numerical value")
        return v

    @field_validator("timestamp", "received_at")
    @classmethod
    def ensure_timezone_aware(cls, dt: datetime) -> datetime:
        """Ensure timestamps are timezone-aware, defaulting to UTC if naive."""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt


class ObservationCreateResponse(BaseModel):
    """Response payload for single observation ingestion."""

    status: str = Field(default="accepted", description="Ingestion processing status.")
    observation_id: UUID = Field(..., description="Ingested observation UUID identifier.")


class ObservationBatchRequest(BaseModel):
    """Request payload for batch observation ingestion."""

    observations: list[Observation] = Field(
        ...,
        min_length=1,
        description="Non-empty list of canonical observations to ingest in a single batch.",
    )


class ObservationBatchCreateResponse(BaseModel):
    """Response payload for batch observation ingestion."""

    status: str = Field(default="accepted", description="Batch ingestion processing status.")
    count: int = Field(..., description="Number of observations accepted and persisted.")
    observation_ids: list[UUID] = Field(..., description="List of accepted observation UUIDs.")
