"""Comprehensive Verification Suite for PRE-SHIELD Multi-Disaster Architecture.

Tests cover all 34 requirements specified in Phase Multi-Disaster specification:
1. DisasterType enum
2. Flood profile
3. Landslide profile
4. Earthquake profile
5. Correct flood parameters
6. Correct landslide parameters
7. Correct earthquake parameters
8. Unknown disaster rejection
9. Flood simulation
10. Landslide simulation
11. Earthquake simulation
12. Canonical Observation compatibility
13. Observation immutability
14. Source type is SIMULATOR
15. Site filtering
16. Parameter filtering
17. Baseline isolation
18. Disaster-aware learning isolation
19. Evidence generation
20. Landslide temporal trends
21. Earthquake temporal trends
22. State evaluation
23. Explanation integration
24. Alert integration
25. Observability integration
26. Pipeline integration
27. Dashboard/API integration
28. No risk_score
29. No hazard_score
30. No probability
31. No earthquake prediction field
32. No landslide prediction field
33. AST isolation
34. Existing flood regression
"""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile
from engine.disaster.evidence import DisasterEvidenceSnapshot, build_disaster_evidence
from engine.disaster.models import DisasterProfile, DisasterType
from engine.disaster.profiles import (
    EARTHQUAKE_PROFILE,
    FLOOD_PROFILE,
    LANDSLIDE_PROFILE,
    get_disaster_profile,
)
from engine.disaster.rules import evaluate_disaster_state
from engine.disaster.state import DisasterStateAssessment
from engine.features.models import TemporalFeature, TrendDirection
from engine.pipeline.models import PipelineInput, PipelineResult, PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.state.models import StateLevel
from simulator.multidisaster import (
    simulate_earthquake,
    simulate_flood,
    simulate_landslide,
)

client = TestClient(app)


# 1. DisasterType enum
def test_01_disaster_type_enum():
    assert DisasterType.FLOOD == "FLOOD"
    assert DisasterType.LANDSLIDE == "LANDSLIDE"
    assert DisasterType.EARTHQUAKE == "EARTHQUAKE"
    assert len(DisasterType) == 3


# 2. Flood profile
def test_02_flood_profile():
    profile = get_disaster_profile(DisasterType.FLOOD)
    assert profile.disaster_type == DisasterType.FLOOD
    assert isinstance(profile.description, str) and len(profile.description) > 0


# 3. Landslide profile
def test_03_landslide_profile():
    profile = get_disaster_profile(DisasterType.LANDSLIDE)
    assert profile.disaster_type == DisasterType.LANDSLIDE
    assert isinstance(profile.description, str) and len(profile.description) > 0


# 4. Earthquake profile
def test_04_earthquake_profile():
    profile = get_disaster_profile(DisasterType.EARTHQUAKE)
    assert profile.disaster_type == DisasterType.EARTHQUAKE
    assert isinstance(profile.description, str) and len(profile.description) > 0


# 5. Correct flood parameters
def test_05_correct_flood_parameters():
    profile = get_disaster_profile("FLOOD")
    expected = [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ]
    assert profile.supported_parameters == expected


# 6. Correct landslide parameters
def test_06_correct_landslide_parameters():
    profile = get_disaster_profile("LANDSLIDE")
    expected = [
        ParameterType.RAINFALL,
        ParameterType.SOIL_MOISTURE,
        ParameterType.GROUND_TILT,
        ParameterType.GROUND_DISPLACEMENT,
    ]
    assert profile.supported_parameters == expected


# 7. Correct earthquake parameters
def test_07_correct_earthquake_parameters():
    profile = get_disaster_profile("EARTHQUAKE")
    expected = [
        ParameterType.GROUND_ACCELERATION,
        ParameterType.SEISMIC_VIBRATION,
        ParameterType.GROUND_DISPLACEMENT,
    ]
    assert profile.supported_parameters == expected


# 8. Unknown disaster rejection
def test_08_unknown_disaster_rejection():
    with pytest.raises(ValueError, match="Unknown disaster type"):
        get_disaster_profile("TORNADO")


