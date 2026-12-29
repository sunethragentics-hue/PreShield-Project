"""Deterministic scenario generator for PRE-SHIELD validation and replay.

Phase 10: ScenarioFactory producing repeatable synthetic telemetry sequences
for software pipeline demonstration without random numbers or external services.

Scenarios:
1. NORMAL: Stable baseline telemetry exhibiting non-anomalous behavior.
2. ESCALATING: Multi-sensor worsening demonstrating single-step state escalation.
3. RECOVERING: Telemetry improving over time demonstrating single-step de-escalation.
4. SENSOR_DEGRADED: Telemetry containing degraded observations for quality testing.
5. SENSOR_MISSING: Telemetry with omitted sensor channels for coverage testing.
"""

from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_DNS, UUID, uuid5

from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile
from engine.replay.models import ReplayStep, ScenarioObservation, ScenarioType
from engine.state.models import StateLevel

CANONICAL_UNITS: dict[ParameterType, str] = {
    ParameterType.RAINFALL: "mm/hr",
    ParameterType.WATER_LEVEL: "m",
    ParameterType.SOIL_MOISTURE: "%",
    ParameterType.GROUND_TILT: "deg",
    ParameterType.GROUND_DISPLACEMENT: "mm",
    ParameterType.GROUND_ACCELERATION: "g",
    ParameterType.SEISMIC_VIBRATION: "mm/s",
}


def deterministic_uuid(site_id: str, param: str, step: int, sub_idx: int) -> UUID:
    """Generate a stable, deterministic UUID5 from scenario coordinates."""
    name = f"pre-shield:{site_id}:{param}:{step}:{sub_idx}"
    return uuid5(NAMESPACE_DNS, name)


def create_default_baselines(site_id: str) -> list[BaselineProfile]:
    """Generate deterministic default historical baseline profiles for a site (FLOOD)."""
    t0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return [
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:baseline:rainfall"),
            site_id=site_id,
            parameter=ParameterType.RAINFALL,
            sample_count=100,
            mean=8.0,
            standard_deviation=1.5,
            minimum=0.0,
            maximum=20.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:baseline:water_level"),
            site_id=site_id,
            parameter=ParameterType.WATER_LEVEL,
            sample_count=100,
            mean=1.0,
            standard_deviation=0.2,
            minimum=0.2,
            maximum=2.5,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:baseline:soil_moisture"),
            site_id=site_id,
            parameter=ParameterType.SOIL_MOISTURE,
            sample_count=100,
            mean=35.0,
            standard_deviation=3.0,
            minimum=10.0,
            maximum=60.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
    ]


def create_landslide_baselines(site_id: str) -> list[BaselineProfile]:
    """Generate deterministic baseline profiles for Landslide monitoring."""
    t0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return [
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:ls:baseline:rainfall"),
            site_id=site_id,
            disaster_type="LANDSLIDE",
            parameter=ParameterType.RAINFALL,
            sample_count=100,
            mean=5.0,
            standard_deviation=1.0,
            minimum=0.0,
            maximum=15.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:ls:baseline:soil_moisture"),
            site_id=site_id,
            disaster_type="LANDSLIDE",
            parameter=ParameterType.SOIL_MOISTURE,
            sample_count=100,
            mean=30.0,
            standard_deviation=3.0,
            minimum=10.0,
            maximum=55.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:ls:baseline:ground_tilt"),
            site_id=site_id,
            disaster_type="LANDSLIDE",
            parameter=ParameterType.GROUND_TILT,
            sample_count=100,
            mean=0.5,
            standard_deviation=0.1,
            minimum=0.0,
            maximum=2.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:ls:baseline:ground_displacement"),
            site_id=site_id,
            disaster_type="LANDSLIDE",
            parameter=ParameterType.GROUND_DISPLACEMENT,
            sample_count=100,
            mean=1.0,
            standard_deviation=0.3,
            minimum=0.0,
            maximum=5.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
    ]


