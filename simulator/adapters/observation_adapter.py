"""Telemetry adapter mapping virtual sensor readings to Canonical Observations."""

from datetime import datetime, timezone
from uuid import uuid4
from backend.app.models.observation import Observation
from simulator.sensors.base import RawReading


class ObservationAdapter:
    """Adapts raw virtual sensor telemetry readings into Canonical Observation instances.

    Architectural Mandate:
    This adapter acts as the bridge between source-specific raw readings and the
    canonical contract consumed by PRE-SHIELD. It introduces no analytical scoring
    or predictive intelligence.
    """

    @staticmethod
    def to_canonical_observation(
        reading: RawReading,
        received_at: datetime | None = None,
    ) -> Observation:
        """Convert a RawReading into a validated Canonical Observation.

        Args:
            reading: Raw measurement from a virtual sensor.
            received_at: Optional wall-clock ingestion timestamp (defaults to current UTC).

        Returns:
            Validated Observation Pydantic model instance with a unique UUID.
        """
        ingestion_time = received_at or datetime.now(timezone.utc)
        if ingestion_time.tzinfo is None:
            ingestion_time = ingestion_time.replace(tzinfo=timezone.utc)

        sim_time = reading.timestamp
        if sim_time.tzinfo is None:
            sim_time = sim_time.replace(tzinfo=timezone.utc)

        return Observation(
            observation_id=uuid4(),
            timestamp=sim_time,
            received_at=ingestion_time,
            site_id=reading.site_id,
            source_id=reading.source_id,
            sensor_id=reading.sensor_id,
            parameter=reading.parameter,
            value=reading.value,
            unit=reading.unit,
            quality_score=reading.quality_score,
            reliability_score=reading.reliability_score,
            latitude=reading.latitude,
            longitude=reading.longitude,
            metadata=dict(reading.metadata),
        )
