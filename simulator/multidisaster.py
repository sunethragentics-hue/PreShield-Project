"""Deterministic Multi-Disaster Scenario Simulator.

Generates Canonical Observation objects for synthetic demonstration of:
1. FLOOD: rainfall, water_level, soil_moisture
2. LANDSLIDE: rainfall, soil_moisture, ground_tilt, ground_displacement
3. EARTHQUAKE: ground_acceleration, seismic_vibration, ground_displacement

Prototype Disclaimer:
These scenarios generate SYNTHETIC DEMONSTRATION DATA ONLY.
They do NOT represent real-world physical thresholds or scientifically
validated hazard predictions. The system does NOT predict earthquakes or landslides.
"""

from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_DNS, UUID, uuid5

from backend.app.models.observation import Observation, ParameterType
from engine.disaster.models import DisasterType
from engine.disaster.profiles import DISASTER_PARAMETER_UNITS

# Canonical deterministic scenario progressions as specified by prompt requirements
FLOOD_STEPS: list[dict[ParameterType, float]] = [
    {
        ParameterType.RAINFALL: 10.0,
        ParameterType.WATER_LEVEL: 2.0,
        ParameterType.SOIL_MOISTURE: 40.0,
    },
    {
        ParameterType.RAINFALL: 15.0,
        ParameterType.WATER_LEVEL: 2.3,
        ParameterType.SOIL_MOISTURE: 45.0,
    },
    {
        ParameterType.RAINFALL: 25.0,
        ParameterType.WATER_LEVEL: 2.8,
        ParameterType.SOIL_MOISTURE: 55.0,
    },
]

LANDSLIDE_STEPS: list[dict[ParameterType, float]] = [
    {
        ParameterType.RAINFALL: 10.0,
        ParameterType.SOIL_MOISTURE: 40.0,
        ParameterType.GROUND_TILT: 1.0,
        ParameterType.GROUND_DISPLACEMENT: 0.5,
    },
    {
        ParameterType.RAINFALL: 18.0,
        ParameterType.SOIL_MOISTURE: 50.0,
        ParameterType.GROUND_TILT: 1.5,
        ParameterType.GROUND_DISPLACEMENT: 0.8,
    },
    {
        ParameterType.RAINFALL: 25.0,
        ParameterType.SOIL_MOISTURE: 65.0,
        ParameterType.GROUND_TILT: 2.5,
        ParameterType.GROUND_DISPLACEMENT: 1.4,
    },
    {
        ParameterType.RAINFALL: 35.0,
        ParameterType.SOIL_MOISTURE: 75.0,
        ParameterType.GROUND_TILT: 4.0,
        ParameterType.GROUND_DISPLACEMENT: 2.5,
    },
]

EARTHQUAKE_STEPS: list[dict[ParameterType, float]] = [
    {
        ParameterType.GROUND_ACCELERATION: 0.02,
        ParameterType.SEISMIC_VIBRATION: 0.10,
        ParameterType.GROUND_DISPLACEMENT: 0.01,
    },
    {
        ParameterType.GROUND_ACCELERATION: 0.05,
        ParameterType.SEISMIC_VIBRATION: 0.25,
        ParameterType.GROUND_DISPLACEMENT: 0.03,
    },
    {
        ParameterType.GROUND_ACCELERATION: 0.12,
        ParameterType.SEISMIC_VIBRATION: 0.60,
        ParameterType.GROUND_DISPLACEMENT: 0.08,
    },
    {
        ParameterType.GROUND_ACCELERATION: 0.25,
        ParameterType.SEISMIC_VIBRATION: 1.20,
        ParameterType.GROUND_DISPLACEMENT: 0.20,
    },
]


def _build_step_observations(
    site_id: str,
    disaster_type: DisasterType,
    steps_data: list[dict[ParameterType, float]],
    step_count: int | None = None,
    start_time: datetime | None = None,
    interval_minutes: int = 10,
) -> list[Observation]:
    """Internal helper to assemble deterministic Canonical Observation instances."""
    t0 = start_time or datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    if t0.tzinfo is None:
        t0 = t0.replace(tzinfo=timezone.utc)

    limit = step_count if step_count is not None else len(steps_data)
    limit = min(max(1, limit), len(steps_data))

    observations: list[Observation] = []
    for step_idx in range(limit):
        step_time = t0 + timedelta(minutes=step_idx * interval_minutes)
        param_values = steps_data[step_idx]

        for param, val in param_values.items():
            obs_id = uuid5(NAMESPACE_DNS, f"sim:{disaster_type.value}:{site_id}:{param.value}:{step_idx}")
            obs = Observation(
                observation_id=obs_id,
                timestamp=step_time,
                received_at=step_time,
                site_id=site_id,
                source_id="SIMULATOR",
                sensor_id=f"sim_{param.value}_01",
                parameter=param,
                value=float(val),
                unit=DISASTER_PARAMETER_UNITS[param],
                quality_score=1.0,
                reliability_score=1.0,
                latitude=35.6895,
                longitude=139.6917,
                metadata={
                    "source_type": "SIMULATOR",
                    "disaster_type": disaster_type.value,
                    "step_index": step_idx,
                },
            )
            observations.append(obs)

    return observations


def simulate_flood(
    site_id: str = "SITE_FLOOD_01",
    step_count: int = 3,
    start_time: datetime | None = None,
    interval_minutes: int = 10,
) -> list[Observation]:
    """Generate deterministic synthetic Flood telemetry observations."""
    return _build_step_observations(
        site_id=site_id,
        disaster_type=DisasterType.FLOOD,
        steps_data=FLOOD_STEPS,
        step_count=step_count,
        start_time=start_time,
        interval_minutes=interval_minutes,
    )


def simulate_landslide(
    site_id: str = "SITE_LANDSLIDE_01",
    step_count: int = 4,
    start_time: datetime | None = None,
    interval_minutes: int = 10,
) -> list[Observation]:
    """Generate deterministic synthetic Landslide telemetry observations."""
    return _build_step_observations(
        site_id=site_id,
        disaster_type=DisasterType.LANDSLIDE,
        steps_data=LANDSLIDE_STEPS,
        step_count=step_count,
        start_time=start_time,
        interval_minutes=interval_minutes,
    )


def simulate_earthquake(
    site_id: str = "SITE_EARTHQUAKE_01",
    step_count: int = 4,
    start_time: datetime | None = None,
    interval_minutes: int = 10,
) -> list[Observation]:
    """Generate deterministic synthetic Earthquake telemetry observations."""
    return _build_step_observations(
        site_id=site_id,
        disaster_type=DisasterType.EARTHQUAKE,
        steps_data=EARTHQUAKE_STEPS,
        step_count=step_count,
        start_time=start_time,
        interval_minutes=interval_minutes,
    )
