"""SENSOR FAILURE scenario simulation.

Simulates degraded quality scores followed by missing telemetry (channel dropout)
without modifying the canonical Observation contract.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class SensorFailureScenario(BaseScenario):
    """Simulates degraded and failing sensor telemetry.

    Failure Representation:
    - Steps 0-1 (Normal): All 3 sensors report with standard quality (0.98) and reliability (0.95).
    - Step 2 (Degradation): Water level sensor exhibits degraded telemetry with quality_score=0.15
      and reliability_score=0.20 (and erratic value variance).
    - Steps 3+ (Dropout): Water level sensor completely drops off the network, emitting no
      readings (omitted from the batch, resulting in 2 observations instead of 3).

    Strict Architectural Rule:
    No failure-specific fields (e.g., failure_reason, sensor_failed, is_faulty) are added
    to the canonical Observation contract.
    """

    def __init__(
        self,
        config: SimulatorConfig | None = None,
        seed: int | None = None,
        start_time: datetime | None = None,
        time_step_seconds: int | None = None,
        degrade_step: int = 2,
        dropout_step: int = 3,
    ) -> None:
        super().__init__(
            config=config,
            seed=seed,
            start_time=start_time,
            time_step_seconds=time_step_seconds,
        )
        self.degrade_step = degrade_step
        self.dropout_step = dropout_step

    def step(self) -> list[Observation]:
        """Advance simulation clock and generate observations with simulated sensor degradation/dropout."""
        timestamp = self.current_time
        s = self.current_step

        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng),
        ]

        if s < self.degrade_step:
            # Normal water level reading
            water_reading = self.water_level_sensor.generate_reading(timestamp, self.rng)
            readings.append(water_reading)
        elif s < self.dropout_step:
            # Degraded water level reading (low quality and reliability indices)
            water_reading = self.water_level_sensor.generate_reading(
                timestamp,
                self.rng,
                base_level=1.85,
                variance=0.8,  # Erratic noise
                quality_score=0.15,
                reliability_score=0.20,
            )
            readings.append(water_reading)
        else:
            # Dropout phase: water level sensor is absent (missing reading / omitted from batch)
            pass

        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