# 9. Flood simulation
def test_09_flood_simulation():
    obs = simulate_flood(site_id="SITE_FL", step_count=3)
    assert len(obs) == 9  # 3 steps * 3 parameters
    params = {o.parameter for o in obs}
    assert params == {ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE}


# 10. Landslide simulation
def test_10_landslide_simulation():
    obs = simulate_landslide(site_id="SITE_LS", step_count=4)
    assert len(obs) == 16  # 4 steps * 4 parameters
    params = {o.parameter for o in obs}
    assert params == {
        ParameterType.RAINFALL,
        ParameterType.SOIL_MOISTURE,
        ParameterType.GROUND_TILT,
        ParameterType.GROUND_DISPLACEMENT,
    }


# 11. Earthquake simulation
def test_11_earthquake_simulation():
    obs = simulate_earthquake(site_id="SITE_EQ", step_count=4)
    assert len(obs) == 12  # 4 steps * 3 parameters
    params = {o.parameter for o in obs}
    assert params == {
        ParameterType.GROUND_ACCELERATION,
        ParameterType.SEISMIC_VIBRATION,
        ParameterType.GROUND_DISPLACEMENT,
    }


# 12. Canonical Observation compatibility
def test_12_canonical_observation_compatibility():
    obs_ls = simulate_landslide(step_count=1)
    for o in obs_ls:
        assert isinstance(o, Observation)
        assert o.value > 0
        assert o.quality_score == 1.0
        assert o.unit in ("mm/hr", "%", "deg", "mm")


# 13. Observation immutability
def test_13_observation_immutability():
    obs_fields = set(Observation.model_fields.keys())
    forbidden = [
        "disaster_type", "hazard_type", "prediction", "probability",
        "earthquake_magnitude", "landslide_risk", "action_window", "status"
    ]
    for field in forbidden:
        assert field not in obs_fields, f"Observation must not contain field '{field}'"


# 14. Source type is SIMULATOR
def test_14_source_type_is_simulator():
    for gen in (simulate_flood, simulate_landslide, simulate_earthquake):
        obs = gen(step_count=1)
        for o in obs:
            assert o.source_id == "SIMULATOR"
            assert o.metadata.get("source_type") == "SIMULATOR"


# 15. Site filtering
def test_15_site_filtering():
    pipeline = PREShieldPipeline()
    obs_s1 = simulate_landslide(site_id="SITE_ALPHA", step_count=2)
    obs_s2 = simulate_landslide(site_id="SITE_BETA", step_count=2)
    t0 = obs_s1[0].timestamp
    t1 = obs_s1[-1].timestamp
    res = pipeline.run(
        observations=obs_s1 + obs_s2,
        baselines=[],
        site_id="SITE_ALPHA",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.LANDSLIDE,
    )
    assert res.site_id == "SITE_ALPHA"
    assert res.observation_count == 16  # Total raw submitted
    assert len(res.quality_assessments) == 16


# 16. Parameter filtering
def test_16_parameter_filtering():
    pipeline = PREShieldPipeline()
    obs_fl = simulate_flood(site_id="SITE_MULTI", step_count=2)
    obs_ls = simulate_landslide(site_id="SITE_MULTI", step_count=2)
    t0 = obs_fl[0].timestamp
    t1 = obs_fl[-1].timestamp
    res = pipeline.run(
        observations=obs_fl + obs_ls,
        baselines=[],
        site_id="SITE_MULTI",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.LANDSLIDE,
    )
    assert res.disaster_type == DisasterType.LANDSLIDE
    assert res.disaster_evidence is not None
    assert set(res.disaster_evidence.available_parameters) == {
        ParameterType.RAINFALL,
        ParameterType.SOIL_MOISTURE,
        ParameterType.GROUND_TILT,
        ParameterType.GROUND_DISPLACEMENT,
    }


