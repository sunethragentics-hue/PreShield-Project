"""EARLY ANOMALY flood scenario simulation.

Generates a gradual, smooth deviation away from the normal baseline across all three
monitoring channels with deterministic sensor-value and simulation-time generation.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class EarlyAnomalyScenario(BaseScenario):
    """Simulates early anomalous deviation from baseline.

    Sensor readings experience a gentle, smooth, monotonic upward progression
    simulating pre-hazard environmental changes without evaluating anomaly or risk states.
    """

    def __init__(
        self,
        config: SimulatorConfig | None = None,
        seed: int | None = None,
        start_time: datetime | None = None,
        time_step_seconds: int | None = None,
    ) -> None:
        super().__init__(
            config=config,
            seed=seed,
            start_time=start_time,
            time_step_seconds=time_step_seconds,
        )

    def step(self) -> list[Observation]:
        """Advance simulation clock and generate gradually increasing readings."""
        timestamp = self.current_time
        s = self.current_step

        # Smooth, gradual upward shift per step
        target_rain = 1.2 + 0.8 * s
        target_water = 1.85 + 0.05 * s
        target_soil = min(100.0, 32.0 + 1.8 * s)

        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng, base_rate=target_rain),
            self.water_level_sensor.generate_reading(timestamp, self.rng, base_level=target_water),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng, base_saturation=target_soil),
        ]

        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
