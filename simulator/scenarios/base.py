"""Common base scenario abstraction for PRE-SHIELD virtual telemetry generation."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
import random
from backend.app.models.observation import Observation
from simulator.config import SimulatorConfig
from simulator.sensors.rainfall import RainfallSensor
from simulator.sensors.soil_moisture import SoilMoistureSensor
from simulator.sensors.water_level import WaterLevelSensor


class BaseScenario(ABC):
    """Abstract base class for all synthetic flood telemetry scenarios.

    Architectural Rules:
    - Scenarios are synthetic telemetry generators only.
    - They must NOT contain intelligence, prediction, risk assessment, state classification,
      anomaly detection, or decision logic.
    - Scenarios reuse existing configuration, sensor classes, ObservationAdapter,
      and simulation clock.
    """

    def __init__(
        self,
        config: SimulatorConfig | None = None,
        seed: int | None = None,
        start_time: datetime | None = None,
        time_step_seconds: int | None = None,
    ) -> None:
        """Initialize scenario state, pseudo-random generator, clock, and sensors."""
        self.config = config or SimulatorConfig()
        self.seed = seed if seed is not None else self.config.seed
        self.rng = random.Random(self.seed)

        self.start_time = start_time or self.config.start_time
        if self.start_time.tzinfo is None:
            self.start_time = self.start_time.replace(tzinfo=timezone.utc)

        self.time_step = timedelta(seconds=time_step_seconds or self.config.time_step_seconds)
        self.current_time = self.start_time
        self.current_step = 0

        # Synchronized virtual sensors initialized using shared configuration
        self.rainfall_sensor = RainfallSensor(
            sensor_id=self.config.rainfall_sensor_id,
            site_id=self.config.site_id,
            source_id=self.config.source_id,
            unit=self.config.rainfall_unit,
            quality_score=self.config.quality_score,
            reliability_score=self.config.reliability_score,
            latitude=self.config.latitude,
            longitude=self.config.longitude,
        )
        self.water_level_sensor = WaterLevelSensor(
            sensor_id=self.config.water_level_sensor_id,
            site_id=self.config.site_id,
            source_id=self.config.source_id,
            unit=self.config.water_level_unit,
            quality_score=self.config.quality_score,
            reliability_score=self.config.reliability_score,
            latitude=self.config.latitude,
            longitude=self.config.longitude,
        )
        self.soil_moisture_sensor = SoilMoistureSensor(
            sensor_id=self.config.soil_moisture_sensor_id,
            site_id=self.config.site_id,
            source_id=self.config.source_id,
            unit=self.config.soil_moisture_unit,
            quality_score=self.config.quality_score,
            reliability_score=self.config.reliability_score,
            latitude=self.config.latitude,
            longitude=self.config.longitude,
        )

    @abstractmethod
    def step(self) -> list[Observation]:
        """Advance the simulation clock by one time-step and generate synchronized canonical observations.

        Returns:
            List of canonical Observation instances generated during this clock step.
        """
        pass

    def run(self, steps: int) -> list[Observation]:
        """Execute the simulation for a specified number of steps.

        Args:
            steps: Number of sequential clock intervals to simulate.

        Returns:
            Chronological list of all generated canonical observations.
        """
        observations: list[Observation] = []
        for _ in range(steps):
            observations.extend(self.step())
        return observations

    def reset(self) -> None:
        """Reset scenario timeline and random generator to initial state."""
        self.rng = random.Random(self.seed)
        self.current_time = self.start_time
        self.current_step = 0
