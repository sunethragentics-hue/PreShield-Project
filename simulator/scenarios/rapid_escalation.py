"""RAPID ESCALATION flood scenario simulation.

Generates a rapidly worsening synthetic telemetry sequence where precipitation,
river stages, and soil saturation escalate at a significantly faster rate than in
developing flood.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class RapidEscalationScenario(BaseScenario):
    """Simulates rapid escalation of synthetic flood conditions.

    Compared to DevelopingFloodScenario, increases occur significantly faster,
    simulating sudden heavy cloudbursts or flash-flood dynamics without evaluating
    risk engines or hazard alerts.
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
        """Advance simulation clock and generate rapidly escalating telemetry readings."""
        timestamp = self.current_time
        s = self.current_step

        # Rapidly escalating values (significantly steeper delta than developing_flood)
        target_rain = 5.0 + 8.0 * s
        target_water = 2.00 + 0.55 * s
        target_soil = min(100.0, 42.0 + 12.0 * s)

        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng, base_rate=target_rain),
            self.water_level_sensor.generate_reading(timestamp, self.rng, base_level=target_water),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng, base_saturation=target_soil),
        ]

        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
