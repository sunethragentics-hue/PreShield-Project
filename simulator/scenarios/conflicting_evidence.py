"""CONFLICTING EVIDENCE scenario simulation.

Generates intentionally directionally inconsistent sensor behavior across monitoring
channels without computing conflict scores or classifying discrepancies.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class ConflictingEvidenceScenario(BaseScenario):
    """Simulates physically contradictory or inconsistent sensor observations.

    Pattern:
    - Rainfall is elevated and steadily increasing.
    - Soil moisture is elevated and steadily increasing toward high saturation.
    - Water level remains low, flat, or slightly receding.

    Strict Architectural Rule:
    No conflict scores, contradiction flags, or diagnostic classifications are calculated.
    The scenario strictly acts as a synthetic telemetry generator.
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
        """Advance simulation clock and generate intentionally conflicting telemetry readings."""
        timestamp = self.current_time
        s = self.current_step

        # Intentionally inconsistent sensor targets:
        # High/increasing rain and high/increasing soil moisture, but low/receding water level
        target_rain = 8.0 + 3.0 * s
        target_soil = min(100.0, 50.0 + 5.0 * s)
        target_water = max(1.10, 1.45 - 0.04 * s)

        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng, base_rate=target_rain),
            self.water_level_sensor.generate_reading(timestamp, self.rng, base_level=target_water),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng, base_saturation=target_soil),
        ]

        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
