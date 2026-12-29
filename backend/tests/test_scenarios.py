"""Comprehensive tests for PRE-SHIELD Phase 3C Controlled Flood Scenario Engine."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID
import pytest
from sqlalchemy.orm import Session
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.observation_repository import ObservationRepository
from simulator.adapters.client import HttpTelemetryClient
from simulator.config import SimulatorConfig
from simulator.scenarios import (
    SCENARIOS,
    BaseScenario,
    ConflictingEvidenceScenario,
    DevelopingFloodScenario,
    EarlyAnomalyScenario,
    NormalScenario,
    RapidEscalationScenario,
    RecoveryScenario,
    SensorFailureScenario,
    get_scenario,
)


def test_1_normal_scenario_still_works() -> None:
    """1. Verify NormalScenario still produces stable baseline canonical observations."""
    scenario = NormalScenario(seed=42)
    obs = scenario.run(steps=5)

    assert len(obs) == 15
    for o in obs:
        assert isinstance(o, Observation)
        assert o.value >= 0.0

    # Values remain in stable baseline range
    rain_vals = [o.value for o in obs if o.parameter == ParameterType.RAINFALL]
    water_vals = [o.value for o in obs if o.parameter == ParameterType.WATER_LEVEL]
    soil_vals = [o.value for o in obs if o.parameter == ParameterType.SOIL_MOISTURE]

    assert all(0.5 <= v <= 3.0 for v in rain_vals)
    assert all(1.6 <= v <= 2.1 for v in water_vals)
    assert all(28.0 <= v <= 36.0 for v in soil_vals)


def test_2_early_anomaly_produces_gradual_increasing_pattern() -> None:
    """2. Verify EarlyAnomalyScenario produces a gradual upward pattern across steps."""
    scenario = EarlyAnomalyScenario(seed=42)
    obs = scenario.run(steps=6)

    # Group readings by parameter
    rain_by_step = [o.value for o in obs if o.parameter == ParameterType.RAINFALL]
    water_by_step = [o.value for o in obs if o.parameter == ParameterType.WATER_LEVEL]
    soil_by_step = [o.value for o in obs if o.parameter == ParameterType.SOIL_MOISTURE]

    assert len(rain_by_step) == 6
    assert len(water_by_step) == 6
    assert len(soil_by_step) == 6

    # Later values should generally be greater than earlier values
    assert rain_by_step[-1] > rain_by_step[0]
    assert water_by_step[-1] > water_by_step[0]
    assert soil_by_step[-1] > soil_by_step[0]

    # Average trend is strictly positive
    assert (rain_by_step[-1] - rain_by_step[0]) / 5 > 0.4
    assert (water_by_step[-1] - water_by_step[0]) / 5 > 0.02
    assert (soil_by_step[-1] - soil_by_step[0]) / 5 > 1.0


def test_3_developing_flood_produces_sustained_worsening_behavior() -> None:
    """3. Verify DevelopingFloodScenario produces sustained elevated and worsening values."""
    scenario = DevelopingFloodScenario(seed=42)
    obs = scenario.run(steps=6)

    rain_by_step = [o.value for o in obs if o.parameter == ParameterType.RAINFALL]
    water_by_step = [o.value for o in obs if o.parameter == ParameterType.WATER_LEVEL]
    soil_by_step = [o.value for o in obs if o.parameter == ParameterType.SOIL_MOISTURE]

    # Sustained elevated rainfall
    assert all(v >= 3.0 for v in rain_by_step)
    assert rain_by_step[-1] > rain_by_step[0]

    # Steeper water level rise than baseline
    assert water_by_step[-1] > water_by_step[0] + 0.8
    assert water_by_step[-1] >= 2.5

    # High soil saturation
    assert soil_by_step[-1] > soil_by_step[0] + 15.0


def test_4_rapid_escalation_changes_faster_than_developing_flood() -> None:
    """4. Verify RapidEscalationScenario escalates faster than DevelopingFloodScenario."""
    config = SimulatorConfig(seed=42)
    steps = 5

    dev_flood = DevelopingFloodScenario(config=config, seed=42)
    rapid_esc = RapidEscalationScenario(config=config, seed=42)

    dev_obs = dev_flood.run(steps=steps)
    rapid_obs = rapid_esc.run(steps=steps)

    dev_water = [o.value for o in dev_obs if o.parameter == ParameterType.WATER_LEVEL]
    rapid_water = [o.value for o in rapid_obs if o.parameter == ParameterType.WATER_LEVEL]

    dev_rain = [o.value for o in dev_obs if o.parameter == ParameterType.RAINFALL]
    rapid_rain = [o.value for o in rapid_obs if o.parameter == ParameterType.RAINFALL]

    dev_water_rate = (dev_water[-1] - dev_water[0]) / (steps - 1)
    rapid_water_rate = (rapid_water[-1] - rapid_water[0]) / (steps - 1)

    dev_rain_rate = (dev_rain[-1] - dev_rain[0]) / (steps - 1)
    rapid_rain_rate = (rapid_rain[-1] - rapid_rain[0]) / (steps - 1)

    assert rapid_water_rate > dev_water_rate * 1.5
    assert rapid_rain_rate > dev_rain_rate * 1.5


def test_5_recovery_contains_worsening_then_recovery_phase() -> None:
    """5. Verify RecoveryScenario contains worsening followed by observable recovery."""
    scenario = RecoveryScenario(seed=42, peak_step=4)
    obs = scenario.run(steps=10)

    rain_by_step = [o.value for o in obs if o.parameter == ParameterType.RAINFALL]
    water_by_step = [o.value for o in obs if o.parameter == ParameterType.WATER_LEVEL]

    assert len(rain_by_step) == 10
    assert len(water_by_step) == 10

    # Phase A: Worsening up to peak_step (step 4)
    assert rain_by_step[4] > rain_by_step[0] + 5.0
    assert water_by_step[4] > water_by_step[0] + 0.6

    # Phase B: Recovery after peak_step (step 5 to 9)
    # Rainfall drops dramatically
    assert rain_by_step[-1] < rain_by_step[4] * 0.4
    # Water level recedes
    assert water_by_step[-1] < water_by_step[4]


def test_6_sensor_failure_follows_documented_representation() -> None:
    """6. Verify SensorFailureScenario represents degradation and dropout without schema changes."""
    scenario = SensorFailureScenario(seed=42, degrade_step=2, dropout_step=3)

    # Step 0: Normal
    step_0 = scenario.step()
    assert len(step_0) == 3
    water_0 = next(o for o in step_0 if o.parameter == ParameterType.WATER_LEVEL)
    assert water_0.quality_score == 0.98
    assert water_0.reliability_score == 0.95

    # Step 1: Normal
    step_1 = scenario.step()
    assert len(step_1) == 3

    # Step 2: Degraded scores for water_level sensor
    step_2 = scenario.step()
    assert len(step_2) == 3
    water_2 = next(o for o in step_2 if o.parameter == ParameterType.WATER_LEVEL)
    assert water_2.quality_score == 0.15
    assert water_2.reliability_score == 0.20

    # Step 3: Dropout (water_level sensor is missing/omitted)
    step_3 = scenario.step()
    assert len(step_3) == 2
    params_step_3 = {o.parameter for o in step_3}
    assert ParameterType.WATER_LEVEL not in params_step_3
    assert ParameterType.RAINFALL in params_step_3
    assert ParameterType.SOIL_MOISTURE in params_step_3

    # Step 4: Continued dropout
    step_4 = scenario.step()
    assert len(step_4) == 2
    assert all(o.parameter != ParameterType.WATER_LEVEL for o in step_4)


def test_7_conflicting_evidence_produces_inconsistent_patterns() -> None:
    """7. Verify ConflictingEvidenceScenario generates directionally conflicting sensor readings."""
    scenario = ConflictingEvidenceScenario(seed=42)
    obs = scenario.run(steps=5)

    rain_by_step = [o.value for o in obs if o.parameter == ParameterType.RAINFALL]
    water_by_step = [o.value for o in obs if o.parameter == ParameterType.WATER_LEVEL]
    soil_by_step = [o.value for o in obs if o.parameter == ParameterType.SOIL_MOISTURE]

    # Rainfall and soil moisture escalate
    assert rain_by_step[-1] > rain_by_step[0] + 5.0
    assert soil_by_step[-1] > soil_by_step[0] + 10.0

    # Water level conflicts: remains low and flat or slightly declining
    assert water_by_step[-1] <= water_by_step[0] + 0.05
    assert water_by_step[-1] < 1.6  # Below typical normal river stage


def test_8_all_observations_validate_against_canonical_contract() -> None:
    """8. Verify all 7 scenarios produce valid canonical Observation objects."""
    for name, scenario_cls in SCENARIOS.items():
        scenario = scenario_cls(seed=42)
        obs_list = scenario.run(steps=3)
        assert len(obs_list) >= 6  # At least 6 observations (accounting for sensor failure)

        for obs in obs_list:
            assert isinstance(obs, Observation)
            assert isinstance(obs.observation_id, UUID)
            assert obs.timestamp.tzinfo is not None
            assert obs.received_at.tzinfo is not None
            assert 0.0 <= obs.quality_score <= 1.0
            assert 0.0 <= obs.reliability_score <= 1.0
            assert obs.parameter in {ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE}


def test_9_simulation_timestamps_advance_by_time_step() -> None:
    """9. Verify simulation clock advances strictly by time_step across scenarios."""
    start_time = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    time_step = 120

    for name, scenario_cls in SCENARIOS.items():
        scenario = scenario_cls(seed=42, start_time=start_time, time_step_seconds=time_step)
        for step_idx in range(4):
            expected_time = start_time + timedelta(seconds=time_step * step_idx)
            step_obs = scenario.step()
            for o in step_obs:
                assert o.timestamp == expected_time


def test_10_seed_determinism_reproduces_sensor_values_and_timestamps() -> None:
    """10. Verify identical seed reproduces identical sensor values and timestamps."""
    for name, scenario_cls in SCENARIOS.items():
        run1 = scenario_cls(seed=123).run(steps=4)
        run2 = scenario_cls(seed=123).run(steps=4)

        assert len(run1) == len(run2)
        for o1, o2 in zip(run1, run2, strict=True):
            assert o1.parameter == o2.parameter
            assert o1.sensor_id == o2.sensor_id
            assert o1.value == o2.value
            assert o1.timestamp == o2.timestamp
            assert o1.quality_score == o2.quality_score
            assert o1.reliability_score == o2.reliability_score


def test_11_different_seeds_produce_different_values() -> None:
    """11. Verify different seeds produce different randomized values."""
    for name, scenario_cls in SCENARIOS.items():
        run1 = scenario_cls(seed=111).run(steps=4)
        run2 = scenario_cls(seed=999).run(steps=4)

        assert len(run1) == len(run2)
        # At least one sensor value should differ due to randomized variance
        diffs = [abs(o1.value - o2.value) for o1, o2 in zip(run1, run2, strict=True)]
        assert any(d > 0.0001 for d in diffs), f"Scenario {name} had identical values across seeds"


def test_12_observation_ids_remain_valid_uuids_and_unique() -> None:
    """12. Verify observation IDs remain valid and strictly unique across executions."""
    all_uuids: set[UUID] = set()
    total_count = 0

    for name, scenario_cls in SCENARIOS.items():
        scenario = scenario_cls(seed=42)
        obs = scenario.run(steps=3)
        total_count += len(obs)
        for o in obs:
            assert isinstance(o.observation_id, UUID)
            all_uuids.add(o.observation_id)

    assert len(all_uuids) == total_count


def test_13_sensor_metadata_remains_correct() -> None:
    """13. Verify sensor metadata contains appropriate physical metadata."""
    for name, scenario_cls in SCENARIOS.items():
        obs = scenario_cls(seed=42).run(steps=2)
        for o in obs:
            assert isinstance(o.metadata, dict)
            assert "sensor_type" in o.metadata


def test_14_no_simulator_specific_fields_in_observation() -> None:
    """14. Verify Observation model forbids simulator-specific or analytical fields."""
    forbidden_fields = {
        "scenario",
        "scenario_name",
        "flood_state",
        "anomaly_score",
        "risk_score",
        "failure_reason",
        "conflict_score",
        "prediction",
        "probability",
    }
    model_fields = set(Observation.model_fields.keys())
    intersection = forbidden_fields & model_fields
    assert len(intersection) == 0, f"Forbidden fields leaked into Observation: {intersection}"


def test_15_api_compatibility_developing_flood(client: Any, db_session: Session) -> None:
    """15. Integration Test: DevelopingFloodScenario -> HttpTelemetryClient -> FastAPI -> Database.

    Runs 5 steps = 15 observations.
    Verifies 5 HTTP batch requests, 15 accepted, 15 persisted in database.
    """
    config = SimulatorConfig(
        site_id="SITE-DEV-FLOOD",
        source_id="SIM",
        seed=42,
    )
    scenario = DevelopingFloodScenario(config=config)
    http_telemetry = HttpTelemetryClient(base_url="http://testserver", client=client)

    total_generated = 0
    total_accepted = 0

    for step_idx in range(1, 6):
        batch = scenario.step()
        assert len(batch) == 3
        total_generated += len(batch)

        result = http_telemetry.send_batch(batch)
        assert result["status"] == "accepted"
        assert result["count"] == 3
        total_accepted += result["count"]

    assert total_generated == 15
    assert total_accepted == 15

    # Verify database persistence via repository
    repo = ObservationRepository(db_session)
    persisted = repo.get_by_site_id("SITE-DEV-FLOOD", limit=100)
    assert len(persisted) == 15

    # Verify counts by parameter
    rainfall_count = sum(1 for o in persisted if o.parameter == "rainfall")
    water_count = sum(1 for o in persisted if o.parameter == "water_level")
    soil_count = sum(1 for o in persisted if o.parameter == "soil_moisture")

    assert rainfall_count == 5
    assert water_count == 5
    assert soil_count == 5


def test_16_database_isolation_across_all_scenarios() -> None:
    """16. Verify no scenario module imports SQLAlchemy or database libraries directly."""
    import ast
    import glob

    scenario_files = glob.glob("simulator/scenarios/**/*.py", recursive=True)
    assert len(scenario_files) >= 8

    forbidden_imports = {
        "sqlalchemy",
        "psycopg",
        "psycopg2",
        "backend.app.database",
        "backend.app.services.observation_repository",
    }

    for file_path in scenario_files:
        with open(file_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=file_path)

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for forbidden in forbidden_imports:
                        assert forbidden not in alias.name, f"Forbidden import '{alias.name}' in {file_path}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    for forbidden in forbidden_imports:
                        assert forbidden not in node.module, f"Forbidden import from '{node.module}' in {file_path}"


def test_17_scenario_registry_and_factory() -> None:
    """17. Verify get_scenario factory loads all 7 scenarios correctly."""
    assert len(SCENARIOS) == 7
    for name in [
        "normal",
        "early_anomaly",
        "developing_flood",
        "rapid_escalation",
        "recovery",
        "sensor_failure",
        "conflicting_evidence",
    ]:
        instance = get_scenario(name, seed=42)
        assert isinstance(instance, BaseScenario)

    with pytest.raises(ValueError) as exc:
        get_scenario("non_existent_scenario")
    assert "Unknown scenario" in str(exc.value)
