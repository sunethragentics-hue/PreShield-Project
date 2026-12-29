"""Virtual soil moisture sensor simulation."""

from datetime import datetime
import random
from typing import Any
from backend.app.models.observation import ParameterType
from simulator.sensors.base import RawReading, VirtualSensor


class SoilMoistureSensor(VirtualSensor):
    """Simulates soil moisture volumetric saturation percentage (%).

    For the NORMAL scenario, produces stable baseline soil saturation values
    with minor natural transpiration/evaporation variance (bounded 0.0 - 100.0%).
    """

    def __init__(
        self,
        sensor_id: str = "SOIL-001",
        site_id: str = "SITE-001",
        source_id: str = "SIM",
        unit: str = "%",
        quality_score: float = 0.98,
        reliability_score: float = 0.95,
        latitude: float | None = None,
        longitude: float | None = None,
        base_saturation: float = 32.0,
        variance: float = 0.8,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            sensor_id=sensor_id,
            site_id=site_id,
            source_id=source_id,
            parameter=ParameterType.SOIL_MOISTURE,
            unit=unit,
            quality_score=quality_score,
            reliability_score=reliability_score,
            latitude=latitude,
            longitude=longitude,
            metadata=metadata or {"sensor_type": "frequency_domain_reflectometry"},
        )
        self.base_saturation = base_saturation
        self.variance = variance

    def generate_reading(
        self,
        timestamp: datetime,
        rng: random.Random,
        base_saturation: float | None = None,
        variance: float | None = None,
        quality_score: float | None = None,
        reliability_score: float | None = None,
        **kwargs: Any,
    ) -> RawReading:
        """Generate a deterministic soil moisture reading with optional parameter overrides."""
        eff_base = base_saturation if base_saturation is not None else self.base_saturation
        eff_var = variance if variance is not None else self.variance
        eff_quality = quality_score if quality_score is not None else self.quality_score
        eff_reliability = reliability_score if reliability_score is not None else self.reliability_score

        delta = rng.uniform(-eff_var, eff_var)
        val = max(0.0, min(100.0, round(eff_base + delta, 1)))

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
