"""RECOVERY flood scenario simulation.

Generates a two-phase synthetic telemetry progression: an initial worsening phase
followed by a deterministic recovery phase demonstrating observable trend reversal.
"""

from datetime import datetime
from backend.app.models.observation import Observation
from simulator.adapters.observation_adapter import ObservationAdapter
from simulator.config import SimulatorConfig
from simulator.scenarios.base import BaseScenario


class RecoveryScenario(BaseScenario):
    """Simulates a worsening environmental period followed by post-hazard recovery.

    Phase A (Worsening, steps 0-4): Rainfall, water level, and soil moisture escalate.
    Phase B (Recovery, steps 5+): Rainfall drops sharply, water level recedes gradually,
    and soil saturation dries down toward baseline.
    """

    def __init__(
        self,
        config: SimulatorConfig | None = None,
        seed: int | None = None,
        start_time: datetime | None = None,
        time_step_seconds: int | None = None,
        peak_step: int = 4,
    ) -> None:
        super().__init__(
            config=config,
            seed=seed,
            start_time=start_time,
            time_step_seconds=time_step_seconds,
        )
        self.peak_step = peak_step

    def step(self) -> list[Observation]:
        """Advance simulation clock and generate phase-appropriate telemetry readings."""
        timestamp = self.current_time
        s = self.current_step

        if s <= self.peak_step:
            # Phase A: Worsening
            target_rain = 1.5 + 3.0 * s
            target_water = 1.85 + 0.25 * s
            target_soil = min(100.0, 32.0 + 6.0 * s)
        else:
            # Phase B: Recovery
            k = s - self.peak_step
            peak_rain = 1.5 + 3.0 * self.peak_step
            peak_water = 1.85 + 0.25 * self.peak_step
            peak_soil = min(100.0, 32.0 + 6.0 * self.peak_step)

            target_rain = max(0.5, peak_rain - 3.5 * k)
            target_water = max(1.85, peak_water - 0.20 * k)
            target_soil = max(32.0, peak_soil - 4.5 * k)

        readings = [
            self.rainfall_sensor.generate_reading(timestamp, self.rng, base_rate=target_rain),
            self.water_level_sensor.generate_reading(timestamp, self.rng, base_level=target_water),
            self.soil_moisture_sensor.generate_reading(timestamp, self.rng, base_saturation=target_soil),
        ]

        self.current_time += self.time_step
        self.current_step += 1

        return [ObservationAdapter.to_canonical_observation(r) for r in readings]
