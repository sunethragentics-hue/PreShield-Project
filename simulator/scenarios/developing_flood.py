"""DEVELOPING FLOOD scenario simulation.

Generates sustained worsening synthetic conditions across rainfall, water level,
and soil moisture with deterministic sensor-value and simulation-time generation.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class DevelopingFloodScenario(BaseScenario):
    """Simulates sustained worsening flood conditions.

    Generates directionally coherent synthetic telemetry reflecting sustained precipitation,
    steadily rising river stages, and increasing soil saturation without evaluating
    flood probabilities or risk thresholds.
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
        """Advance simulation clock and generate sustained worsening telemetry readings."""
        timestamp = self.current_time
        s = self.current_step

        # Sustained elevated and increasing values
        target_rain = 3.5 + 2.5 * s
        target_water = 1.90 + 0.20 * s
        target_soil = min(100.0, 38.0 + 5.0 * s)

        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng, base_rate=target_rain),
            self.water_level_sensor.generate_reading(timestamp, self.rng, base_level=target_water),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng, base_saturation=target_soil),
        ]

        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
