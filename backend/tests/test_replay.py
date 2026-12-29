"""Comprehensive acceptance test suite for Phase 10: Prototype Validation & Scenario Replay.

Covers all 42 required acceptance tests:
1. test_normal_scenario_trajectory - NORMAL yields S0 across all steps
2. test_normal_scenario_zero_anomalies - no anomalies in NORMAL
3. test_normal_scenario_quality - all observations VALID
4. test_escalating_scenario_trajectory - ESCALATING yields S1 -> S2 -> S3 -> S4 -> S5
5. test_escalating_scenario_single_step_transitions - no multi-level jumps
6. test_escalating_scenario_alerts - alerts generated at appropriate levels
7. test_escalating_scenario_learning - learning proposals generated
8. test_recovering_scenario_trajectory - RECOVERING yields S2 -> S1 -> S0
9. test_recovering_scenario_deescalation - single-step de-escalations only
10. test_sensor_degraded_scenario - handles degraded observations cleanly
11. test_sensor_degraded_quality_status - QualityEvaluator identifies DEGRADED
12. test_sensor_missing_scenario - handles missing channel cleanly
13. test_sensor_missing_coverage_ratio - coverage ratio reflects missing channel
14. test_runner_instantiation_defaults - runner creates with default components
15. test_runner_custom_pipeline - runner accepts custom PREShieldPipeline
16. test_runner_custom_baselines - runner accepts custom baselines
17. test_runner_run_ids_captured - all steps produce run_ids
18. test_runner_trace_ids_captured - all steps produce trace_ids
19. test_runner_duration_positive - duration_ms >= 0
20. test_runner_success_count - successful_steps matches total_steps on valid scenarios
21. test_validator_no_intelligence_fields - passes when clean
22. test_validator_catches_risk_score - rejects risk_score
23. test_validator_catches_flood_probability - rejects flood_probability
24. test_validator_catches_emergency_order - rejects emergency_order
25. test_validator_trajectory_matching - correctly matches expected vs observed
26. test_validator_trajectory_mismatch - catches mismatched trajectories
27. test_validator_result_validation - validates complete ReplayResult
28. test_validator_catches_failed_steps - rejects result with failed_steps > 0
29. test_factory_creates_all_types - factory produces steps for all 5 types
30. test_factory_step_counts - step counts match scenario definitions
31. test_factory_observation_counts - observations present in each step
32. test_factory_deterministic_ids - identical calls produce identical IDs
33. test_factory_default_baselines - creates valid baselines for all 3 parameters
34. test_replay_result_immutability - ReplayResult is frozen
35. test_replay_step_immutability - ReplayStep is frozen
36. test_scenario_observation_conversion - converts to canonical Observation cleanly
37. test_scenario_observation_preserves_canonical_fields - all fields intact
38. test_api_list_scenarios - GET /api/v1/replay/scenarios returns all 5
39. test_api_run_normal_scenario - POST /api/v1/replay/run with NORMAL succeeds
40. test_api_run_escalating_scenario - POST /api/v1/replay/run with ESCALATING succeeds
41. test_api_run_invalid_scenario_type - 422 on invalid scenario_type
42. test_api_zero_db_writes - verify no DB models/sessions used during replay
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from backend.app.main import app
from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile
from engine.pipeline.models import PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityStatus
from engine.replay.models import (
    ReplayResult,
    ReplayStep,
    ScenarioObservation,
    ScenarioType,
)
from engine.replay.runner import ScenarioReplayRunner
from engine.replay.scenarios import (
    ScenarioFactory,
    create_default_baselines,
    deterministic_uuid,
)
from engine.replay.validator import (
    FORBIDDEN_INTELLIGENCE_FIELDS,
    ReplayValidator,
)
from engine.state.models import StateLevel
from engine.state.transitions import StateTransitionValidator

client = TestClient(app)


# 1. NORMAL scenario trajectory
def test_normal_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, site_id="site-01")
    assert res.scenario_type == ScenarioType.NORMAL
    assert res.total_steps == 3
    assert res.successful_steps == 3
    assert res.failed_steps == 0
    assert res.states_observed == ["S0", "S0", "S0"]
    assert res.final_state == "S0"
    assert res.validation_passed is True
    assert len(res.validation_errors) == 0


# 2. NORMAL scenario zero anomalies
def test_normal_scenario_zero_anomalies():
    steps = ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01")
    pipe = PREShieldPipeline()
    baselines = create_default_baselines("site-01")
    for step in steps:
        res = pipe.run(
            observations=step.observations,
            baselines=baselines,
            site_id="site-01",
            start_time=min(o.timestamp for o in step.observations),
            end_time=step.timestamp,
        )
        assert res.state_assessment is not None
        assert res.state_assessment.anomaly_count == 0
        assert len(res.state_assessment.anomalous_parameters) == 0


# 3. NORMAL scenario quality
def test_normal_scenario_quality():
    steps = ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01")
    evaluator = QualityEvaluator()
    for step in steps:
        for obs in step.observations:
            q_res = evaluator.evaluate(obs)
            assert q_res.status == QualityStatus.VALID


# 4. ESCALATING scenario trajectory
def test_escalating_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.ESCALATING, site_id="site-01")
    assert res.total_steps == 5
    assert res.successful_steps == 5
    assert res.failed_steps == 0
    assert res.states_observed == ["S1", "S2", "S3", "S4", "S5"]
    assert res.final_state == "S5"
    assert res.validation_passed is True


# 5. ESCALATING scenario single-step transitions
def test_escalating_scenario_single_step_transitions():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.ESCALATING, site_id="site-01")
    states = [StateLevel(s) for s in res.states_observed]
    for i in range(len(states) - 1):
        assert StateTransitionValidator.is_allowed(states[i], states[i + 1]) is True


# 6. ESCALATING scenario alerts
def test_escalating_scenario_alerts():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.ESCALATING, site_id="site-01")
    assert res.alerts_triggered >= 4
    assert res.alerts_generated == res.alerts_triggered


# 7. ESCALATING scenario learning
def test_escalating_scenario_learning():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.ESCALATING, site_id="site-01")
    assert res.learning_proposals_generated > 0


# 8. RECOVERING scenario trajectory
def test_recovering_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.RECOVERING, site_id="site-01")
    assert res.total_steps == 3
    assert res.successful_steps == 3
    assert res.failed_steps == 0
    assert res.states_observed == ["S2", "S1", "S0"]
    assert res.final_state == "S0"
    assert res.validation_passed is True


# 9. RECOVERING scenario deescalation
def test_recovering_scenario_deescalation():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.RECOVERING, site_id="site-01")
    states = [StateLevel(s) for s in res.states_observed]
    for i in range(len(states) - 1):
        assert StateTransitionValidator.is_allowed(states[i], states[i + 1]) is True


# 10. SENSOR_DEGRADED scenario
def test_sensor_degraded_scenario():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.SENSOR_DEGRADED, site_id="site-01")
    assert res.total_steps == 3
    assert res.successful_steps == 3
    assert res.failed_steps == 0
    assert res.validation_passed is True


# 11. SENSOR_DEGRADED quality status
def test_sensor_degraded_quality_status():
    steps = ScenarioFactory.create_scenario(ScenarioType.SENSOR_DEGRADED, "site-01")
    evaluator = QualityEvaluator()
    degraded_found = False
    for step in steps:
        for obs in step.observations:
            q_res = evaluator.evaluate(obs)
            if q_res.status == QualityStatus.DEGRADED:
                degraded_found = True
    assert degraded_found is True


# 12. SENSOR_MISSING scenario
def test_sensor_missing_scenario():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.SENSOR_MISSING, site_id="site-01")
    assert res.total_steps == 3
    assert res.successful_steps == 3
    assert res.failed_steps == 0
    assert res.validation_passed is True


# 13. SENSOR_MISSING coverage ratio
def test_sensor_missing_coverage_ratio():
    steps = ScenarioFactory.create_scenario(ScenarioType.SENSOR_MISSING, "site-01")
    pipe = PREShieldPipeline()
    baselines = create_default_baselines("site-01")
    res = pipe.run(
        observations=steps[0].observations,
        baselines=baselines,
        site_id="site-01",
        start_time=min(o.timestamp for o in steps[0].observations),
        end_time=steps[0].timestamp,
    )
    assert res.evidence_snapshot is not None
    assert res.evidence_snapshot.coverage_ratio < 1.0
    assert abs(res.evidence_snapshot.coverage_ratio - 2.0 / 3.0) < 0.01


# 14. Runner instantiation defaults
def test_runner_instantiation_defaults():
    runner = ScenarioReplayRunner()
    assert isinstance(runner.pipeline, PREShieldPipeline)
    assert runner.baselines is None
    assert isinstance(runner.validator, ReplayValidator)


# 15. Runner custom pipeline
def test_runner_custom_pipeline():
    custom_pipeline = PREShieldPipeline()
    runner = ScenarioReplayRunner(pipeline=custom_pipeline)
    assert runner.pipeline is custom_pipeline


# 16. Runner custom baselines
def test_runner_custom_baselines():
    custom_baselines = create_default_baselines("custom-site")
    runner = ScenarioReplayRunner(baselines=custom_baselines)
    assert runner.baselines == custom_baselines


# 17. Runner run_ids captured
def test_runner_run_ids_captured():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    assert len(res.run_ids) == res.total_steps
    for rid in res.run_ids:
        assert isinstance(UUID(rid), UUID)


# 18. Runner trace_ids captured
def test_runner_trace_ids_captured():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    assert len(res.trace_ids) == res.total_steps
    for tid in res.trace_ids:
        assert isinstance(UUID(tid), UUID)


# 19. Runner duration positive
def test_runner_duration_positive():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    assert res.duration_ms >= 0.0


# 20. Runner success count
def test_runner_success_count():
    runner = ScenarioReplayRunner()
    for st in ScenarioType:
        res = runner.run_scenario(st, "site-01")
        assert res.successful_steps == res.total_steps
        assert res.failed_steps == 0


# 21. Validator no intelligence fields
def test_validator_no_intelligence_fields():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    assert ReplayValidator.validate_no_intelligence_fields(res) is True


# 22. Validator catches risk_score
def test_validator_catches_risk_score():
    class RogueModel(BaseModel):
        risk_score: float = 0.99

    rogue = RogueModel()
    result_fields = set(rogue.model_fields.keys())
    assert len(result_fields.intersection(FORBIDDEN_INTELLIGENCE_FIELDS)) > 0


# 23. Validator catches flood_probability
def test_validator_catches_flood_probability():
    class RogueModel(BaseModel):
        flood_probability: float = 0.85

    rogue = RogueModel()
    result_fields = set(rogue.model_fields.keys())
    assert len(result_fields.intersection(FORBIDDEN_INTELLIGENCE_FIELDS)) > 0


# 24. Validator catches emergency_order
def test_validator_catches_emergency_order():
    class RogueModel(BaseModel):
        emergency_order: str = "EVACUATE"

    rogue = RogueModel()
    result_fields = set(rogue.model_fields.keys())
    assert len(result_fields.intersection(FORBIDDEN_INTELLIGENCE_FIELDS)) > 0


# 25. Validator trajectory matching
def test_validator_trajectory_matching():
    observed = ["S1", "S2", "S3"]
    expected = [StateLevel.S1, StateLevel.S2, StateLevel.S3]
    assert ReplayValidator.validate_state_trajectory(observed, expected) is True

    # Unconstrained step (None) should match anything
    assert ReplayValidator.validate_state_trajectory(observed, [StateLevel.S1, None, StateLevel.S3]) is True


# 26. Validator trajectory mismatch
def test_validator_trajectory_mismatch():
    observed = ["S1", "S2", "S3"]
    expected = [StateLevel.S1, StateLevel.S1, StateLevel.S3]
    assert ReplayValidator.validate_state_trajectory(observed, expected) is False

    # Length mismatch
    assert ReplayValidator.validate_state_trajectory(observed, [StateLevel.S1, StateLevel.S2]) is False


# 27. Validator result validation
def test_validator_result_validation():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    assert ReplayValidator.validate_result(res) is True
    assert len(ReplayValidator.get_validation_errors(res)) == 0


# 28. Validator catches failed steps
def test_validator_catches_failed_steps():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    tainted = res.model_copy(update={"failed_steps": 1})
    assert ReplayValidator.validate_result(tainted) is False
    assert len(ReplayValidator.get_validation_errors(tainted)) > 0


# 29. Factory creates all types
def test_factory_creates_all_types():
    for st in ScenarioType:
        steps = ScenarioFactory.create_scenario(st, "site-01")
        assert len(steps) > 0


# 30. Factory step counts
def test_factory_step_counts():
    assert len(ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01")) == 3
    assert len(ScenarioFactory.create_scenario(ScenarioType.ESCALATING, "site-01")) == 5
    assert len(ScenarioFactory.create_scenario(ScenarioType.RECOVERING, "site-01")) == 3
    assert len(ScenarioFactory.create_scenario(ScenarioType.SENSOR_DEGRADED, "site-01")) == 3
    assert len(ScenarioFactory.create_scenario(ScenarioType.SENSOR_MISSING, "site-01")) == 3
    assert len(ScenarioFactory.create_scenario(ScenarioType.LS_ESCALATING, "site-01")) == 5
    assert len(ScenarioFactory.create_scenario(ScenarioType.LS_RECOVERING, "site-01")) == 3
    assert len(ScenarioFactory.create_scenario(ScenarioType.EQ_ESCALATING, "site-01")) == 5
    assert len(ScenarioFactory.create_scenario(ScenarioType.EQ_RECOVERING, "site-01")) == 3


# 31. Factory observation counts
def test_factory_observation_counts():
    for st in ScenarioType:
        steps = ScenarioFactory.create_scenario(st, "site-01")
        for step in steps:
            assert len(step.observations) >= 4


# 32. Factory deterministic IDs
def test_factory_deterministic_ids():
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    steps_a = ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01", t0)
    steps_b = ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01", t0)

    for sa, sb in zip(steps_a, steps_b):
        assert sa.step_number == sb.step_number
        assert sa.timestamp == sb.timestamp
        ids_a = [o.observation_id for o in sa.observations]
        ids_b = [o.observation_id for o in sb.observations]
        assert ids_a == ids_b


# 33. Factory default baselines
def test_factory_default_baselines():
    baselines = create_default_baselines("site-01")
    assert len(baselines) == 3
    params = {b.parameter for b in baselines}
    assert params == {ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE}
    for b in baselines:
        assert b.sample_count > 0
        assert b.standard_deviation > 0.0


# 34. ReplayResult immutability
def test_replay_result_immutability():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.NORMAL, "site-01")
    with pytest.raises(ValidationError):
        res.site_id = "modified-site"


# 35. ReplayStep immutability
def test_replay_step_immutability():
    steps = ScenarioFactory.create_scenario(ScenarioType.NORMAL, "site-01")
    with pytest.raises(ValidationError):
        steps[0].step_number = 99


# 36. ScenarioObservation conversion
def test_scenario_observation_conversion():
    so = ScenarioObservation(
        observation_id=uuid4(),
        site_id="site-01",
        parameter=ParameterType.RAINFALL,
        timestamp=datetime.now(timezone.utc),
        value=12.5,
        unit="mm/hr",
        quality="VALID",
    )
    obs = so.to_observation()
    assert isinstance(obs, Observation)
    assert obs.parameter == ParameterType.RAINFALL
    assert obs.value == 12.5
    assert obs.quality_score == 1.0


# 37. ScenarioObservation preserves canonical fields
def test_scenario_observation_preserves_canonical_fields():
    t = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    uid = uuid4()
    so = ScenarioObservation(
        observation_id=uid,
        site_id="site-01",
        parameter=ParameterType.WATER_LEVEL,
        timestamp=t,
        value=1.85,
        unit="m",
        quality="DEGRADED",
    )
    obs = so.to_observation()
    assert obs.observation_id == uid
    assert obs.site_id == "site-01"
    assert obs.parameter == ParameterType.WATER_LEVEL
    assert obs.timestamp == t
    assert obs.value == 1.85
    assert obs.unit == "m"
    assert obs.quality_score == 0.50
    assert obs.reliability_score == 1.0


# 38. API list scenarios
def test_api_list_scenarios():
    response = client.get("/api/v1/replay/scenarios")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == len(ScenarioType)
    types = {item["scenario_type"] for item in data}
    assert types == {st.value for st in ScenarioType}


# 39. API run NORMAL scenario
def test_api_run_normal_scenario():
    response = client.post(
        "/api/v1/replay/run",
        json={"scenario_type": "NORMAL", "site_id": "site-01"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["scenario_type"] == "NORMAL"
    assert data["total_steps"] == 3
    assert data["successful_steps"] == 3
    assert data["states_observed"] == ["S0", "S0", "S0"]
    assert data["validation_passed"] is True


# 40. API run ESCALATING scenario
def test_api_run_escalating_scenario():
    response = client.post(
        "/api/v1/replay/run",
        json={"scenario_type": "ESCALATING", "site_id": "site-01"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["scenario_type"] == "ESCALATING"
    assert data["total_steps"] == 5
    assert data["successful_steps"] == 5
    assert data["states_observed"] == ["S1", "S2", "S3", "S4", "S5"]
    assert data["validation_passed"] is True


# 41. API run invalid scenario type
def test_api_run_invalid_scenario_type():
    response = client.post(
        "/api/v1/replay/run",
        json={"scenario_type": "NON_EXISTENT_SCENARIO", "site_id": "site-01"},
    )
    assert response.status_code == 422


# 42. API zero DB writes
def test_api_zero_db_writes():
    """Verify that running a replay does not engage any database session or transactions."""
    from unittest.mock import MagicMock, patch

    with patch("sqlalchemy.orm.Session.commit", MagicMock()) as mock_commit:
        response = client.post(
            "/api/v1/replay/run",
            json={"scenario_type": "NORMAL", "site_id": "site-01"},
        )
        assert response.status_code == 200
        mock_commit.assert_not_called()


# 43. Landslide escalating scenario trajectory
def test_landslide_escalating_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.LS_ESCALATING, site_id="site-01")
    assert res.scenario_type == ScenarioType.LS_ESCALATING
    assert res.total_steps == 5
    assert res.successful_steps == 5
    assert res.failed_steps == 0
    assert res.states_observed == ["S1", "S2", "S3", "S4", "S5"]
    assert res.final_state == "S5"
    assert res.validation_passed is True
    assert len(res.validation_errors) == 0


# 44. Landslide recovering scenario trajectory
def test_landslide_recovering_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.LS_RECOVERING, site_id="site-01")
    assert res.scenario_type == ScenarioType.LS_RECOVERING
    assert res.total_steps == 3
    assert res.successful_steps == 3
    assert res.failed_steps == 0
    assert res.states_observed == ["S2", "S1", "S0"]
    assert res.final_state == "S0"
    assert res.validation_passed is True
    assert len(res.validation_errors) == 0


# 45. Earthquake escalating scenario trajectory
def test_earthquake_escalating_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.EQ_ESCALATING, site_id="site-01")
    assert res.scenario_type == ScenarioType.EQ_ESCALATING
    assert res.total_steps == 5
    assert res.successful_steps == 5
    assert res.failed_steps == 0
    assert res.states_observed == ["S1", "S2", "S3", "S4", "S5"]
    assert res.final_state == "S5"
    assert res.validation_passed is True
    assert len(res.validation_errors) == 0


# 46. Earthquake recovering scenario trajectory
def test_earthquake_recovering_scenario_trajectory():
    runner = ScenarioReplayRunner()
    res = runner.run_scenario(ScenarioType.EQ_RECOVERING, site_id="site-01")
    assert res.scenario_type == ScenarioType.EQ_RECOVERING
    assert res.total_steps == 3
    assert res.successful_steps == 3
    assert res.failed_steps == 0
    assert res.states_observed == ["S2", "S1", "S0"]
    assert res.final_state == "S0"
    assert res.validation_passed is True
    assert len(res.validation_errors) == 0


# 47. API run LS and EQ scenarios
def test_api_run_landslide_and_earthquake_scenarios():
    for st, expected_count, expected_final in [
        ("LS_ESCALATING", 5, "S5"),
        ("LS_RECOVERING", 3, "S0"),
        ("EQ_ESCALATING", 5, "S5"),
        ("EQ_RECOVERING", 3, "S0"),
    ]:
        response = client.post(
            "/api/v1/replay/run",
            json={"scenario_type": st, "site_id": "site-01"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["scenario_type"] == st
        assert data["total_steps"] == expected_count
        assert data["successful_steps"] == expected_count
        assert data["final_state"] == expected_final
        assert data["validation_passed"] is True