# 17. Baseline isolation
def test_17_baseline_isolation():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    t1 = t0 + timedelta(hours=1)
    bl_landslide = BaselineProfile(
        site_id="SITE_ISO",
        disaster_type="LANDSLIDE",
        parameter=ParameterType.GROUND_DISPLACEMENT,
        sample_count=100,
        mean=0.2,
        standard_deviation=0.05,
        minimum=0.0,
        maximum=1.0,
        start_time=t0,
        end_time=t1,
    )
    bl_earthquake = BaselineProfile(
        site_id="SITE_ISO",
        disaster_type="EARTHQUAKE",
        parameter=ParameterType.GROUND_DISPLACEMENT,
        sample_count=100,
        mean=0.01,
        standard_deviation=0.002,
        minimum=0.0,
        maximum=0.05,
        start_time=t0,
        end_time=t1,
    )
    obs = simulate_landslide(site_id="SITE_ISO", step_count=1)
    res = pipeline.run(
        observations=obs,
        baselines=[bl_landslide, bl_earthquake],
        site_id="SITE_ISO",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.LANDSLIDE,
    )
    # Learning proposal should match landslide baseline only
    assert len(res.learning_proposals) <= 1
    if res.learning_proposals:
        assert res.learning_proposals[0].disaster_type == "LANDSLIDE"


# 18. Disaster-aware learning isolation
def test_18_disaster_aware_learning_isolation():
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    t1 = t0 + timedelta(hours=1)
    bl_eq = BaselineProfile(
        site_id="SITE_EQ_LEARN",
        disaster_type="EARTHQUAKE",
        parameter=ParameterType.SEISMIC_VIBRATION,
        sample_count=100,
        mean=0.1,
        standard_deviation=0.02,
        minimum=0.0,
        maximum=0.5,
        start_time=t0,
        end_time=t1,
    )
    pipeline = PREShieldPipeline()
    obs_eq = simulate_earthquake(site_id="SITE_EQ_LEARN", step_count=2)
    res = pipeline.run(
        observations=obs_eq,
        baselines=[bl_eq],
        site_id="SITE_EQ_LEARN",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.EARTHQUAKE,
    )
    assert res.disaster_type == DisasterType.EARTHQUAKE
    for prop in res.learning_proposals:
        assert prop.disaster_type == "EARTHQUAKE"


# 19. Evidence generation
def test_19_evidence_generation():
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    feat_accel = TemporalFeature(
        site_id="SITE_EV",
        parameter=ParameterType.GROUND_ACCELERATION,
        window_start=t0,
        window_end=t0,
        sample_count=5,
        trend_direction=TrendDirection.RISING,
        anomaly_count=2,
    )
    ev = build_disaster_evidence(
        disaster_type=DisasterType.EARTHQUAKE,
        site_id="SITE_EV",
        timestamp=t0,
        features_by_param={ParameterType.GROUND_ACCELERATION: feat_accel},
    )
    assert ev.disaster_type == DisasterType.EARTHQUAKE
    assert ev.available_parameters == [ParameterType.GROUND_ACCELERATION]
    assert len(ev.missing_parameters) == 2
    assert ev.coverage_ratio == round(1 / 3, 4)
    assert ev.anomaly_count == 2
    assert ev.rising_parameters == [ParameterType.GROUND_ACCELERATION]


# 20. Landslide temporal trends
def test_20_landslide_temporal_trends():
    pipeline = PREShieldPipeline()
    obs = simulate_landslide(site_id="SITE_TREND", step_count=4)
    t0 = obs[0].timestamp
    t1 = obs[-1].timestamp
    res = pipeline.run(
        observations=obs,
        baselines=[],
        site_id="SITE_TREND",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.LANDSLIDE,
    )
    assert res.disaster_evidence is not None
    # Telemetry values strictly increase in Landslide scenario: rainfall, soil_moisture, ground_tilt, ground_displacement
    assert len(res.disaster_evidence.rising_parameters) == 4


