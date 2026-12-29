"""Virtual rainfall sensor simulation."""

from datetime import datetime
import random
from typing import Any
from backend.app.models.observation import ParameterType
from simulator.sensors.base import RawReading, VirtualSensor


class RainfallSensor(VirtualSensor):
    """Simulates rainfall intensity measurements in mm/hr.

    For the NORMAL scenario, produces low, dry-to-light baseline precipitation
    with minor natural variance. Non-negative.
    """

    def __init__(
        self,
        sensor_id: str = "RAIN-001",
        site_id: str = "SITE-001",
        source_id: str = "SIM",
        unit: str = "mm/hr",
        quality_score: float = 0.98,
        reliability_score: float = 0.95,
        latitude: float | None = None,
        longitude: float | None = None,
        base_rate: float = 1.2,
        variance: float = 0.4,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            sensor_id=sensor_id,
            site_id=site_id,
            source_id=source_id,
            parameter=ParameterType.RAINFALL,
            unit=unit,
            quality_score=quality_score,
            reliability_score=reliability_score,
            latitude=latitude,
            longitude=longitude,
            metadata=metadata or {"sensor_type": "tipping_bucket"},
        )
        self.base_rate = base_rate
        self.variance = variance

    def generate_reading(
        self,
        timestamp: datetime,
        rng: random.Random,
        base_rate: float | None = None,
        variance: float | None = None,
        quality_score: float | None = None,
        reliability_score: float | None = None,
        **kwargs: Any,
    ) -> RawReading:
        """Generate a deterministic rainfall reading with optional parameter overrides."""
        eff_base = base_rate if base_rate is not None else self.base_rate
        eff_var = variance if variance is not None else self.variance
        eff_quality = quality_score if quality_score is not None else self.quality_score
        eff_reliability = reliability_score if reliability_score is not None else self.reliability_score

        delta = rng.uniform(-eff_var, eff_var)
        val = max(0.0, round(eff_base + delta, 2))

        return RawReading(
            site_id=self.site_id,
            source_id=self.source_id,
            sensor_id=self.sensor_id,
            parameter=self.parameter,
            value=val,
            unit=self.unit,
            timestamp=timestamp,
            quality_score=eff_quality,
            reliability_score=eff_reliability,
            latitude=self.latitude,
            longitude=self.longitude,
            metadata=dict(self.metadata),
        )