def create_earthquake_baselines(site_id: str) -> list[BaselineProfile]:
    """Generate deterministic baseline profiles for Earthquake monitoring."""
    t0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return [
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:eq:baseline:ground_acceleration"),
            site_id=site_id,
            disaster_type="EARTHQUAKE",
            parameter=ParameterType.GROUND_ACCELERATION,
            sample_count=100,
            mean=0.01,
            standard_deviation=0.005,
            minimum=0.0,
            maximum=0.1,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:eq:baseline:seismic_vibration"),
            site_id=site_id,
            disaster_type="EARTHQUAKE",
            parameter=ParameterType.SEISMIC_VIBRATION,
            sample_count=100,
            mean=0.5,
            standard_deviation=0.1,
            minimum=0.0,
            maximum=2.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
        BaselineProfile(
            profile_id=uuid5(NAMESPACE_DNS, f"{site_id}:eq:baseline:ground_displacement"),
            site_id=site_id,
            disaster_type="EARTHQUAKE",
            parameter=ParameterType.GROUND_DISPLACEMENT,
            sample_count=100,
            mean=0.2,
            standard_deviation=0.05,
            minimum=0.0,
            maximum=1.0,
            start_time=t0,
            end_time=t0 + timedelta(days=30),
        ),
    ]


class ScenarioFactory:
    """Factory for creating deterministic synthetic replay scenarios."""

    create_default_baselines = staticmethod(create_default_baselines)
    create_landslide_baselines = staticmethod(create_landslide_baselines)
    create_earthquake_baselines = staticmethod(create_earthquake_baselines)

    @classmethod
    def create_scenario(
        cls,
        scenario_type: ScenarioType,
        site_id: str = "site-01",
        start_time: datetime | None = None,
    ) -> list[ReplayStep]:
        """Dispatch scenario creation based on ScenarioType enum."""
        if start_time is None:
            start_time = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

        if scenario_type == ScenarioType.NORMAL:
            return cls.create_normal_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.ESCALATING:
            return cls.create_escalating_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.RECOVERING:
            return cls.create_recovering_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.SENSOR_DEGRADED:
            return cls.create_sensor_degraded_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.SENSOR_MISSING:
            return cls.create_sensor_missing_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.LS_ESCALATING:
            return cls.create_landslide_escalating_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.LS_RECOVERING:
            return cls.create_landslide_recovering_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.EQ_ESCALATING:
            return cls.create_earthquake_escalating_scenario(site_id, start_time)
        elif scenario_type == ScenarioType.EQ_RECOVERING:
            return cls.create_earthquake_recovering_scenario(site_id, start_time)
        else:
            raise ValueError(f"Unsupported scenario type: {scenario_type}")

    @classmethod
    def create_normal_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 1: Stable baseline telemetry across 3 steps.

        Values remain close to baseline means (Rain: 8.0, Water: 1.0, Soil: 35.0)
        with zero statistical anomalies and stable trends.
        Expected State: S0.
        """
        steps: list[ReplayStep] = []
        for step_idx in range(1, 4):
            step_time = start_time + timedelta(minutes=5 * step_idx)
            t_m2 = step_time - timedelta(minutes=4)
            t_m1 = step_time - timedelta(minutes=2)
            t_0 = step_time

            obs_list: list[Observation] = []
            sub_times = [t_m2, t_m1, t_0]

            # Rainfall: 8.0, 8.0, 8.0 (mean=8.0, std=1.5 -> z=0.0)
            for idx, st in enumerate(sub_times):
                spec = ScenarioObservation(
                    observation_id=deterministic_uuid(site_id, "rainfall", step_idx, idx),
                    site_id=site_id,
                    parameter=ParameterType.RAINFALL,
                    timestamp=st,
                    value=8.0,
                    unit=CANONICAL_UNITS[ParameterType.RAINFALL],
                    quality="VALID",
                )
                obs_list.append(spec.to_observation())

            # Water level: 1.0, 1.0, 1.0 (mean=1.0, std=0.2 -> z=0.0)
            for idx, st in enumerate(sub_times):
                spec = ScenarioObservation(
                    observation_id=deterministic_uuid(site_id, "water_level", step_idx, idx),
                    site_id=site_id,
                    parameter=ParameterType.WATER_LEVEL,
                    timestamp=st,
                    value=1.0,
                    unit=CANONICAL_UNITS[ParameterType.WATER_LEVEL],
                    quality="VALID",
                )
                obs_list.append(spec.to_observation())

            # Soil moisture: 35.0, 35.0, 35.0 (mean=35.0, std=3.0 -> z=0.0)
            for idx, st in enumerate(sub_times):
                spec = ScenarioObservation(
                    observation_id=deterministic_uuid(site_id, "soil_moisture", step_idx, idx),
                    site_id=site_id,
                    parameter=ParameterType.SOIL_MOISTURE,
                    timestamp=st,
                    value=35.0,
                    unit=CANONICAL_UNITS[ParameterType.SOIL_MOISTURE],
                    quality="VALID",
                )
                obs_list.append(spec.to_observation())

            steps.append(
                ReplayStep(
                    step_number=step_idx,
                    timestamp=step_time,
                    observations=obs_list,
                    expected_state=StateLevel.S0,
                    description=f"Step {step_idx}: Stable non-anomalous baseline telemetry.",
                )
            )
        return steps

    @classmethod
    def create_escalating_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 2: Multi-step synthetic escalation sequence S1 -> S2 -> S3 -> S4 -> S5.

        Demonstrates that existing StateEngine evaluates synthetic evidence deterministically
        and validates single-step escalation transitions.
        """
        steps: list[ReplayStep] = []

        # Step 1: Early deviation -> 1 channel rising (Rainfall 8.0 -> 8.3), Water stable (1.0), Soil stable (35.0) -> S1
        t1 = start_time + timedelta(minutes=5)
        obs_1 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 1, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1 - timedelta(minutes=4), value=8.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 1, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1 - timedelta(minutes=2), value=8.15, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 1, 2), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1, value=8.3, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 1, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t1 - timedelta(minutes=4), value=1.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 1, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t1, value=1.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 1, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1 - timedelta(minutes=4), value=35.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 1, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1, value=35.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=1, timestamp=t1, observations=obs_1, expected_state=StateLevel.S1, description="Step 1: 1 rising channel triggering S1 early deviation."))

        # Step 2: Multiple rising channels -> Rainfall rising (8.3 -> 8.8), Water rising (1.0 -> 1.08), Soil stable (35.0) -> S2
        t2 = start_time + timedelta(minutes=10)
        obs_2 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 2, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2 - timedelta(minutes=4), value=8.3, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 2, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2, value=8.8, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 2, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t2 - timedelta(minutes=4), value=1.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 2, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t2, value=1.08, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 2, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2 - timedelta(minutes=4), value=35.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 2, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2, value=35.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=2, timestamp=t2, observations=obs_2, expected_state=StateLevel.S2, description="Step 2: 2 rising channels triggering S2 multiple supporting indicators."))

        # Step 3: 3 channels rising with 2 anomalous channels (Rainfall 11.5->11.7 (z>2), Water 1.45->1.47 (z>2), Soil 35.0->35.2 rising) -> S3
        t3 = start_time + timedelta(minutes=15)
        obs_3 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 3, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3 - timedelta(minutes=4), value=11.5, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 3, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3, value=11.7, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 3, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t3 - timedelta(minutes=4), value=1.45, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 3, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t3, value=1.47, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 3, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3 - timedelta(minutes=4), value=35.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 3, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3, value=35.2, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=3, timestamp=t3, observations=obs_3, expected_state=StateLevel.S3, description="Step 3: 3 rising channels with 2 anomalies triggering S3."))

        # Step 4: All 3 channels anomalous with 2 rising (Rain 14->16, Water 1.8->2.2, Soil 44.0 stable) -> S4
        t4 = start_time + timedelta(minutes=20)
        obs_4 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 4, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t4 - timedelta(minutes=4), value=14.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 4, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t4, value=16.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 4, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t4 - timedelta(minutes=4), value=1.8, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 4, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t4, value=2.2, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 4, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t4 - timedelta(minutes=4), value=44.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 4, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t4, value=44.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=4, timestamp=t4, observations=obs_4, expected_state=StateLevel.S4, description="Step 4: All 3 channels anomalous triggering S4 severe evidence."))

        # Step 5: All 3 anomalous, all 3 rising, with strong rising rates (water_rate >= 0.1 m/min or rain_rate >= 1.0 mm/hr/min) -> S5
        # e.g. over 4 min: rain 20 -> 26 (rate 1.5 >= 1.0), water 2.5 -> 3.0 (rate 0.125 >= 0.05), soil 45 -> 50 -> S5
        t5 = start_time + timedelta(minutes=25)
        obs_5 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 5, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t5 - timedelta(minutes=4), value=20.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 5, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t5, value=26.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 5, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t5 - timedelta(minutes=4), value=2.5, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 5, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t5, value=3.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 5, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t5 - timedelta(minutes=4), value=45.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 5, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t5, value=50.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=5, timestamp=t5, observations=obs_5, expected_state=StateLevel.S5, description="Step 5: Strongest multi-sensor evidence with elevated rates triggering S5."))

        return steps

    @classmethod
    def create_recovering_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 3: Controlled de-escalation sequence S2 -> S1 -> S0.

        Demonstrates that existing StateEngine validates single-step recovery transitions.
        """
        steps: list[ReplayStep] = []

        # Step 1: Multiple rising channels -> S2
        t1 = start_time + timedelta(minutes=5)
        obs_1 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 1, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1 - timedelta(minutes=4), value=8.2, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 1, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1, value=8.7, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 1, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t1 - timedelta(minutes=4), value=1.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 1, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t1, value=1.06, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 1, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1 - timedelta(minutes=4), value=35.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 1, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1, value=35.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=1, timestamp=t1, observations=obs_1, expected_state=StateLevel.S2, description="Step 1: Elevated S2 state with multiple rising indicators."))

        # Step 2: Rainfall receded to normal, water receding but still anomalous -> S1
        t2 = start_time + timedelta(minutes=10)
        obs_2 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 2, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2 - timedelta(minutes=4), value=8.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 2, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2, value=8.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 2, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t2 - timedelta(minutes=4), value=1.45, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 2, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t2, value=1.42, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 2, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2 - timedelta(minutes=4), value=35.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 2, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2, value=35.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=2, timestamp=t2, observations=obs_2, expected_state=StateLevel.S1, description="Step 2: Receding trends de-escalating S2 to S1."))

        # Step 3: Complete return to baseline normal (rainfall 8.0, water 1.0, soil 35.0 stable) -> S0
        t3 = start_time + timedelta(minutes=15)
        obs_3 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 3, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3 - timedelta(minutes=4), value=8.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", 3, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3, value=8.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 3, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t3 - timedelta(minutes=4), value=1.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", 3, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t3, value=1.0, unit="m").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 3, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3 - timedelta(minutes=4), value=35.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", 3, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3, value=35.0, unit="%").to_observation(),
        ]
        steps.append(ReplayStep(step_number=3, timestamp=t3, observations=obs_3, expected_state=StateLevel.S0, description="Step 3: Return to stable baseline S0."))

        return steps

    @classmethod
    def create_sensor_degraded_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 4: Telemetry containing degraded observations.

        Verifies that existing QualityEvaluator marks low quality_score observations
        as DEGRADED and that the pipeline handles them cleanly.
        """
        steps: list[ReplayStep] = []
        for step_idx in range(1, 4):
            step_time = start_time + timedelta(minutes=5 * step_idx)
            t_m2 = step_time - timedelta(minutes=4)
            t_0 = step_time

            obs_list: list[Observation] = [
                # Valid rainfall observations
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", step_idx, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t_m2, value=8.0, unit="mm/hr", quality="VALID").to_observation(),
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", step_idx, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t_0, value=8.0, unit="mm/hr", quality="VALID").to_observation(),
                # Degraded water level observations (quality="DEGRADED", score=0.50 < 0.80)
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "water_deg", step_idx, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t_m2, value=1.0, unit="m", quality="DEGRADED").to_observation(),
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "water_deg", step_idx, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t_0, value=1.0, unit="m", quality="DEGRADED").to_observation(),
                # Valid soil moisture observations
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", step_idx, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t_m2, value=35.0, unit="%", quality="VALID").to_observation(),
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "soil", step_idx, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t_0, value=35.0, unit="%", quality="VALID").to_observation(),
            ]

            steps.append(
                ReplayStep(
                    step_number=step_idx,
                    timestamp=step_time,
                    observations=obs_list,
                    expected_state=None,  # Not constrained to fixed state
                    description=f"Step {step_idx}: Telemetry with degraded water_level observations (quality_score=0.50).",
                )
            )
        return steps

    @classmethod
    def create_sensor_missing_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 5: Telemetry with one canonical parameter omitted.

        Omit soil_moisture from all steps. Verifies that EvidenceAggregator reports
        missing parameter, coverage_ratio < 1.0, and pipeline continues.
        """
        steps: list[ReplayStep] = []
        for step_idx in range(1, 4):
            step_time = start_time + timedelta(minutes=5 * step_idx)
            t_m2 = step_time - timedelta(minutes=4)
            t_0 = step_time

            obs_list: list[Observation] = [
                # Only rainfall and water_level, soil_moisture omitted
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", step_idx, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t_m2, value=8.0, unit="mm/hr").to_observation(),
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "rain", step_idx, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t_0, value=8.0, unit="mm/hr").to_observation(),
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", step_idx, 0), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t_m2, value=1.0, unit="m").to_observation(),
                ScenarioObservation(observation_id=deterministic_uuid(site_id, "water", step_idx, 1), site_id=site_id, parameter=ParameterType.WATER_LEVEL, timestamp=t_0, value=1.0, unit="m").to_observation(),
            ]

            steps.append(
                ReplayStep(
                    step_number=step_idx,
                    timestamp=step_time,
                    observations=obs_list,
                    expected_state=None,
                    description=f"Step {step_idx}: Telemetry with soil_moisture omitted (coverage=2/3).",
                )
            )
        return steps

    @classmethod
    def create_landslide_escalating_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 6 (LS_ESCALATING): Landslide geotechnical escalation sequence S1 -> S2 -> S3 -> S4 -> S5.

        Demonstrates that multi-sensor evidence aggregation across rainfall, soil_moisture,
        ground_tilt, and ground_displacement deterministically tracks slope instability.
        """
        steps: list[ReplayStep] = []

        # Step 1: Early deviation -> 1 channel rising (ground_tilt 0.50 -> 0.55 deg) -> S1
        t1 = start_time + timedelta(minutes=5)
        obs_1 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 1, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1 - timedelta(minutes=4), value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 1, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1, value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 1, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1 - timedelta(minutes=4), value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 1, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1, value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t1 - timedelta(minutes=4), value=0.50, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t1, value=0.55, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1 - timedelta(minutes=4), value=1.0, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1, value=1.0, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=1, timestamp=t1, observations=obs_1, expected_state=StateLevel.S1, description="Step 1: Ground tilt initial trend deviation triggering S1."))

        # Step 2: Multiple rising channels -> ground_tilt (0.55 -> 0.62) and ground_displacement (1.00 -> 1.08) -> S2
        t2 = start_time + timedelta(minutes=10)
        obs_2 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 2, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2 - timedelta(minutes=4), value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 2, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2, value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 2, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2 - timedelta(minutes=4), value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 2, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2, value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t2 - timedelta(minutes=4), value=0.55, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t2, value=0.62, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2 - timedelta(minutes=4), value=1.00, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2, value=1.08, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=2, timestamp=t2, observations=obs_2, expected_state=StateLevel.S2, description="Step 2: Dual geotechnical indicators rising triggering S2."))

        # Step 3: Soil moisture + tilt anomalous with displacement rising (2 anom params, 3 rising params, anom_count=2 < 4) -> S3
        t3 = start_time + timedelta(minutes=15)
        obs_3 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 3, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3 - timedelta(minutes=4), value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 3, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3, value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 3, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3 - timedelta(minutes=4), value=33.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 3, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3, value=36.5, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t3 - timedelta(minutes=4), value=0.65, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t3, value=0.72, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3 - timedelta(minutes=4), value=1.08, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3, value=1.15, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=3, timestamp=t3, observations=obs_3, expected_state=StateLevel.S3, description="Step 3: Concurrent soil moisture and tilt anomalies triggering S3."))

        # Step 4: 3 channels anomalous (rain, soil, tilt) with 3 rising channels -> S4
        t4 = start_time + timedelta(minutes=20)
        obs_4 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 4, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t4 - timedelta(minutes=4), value=7.2, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 4, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t4, value=7.8, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 4, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t4 - timedelta(minutes=4), value=36.5, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 4, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t4, value=38.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 4, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t4 - timedelta(minutes=4), value=0.72, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 4, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t4, value=0.75, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 4, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t4 - timedelta(minutes=4), value=1.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 4, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t4, value=1.20, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=4, timestamp=t4, observations=obs_4, expected_state=StateLevel.S4, description="Step 4: Three anomalous channels triggering S4 elevated concentration."))

        # Step 5: Multi-sensor escalation across all 4 monitored channels including ground displacement and slope tilt -> S5
        t5 = start_time + timedelta(minutes=25)
        obs_5 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 5, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t5 - timedelta(minutes=4), value=8.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 5, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t5, value=9.5, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 5, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t5 - timedelta(minutes=4), value=38.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 5, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t5, value=42.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 5, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t5 - timedelta(minutes=4), value=0.75, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 5, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t5, value=0.85, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 5, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t5 - timedelta(minutes=4), value=1.80, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 5, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t5, value=2.20, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=5, timestamp=t5, observations=obs_5, expected_state=StateLevel.S5, description="Step 5: Multi-sensor acute escalation across all 4 channels triggering S5."))

        return steps

    @classmethod
    def create_landslide_recovering_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 7 (LS_RECOVERING): Controlled Landslide slope de-escalation S2 -> S1 -> S0."""
        steps: list[ReplayStep] = []

        # Step 1: Dual indicators rising -> S2
        t1 = start_time + timedelta(minutes=5)
        obs_1 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 1, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1 - timedelta(minutes=4), value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 1, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t1, value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 1, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1 - timedelta(minutes=4), value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 1, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t1, value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t1 - timedelta(minutes=4), value=0.55, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t1, value=0.62, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1 - timedelta(minutes=4), value=1.00, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1, value=1.08, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=1, timestamp=t1, observations=obs_1, expected_state=StateLevel.S2, description="Step 1: Elevated S2 state with multiple geotechnical indicators rising."))

        # Step 2: Tilt mildly rising but displacement stable -> S1
        t2 = start_time + timedelta(minutes=10)
        obs_2 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 2, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2 - timedelta(minutes=4), value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 2, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t2, value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 2, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2 - timedelta(minutes=4), value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 2, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t2, value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t2 - timedelta(minutes=4), value=0.55, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t2, value=0.58, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2 - timedelta(minutes=4), value=1.00, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2, value=1.00, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=2, timestamp=t2, observations=obs_2, expected_state=StateLevel.S1, description="Step 2: Stabilizing indicators de-escalating S2 to S1."))

        # Step 3: Complete return to baseline normal -> S0
        t3 = start_time + timedelta(minutes=15)
        obs_3 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 3, 0), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3 - timedelta(minutes=4), value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_rain", 3, 1), site_id=site_id, parameter=ParameterType.RAINFALL, timestamp=t3, value=5.0, unit="mm/hr").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 3, 0), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3 - timedelta(minutes=4), value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_soil", 3, 1), site_id=site_id, parameter=ParameterType.SOIL_MOISTURE, timestamp=t3, value=30.0, unit="%").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t3 - timedelta(minutes=4), value=0.50, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_tilt", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_TILT, timestamp=t3, value=0.50, unit="deg").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3 - timedelta(minutes=4), value=1.00, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "ls_disp", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3, value=1.00, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=3, timestamp=t3, observations=obs_3, expected_state=StateLevel.S0, description="Step 3: Complete return to normal baseline slope stability S0."))

        return steps

    @classmethod
    def create_earthquake_escalating_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 8 (EQ_ESCALATING): Seismic motion escalation sequence S1 -> S2 -> S3 -> S4 -> S5.

        Demonstrates that multi-sensor evidence aggregation across ground_acceleration,
        seismic_vibration, and ground_displacement deterministically tracks seismic excitation.
        """
        steps: list[ReplayStep] = []

        # Step 1: Early vibration trend deviation (vibration 0.50 -> 0.55 mm/s, change 0.05 > 0.01) -> S1
        t1 = start_time + timedelta(minutes=5)
        obs_1 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t1 - timedelta(minutes=4), value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t1, value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 1, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t1 - timedelta(minutes=4), value=0.50, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 1, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t1, value=0.55, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1 - timedelta(minutes=4), value=0.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1, value=0.20, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=1, timestamp=t1, observations=obs_1, expected_state=StateLevel.S1, description="Step 1: Localized seismic vibration trend deviation triggering S1."))

        # Step 2: Dual rising channels (vibration 0.55 -> 0.62 mm/s, displacement 0.20 -> 0.23 mm) -> S2
        t2 = start_time + timedelta(minutes=10)
        obs_2 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t2 - timedelta(minutes=4), value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t2, value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 2, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t2 - timedelta(minutes=4), value=0.55, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 2, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t2, value=0.62, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2 - timedelta(minutes=4), value=0.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2, value=0.23, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=2, timestamp=t2, observations=obs_2, expected_state=StateLevel.S2, description="Step 2: Multi-sensor seismic motion deviation across 2 channels triggering S2."))

        # Step 3: Concurrent acceleration and vibration anomalies (2 anom params, 2 rising params, anom_count=2 < 4) -> S3
        t3 = start_time + timedelta(minutes=15)
        obs_3 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t3 - timedelta(minutes=4), value=0.015, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t3, value=0.023, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 3, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t3 - timedelta(minutes=4), value=0.65, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 3, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t3, value=0.75, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3 - timedelta(minutes=4), value=0.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3, value=0.24, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=3, timestamp=t3, observations=obs_3, expected_state=StateLevel.S3, description="Step 3: Concurrent ground acceleration and vibration anomalies triggering S3."))

        # Step 4: 3 channels anomalous (acc, vib, disp) with anom_count=4 < 5 -> S4
        t4 = start_time + timedelta(minutes=20)
        obs_4 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 4, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t4 - timedelta(minutes=4), value=0.015, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 4, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t4, value=0.024, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 4, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t4 - timedelta(minutes=4), value=0.72, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 4, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t4, value=0.80, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 4, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t4 - timedelta(minutes=4), value=0.25, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 4, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t4, value=0.32, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=4, timestamp=t4, observations=obs_4, expected_state=StateLevel.S4, description="Step 4: All 3 channels anomalous triggering S4 high motion concentration."))

        # Step 5: Acute multi-channel motion excitation across all 3 channels (anom_count=6 >= 5) -> S5
        t5 = start_time + timedelta(minutes=25)
        obs_5 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 5, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t5 - timedelta(minutes=4), value=0.022, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 5, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t5, value=0.030, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 5, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t5 - timedelta(minutes=4), value=0.80, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 5, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t5, value=0.95, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 5, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t5 - timedelta(minutes=4), value=0.32, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 5, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t5, value=0.40, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=5, timestamp=t5, observations=obs_5, expected_state=StateLevel.S5, description="Step 5: Acute multi-channel seismic excitation across all 3 channels triggering S5."))

        return steps

    @classmethod
    def create_earthquake_recovering_scenario(
        cls,
        site_id: str,
        start_time: datetime,
    ) -> list[ReplayStep]:
        """Scenario 9 (EQ_RECOVERING): Controlled Seismic motion de-escalation S2 -> S1 -> S0."""
        steps: list[ReplayStep] = []

        # Step 1: Dual indicators rising -> S2
        t1 = start_time + timedelta(minutes=5)
        obs_1 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t1 - timedelta(minutes=4), value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t1, value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 1, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t1 - timedelta(minutes=4), value=0.55, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 1, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t1, value=0.62, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 1, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1 - timedelta(minutes=4), value=0.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 1, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t1, value=0.23, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=1, timestamp=t1, observations=obs_1, expected_state=StateLevel.S2, description="Step 1: Elevated S2 state with multi-sensor ground motion deviation."))

        # Step 2: Vibration mildly rising, others stable -> S1
        t2 = start_time + timedelta(minutes=10)
        obs_2 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t2 - timedelta(minutes=4), value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t2, value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 2, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t2 - timedelta(minutes=4), value=0.55, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 2, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t2, value=0.58, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 2, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2 - timedelta(minutes=4), value=0.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 2, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t2, value=0.20, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=2, timestamp=t2, observations=obs_2, expected_state=StateLevel.S1, description="Step 2: Attenuating seismic motion de-escalating S2 to S1."))

        # Step 3: Complete return to baseline normal seismic activity -> S0
        t3 = start_time + timedelta(minutes=15)
        obs_3 = [
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t3 - timedelta(minutes=4), value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_acc", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_ACCELERATION, timestamp=t3, value=0.010, unit="g").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 3, 0), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t3 - timedelta(minutes=4), value=0.50, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_vib", 3, 1), site_id=site_id, parameter=ParameterType.SEISMIC_VIBRATION, timestamp=t3, value=0.50, unit="mm/s").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 3, 0), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3 - timedelta(minutes=4), value=0.20, unit="mm").to_observation(),
            ScenarioObservation(observation_id=deterministic_uuid(site_id, "eq_disp", 3, 1), site_id=site_id, parameter=ParameterType.GROUND_DISPLACEMENT, timestamp=t3, value=0.20, unit="mm").to_observation(),
        ]
        steps.append(ReplayStep(step_number=3, timestamp=t3, observations=obs_3, expected_state=StateLevel.S0, description="Step 3: Complete return to nominal baseline ground motion S0."))

        return steps