# 21. Earthquake temporal trends
def test_21_earthquake_temporal_trends():
    pipeline = PREShieldPipeline()
    obs = simulate_earthquake(site_id="SITE_EQ_TREND", step_count=4)
    t0 = obs[0].timestamp
    t1 = obs[-1].timestamp
    res = pipeline.run(
        observations=obs,
        baselines=[],
        site_id="SITE_EQ_TREND",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.EARTHQUAKE,
    )
    assert res.disaster_evidence is not None
    # All 3 channels strictly increase in Earthquake scenario
    assert len(res.disaster_evidence.rising_parameters) == 3


# 22. State evaluation
def test_22_state_evaluation():
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ev_normal = DisasterEvidenceSnapshot(
        disaster_type=DisasterType.LANDSLIDE,
        site_id="SITE_ST",
        timestamp=t0,
        coverage_ratio=1.0,
        anomaly_count=0,
        available_parameters=[
            ParameterType.RAINFALL,
            ParameterType.SOIL_MOISTURE,
            ParameterType.GROUND_TILT,
            ParameterType.GROUND_DISPLACEMENT,
        ],
    )
    state, rationale = evaluate_disaster_state(DisasterType.LANDSLIDE, ev_normal)
    assert state == StateLevel.S0
    assert "normal baseline" in rationale.lower()

    ev_severe = DisasterEvidenceSnapshot(
        disaster_type=DisasterType.LANDSLIDE,
        site_id="SITE_ST",
        timestamp=t0,
        coverage_ratio=1.0,
        anomaly_count=8,
        anomalous_parameters=[
            ParameterType.RAINFALL,
            ParameterType.SOIL_MOISTURE,
            ParameterType.GROUND_TILT,
            ParameterType.GROUND_DISPLACEMENT,
        ],
        rising_parameters=[
            ParameterType.RAINFALL,
            ParameterType.SOIL_MOISTURE,
            ParameterType.GROUND_TILT,
            ParameterType.GROUND_DISPLACEMENT,
        ],
    )
    state_s5, rat_s5 = evaluate_disaster_state(DisasterType.LANDSLIDE, ev_severe)
    assert state_s5 == StateLevel.S5


# 23. Explanation integration
def test_23_explanation_integration():
    pipeline = PREShieldPipeline()
    obs = simulate_landslide(step_count=3)
    t0 = obs[0].timestamp
    t1 = obs[-1].timestamp
    res = pipeline.run(
        observations=obs,
        baselines=[],
        site_id=obs[0].site_id,
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.LANDSLIDE,
    )
    assert res.explanation is not None
    assert res.explanation.disaster_type == "LANDSLIDE"
    assert "landslide" in res.explanation.primary_rationale.lower()


# 24. Alert integration
def test_24_alert_integration():
    pipeline = PREShieldPipeline()
    obs = simulate_earthquake(step_count=4)
    t0 = obs[0].timestamp
    t1 = obs[-1].timestamp
    res = pipeline.run(
        observations=obs,
        baselines=[],
        site_id=obs[0].site_id,
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.EARTHQUAKE,
    )
    assert res.alert_event is not None
    assert res.alert_event.disaster_type == "EARTHQUAKE"


# 25. Observability integration
def test_25_observability_integration():
    pipeline = PREShieldPipeline()
    obs = simulate_landslide(step_count=2)
    t0 = obs[0].timestamp
    t1 = obs[-1].timestamp
    res = pipeline.run(
        observations=obs,
        baselines=[],
        site_id=obs[0].site_id,
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.LANDSLIDE,
    )
    assert res.trace is not None
    assert res.trace.disaster_type == "LANDSLIDE"
    assert res.trace.completed_stage_count >= 10


# 26. Pipeline integration
def test_26_pipeline_integration():
    pipeline = PREShieldPipeline()
    input_bundle = PipelineInput(
        disaster_type=DisasterType.EARTHQUAKE,
        site_id="SITE_BUNDLE",
        observations=simulate_earthquake(site_id="SITE_BUNDLE", step_count=2),
        baselines=[],
        start_time=datetime(2026, 1, 1, tzinfo=timezone.utc),
        end_time=datetime(2026, 1, 1, 1, 0, tzinfo=timezone.utc),
    )
    res = pipeline.run_input(input_bundle)
    assert res.disaster_type == DisasterType.EARTHQUAKE
    assert res.status == PipelineStatus.PARTIAL  # Empty baselines causes PARTIAL status
    assert res.disaster_state is not None


