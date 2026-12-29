"""Unit and scenario tests for the Virtual Sensor Simulator."""

from datetime import datetime, timedelta, timezone
import random
from uuid import UUID
from backend.app.models.observation import Observation, ParameterType
from simulator.config import SimulatorConfig
from simulator.scenarios.normal import NormalScenario
from simulator.sensors.rainfall import RainfallSensor
from simulator.sensors.soil_moisture import SoilMoistureSensor
from simulator.sensors.water_level import WaterLevelSensor


def test_1_rainfall_sensor_produces_valid_values() -> None:
    """1. Verify rainfall sensor generates non-negative values within baseline range."""
    sensor = RainfallSensor(base_rate=1.5, variance=0.5)
    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    readings = [sensor.generate_reading(now, rng) for _ in range(20)]
    for r in readings:
        assert r.parameter == ParameterType.RAINFALL
        assert r.unit == "mm/hr"
        assert r.value >= 0.0
        assert 0.0 <= r.value <= 5.0
        assert r.quality_score == 0.98
        assert r.reliability_score == 0.95


def test_2_water_level_sensor_produces_valid_values() -> None:
    """2. Verify water level sensor produces stable positive values."""
    sensor = WaterLevelSensor(base_level=1.85, variance=0.05)
    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    readings = [sensor.generate_reading(now, rng) for _ in range(20)]
    for r in readings:
        assert r.parameter == ParameterType.WATER_LEVEL
        assert r.unit == "m"
        assert 1.5 <= r.value <= 2.2


def test_3_soil_moisture_sensor_produces_valid_values() -> None:
    """3. Verify soil moisture sensor produces valid percentage values."""
    sensor = SoilMoistureSensor(base_saturation=32.0, variance=1.0)
    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    readings = [sensor.generate_reading(now, rng) for _ in range(20)]
    for r in readings:
        assert r.parameter == ParameterType.SOIL_MOISTURE
        assert r.unit == "%"
        assert 0.0 <= r.value <= 100.0
        assert 25.0 <= r.value <= 40.0


def test_4_generated_observations_validate_against_canonical_schema() -> None:
    """4. Verify that generated observations strictly validate as canonical Observation instances."""
    scenario = NormalScenario(seed=42)
    observations = scenario.run(steps=3)

    assert len(observations) == 9
    for obs in observations:
        assert isinstance(obs, Observation)
        assert obs.parameter in {ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE}
        assert obs.value >= 0.0
        assert obs.received_at.tzinfo == timezone.utc
        assert obs.timestamp.tzinfo == timezone.utc


def test_5_uuids_are_valid_and_unique() -> None:
    """5. Verify all generated observation UUIDs are valid and strictly unique."""
    scenario = NormalScenario(seed=42)
    observations = scenario.run(steps=10)

    uuids = [obs.observation_id for obs in observations]
    assert len(uuids) == 30
    assert len(set(uuids)) == 30  # Every UUID must be unique
    for u in uuids:
        assert isinstance(u, UUID)


def test_6_simulation_timestamps_advance_by_time_step() -> None:
    """6. Verify simulation clock advances precisely according to configured time_step."""
    start_time = datetime(2026, 9, 1, 10, 0, 0, tzinfo=timezone.utc)
    time_step_sec = 120
    scenario = NormalScenario(seed=42, start_time=start_time, time_step_seconds=time_step_sec)

    step_0_obs = scenario.step()
    assert all(o.timestamp == start_time for o in step_0_obs)

    step_1_obs = scenario.step()
    expected_step_1_time = start_time + timedelta(seconds=time_step_sec)
    assert all(o.timestamp == expected_step_1_time for o in step_1_obs)

    step_2_obs = scenario.step()
    expected_step_2_time = start_time + timedelta(seconds=time_step_sec * 2)
    assert all(o.timestamp == expected_step_2_time for o in step_2_obs)


def test_7_seed_determinism_reproduces_sensor_values_and_timestamps() -> None:
    """7. Verify identical seed reproduces exact sensor values and simulation timestamps.

    Per determinism specification: observation_id (unique UUID) and received_at
    (wall-clock) are runtime-unique, while values and simulation timestamps are reproducible.
    """
    start_time = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    run1 = NormalScenario(seed=12345, start_time=start_time).run(steps=5)
    run2 = NormalScenario(seed=12345, start_time=start_time).run(steps=5)

    assert len(run1) == len(run2) == 15
    for obs1, obs2 in zip(run1, run2, strict=True):
        assert obs1.parameter == obs2.parameter
        assert obs1.sensor_id == obs2.sensor_id
        assert obs1.site_id == obs2.site_id
        assert obs1.source_id == obs2.source_id
        assert obs1.unit == obs2.unit
        assert obs1.value == obs2.value
        assert obs1.timestamp == obs2.timestamp
        # observation_id and received_at are runtime-unique
        assert obs1.observation_id != obs2.observation_id


def test_8_different_seeds_produce_different_values() -> None:
    """8. Verify different seeds produce different sensor reading values."""
    start_time = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    run1 = NormalScenario(seed=111, start_time=start_time).run(steps=5)
    run2 = NormalScenario(seed=999, start_time=start_time).run(steps=5)

    values1 = [o.value for o in run1]
    values2 = [o.value for o in run2]
    assert values1 != values2


def test_9_normal_scenario_produces_all_three_sensors_per_tick() -> None:
    """9. Verify every scenario clock tick generates synchronized readings for all 3 sensor types."""
    scenario = NormalScenario(seed=42)
    step_obs = scenario.step()

    assert len(step_obs) == 3
    parameters = {o.parameter for o in step_obs}
    assert parameters == {
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    }


def test_10_sensor_metadata_correctly_populated() -> None:
    """10. Verify sensor metadata fields and coordinates are accurately populated."""
    config = SimulatorConfig(site_id="SITE-DELTA", source_id="SIM", latitude=13.0, longitude=80.0)
    scenario = NormalScenario(config=config, seed=42)
    step_obs = scenario.step()

    for obs in step_obs:
        assert obs.site_id == "SITE-DELTA"
        assert obs.source_id == "SIM"
        assert obs.latitude == 13.0
        assert obs.longitude == 80.0
        assert "sensor_type" in obs.metadata


def test_11_no_simulator_specific_fields_leak_into_observation() -> None:
    """11. Verify output observations contain only canonical fields defined in Observation schema."""
    scenario = NormalScenario(seed=42)
    obs = scenario.step()[0]

    obs_dict = obs.model_dump()
    canonical_keys = {
        "observation_id",
        "timestamp",
        "received_at",
        "site_id",
        "source_id",
        "sensor_id",
        "parameter",
        "value",
        "unit",
        "quality_score",
        "reliability_score",
        "latitude",
        "longitude",
        "metadata",
    }
    assert set(obs_dict.keys()) == canonical_keys


def test_12_simulator_does_not_contain_analytical_logic() -> None:
    """12. Verify simulator modules contain no analytical, anomaly, or state detection code."""
    import ast
    import simulator.adapters.observation_adapter as adapter_mod
    import simulator.scenarios.normal as normal_mod
    import simulator.sensors.base as base_sensor_mod

    forbidden_terms = {"anomaly", "risk_score", "action_window", "s0", "s1", "predict"}

    for mod in [base_sensor_mod, normal_mod, adapter_mod]:
        with open(mod.__file__, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=mod.__file__)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for term in forbidden_terms:
                    assert term not in node.name.lower(), f"Forbidden analytical construct '{term}' in {mod.__name__}.{node.name}"
