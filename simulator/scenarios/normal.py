"""NORMAL flood scenario simulation.

Generates synchronized baseline observations for rainfall, water level, and soil moisture
under non-flood conditions with deterministic sensor-value and simulation-time generation.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class NormalScenario(BaseScenario):
    """Simulates a baseline non-flood environmental scenario across monitoring channels.

    Guarantees deterministic sensor-value and simulation-time generation when
    initialized with identical configuration, seed, start_time, and time_step.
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
        """Advance the simulation clock by one time-step and generate synchronized canonical observations.

        Returns:
            List of 3 canonical Observation instances (rainfall, water_level, soil_moisture).
        """
        timestamp = self.current_time
        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng),
            self.water_level_sensor.generate_reading(timestamp, self.rng),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng),
        ]

        # Advance simulation clock
        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