# 27. Dashboard/API integration
def test_27_dashboard_api_integration():
    # 1. Profiles endpoint
    res_prof = client.get("/api/v1/disasters/profiles")
    assert res_prof.status_code == 200
    data_prof = res_prof.json()
    assert len(data_prof["profiles"]) == 3

    # 2. Simulate endpoint
    res_sim = client.post(
        "/api/v1/disasters/LANDSLIDE/simulate",
        json={"site_id": "SITE_API", "step_count": 3, "interval_minutes": 10},
    )
    assert res_sim.status_code == 200
    data_sim = res_sim.json()
    assert data_sim["disaster_type"] == "LANDSLIDE"
    assert data_sim["observation_count"] == 12

    # 3. Evaluate endpoint
    obs_data = data_sim["observations"]
    t0 = obs_data[0]["timestamp"]
    t1 = obs_data[-1]["timestamp"]
    res_eval = client.post(
        "/api/v1/disasters/evaluate",
        json={
            "disaster_type": "LANDSLIDE",
            "site_id": "SITE_API",
            "observations": obs_data,
            "baselines": [],
            "start_time": t0,
            "end_time": t1,
        },
    )
    assert res_eval.status_code == 200
    data_eval = res_eval.json()
    assert data_eval["disaster_type"] == "LANDSLIDE"
    assert data_eval["site_id"] == "SITE_API"


# 28. No risk_score
def test_28_no_risk_score():
    res = PipelineResult(
        site_id="S",
        timestamp=datetime.now(timezone.utc),
        status=PipelineStatus.COMPLETE,
        observation_count=0,
        valid_observation_count=0,
    )
    assert "risk_score" not in res.model_fields


# 29. No hazard_score
def test_29_no_hazard_score():
    res = PipelineResult(
        site_id="S",
        timestamp=datetime.now(timezone.utc),
        status=PipelineStatus.COMPLETE,
        observation_count=0,
        valid_observation_count=0,
    )
    assert "hazard_score" not in res.model_fields


# 30. No probability
def test_30_no_probability():
    for model_cls in (PipelineResult, DisasterEvidenceSnapshot, DisasterStateAssessment, DisasterProfile):
        assert "probability" not in model_cls.model_fields
        assert "flood_probability" not in model_cls.model_fields
        assert "disaster_probability" not in model_cls.model_fields


# 31. No earthquake prediction field
def test_31_no_earthquake_prediction_field():
    for model_cls in (PipelineResult, DisasterStateAssessment, DisasterProfile):
        assert "earthquake_prediction" not in model_cls.model_fields
        assert "magnitude_prediction" not in model_cls.model_fields


# 32. No landslide prediction field
def test_32_no_landslide_prediction_field():
    for model_cls in (PipelineResult, DisasterStateAssessment, DisasterProfile):
        assert "landslide_prediction" not in model_cls.model_fields
        assert "slope_failure_probability" not in model_cls.model_fields


# 33. AST isolation
def test_33_ast_isolation():
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    disaster_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "disaster"
    py_files = list(disaster_dir.rglob("*.py"))
    assert len(py_files) >= 5, "Disaster engine module files must be present"

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, f"{py_file.name} imports forbidden library '{root}'"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden, f"{py_file.name} imports forbidden library '{root}'"


# 34. Existing flood regression
def test_34_existing_flood_regression():
    pipeline = PREShieldPipeline()
    obs = simulate_flood(site_id="SITE_FL_REG", step_count=3)
    t0 = obs[0].timestamp
    t1 = obs[-1].timestamp
    res = pipeline.run(
        observations=obs,
        baselines=[],
        site_id="SITE_FL_REG",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.FLOOD,
    )
    assert res.disaster_type == DisasterType.FLOOD
    assert res.site_id == "SITE_FL_REG"
    assert res.state_assessment is not None
    assert res.evidence_snapshot is not None
    assert res.state_assessment.state in list(StateLevel)
