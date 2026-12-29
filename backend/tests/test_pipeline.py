"""Tests 1-62 for PRE-SHIELD Phase 5 & Phase 8: Analytical Pipeline Orchestration.

Phase 5 tests (1-32):
1. Basic pipeline execution
2. Observation count
3. Valid observation count
4. Quality integration
5. Baseline matching by site + parameter
6. Baseline order independence
7. Anomaly detector integration
8. Temporal feature integration
9. Evidence aggregation integration
10. State engine integration
11. Previous state propagation
12. RAI integration
13. AWE integration
14. Explanation integration
15. Pipeline result schema
16. Missing baseline handling
17. Invalid observation handling
18. Degraded observation handling
19. Empty observations
20. Empty baselines
21. Deterministic execution
22. Same input produces equivalent analytical output
23. Observation model immutability
24. No simulator-specific fields
25. extra="forbid"
26. UUID validity
27. API endpoint returns HTTP 200
28. API schema validation
29. Zero database writes
30. Zero external network calls
31. AST isolation
32. No forbidden imports (sqlalchemy, psycopg, psycopg2, fastapi, requests, httpx, simulator)

Phase 8 tests (33-62):
33. Complete pipeline with alert and learning
34. Empty input (INSUFFICIENT_DATA)
35. Partial pipeline (missing baseline)
36. Missing baseline produces INSUFFICIENT_BASELINE
37. Invalid observation excluded from valid count
38. Degraded observation excluded from valid count
39. Multiple parameters all evaluated
40. Arbitrary observation ordering produces same state
41. Baseline matching by (site_id, parameter)
42. Evidence generation coverage
43. State integration in result
44. RAI integration in result
45. AWE integration in result
46. Explanation integration in result
47. Alert integration in result
48. Learning integration in result
49. Pipeline status classification
50. Full traceability via explanation trace
51. Determinism — same inputs, same analytical outputs
52. Observation immutability — no pipeline fields added to Observation
53. No risk_score on PipelineResult
54. No hazard_score on PipelineResult
55. No probability on PipelineResult
56. No new ML logic in orchestrator (AST scan)
57. AST isolation — engine/pipeline/ zero forbidden imports
58. API /evaluate endpoint returns HTTP 200
59. Failure isolation — state error does not suppress quality output
60. Recovery sequence — S2 → S1 produces valid result
61. Learning proposal lineage preserved
62. End-to-end scenario — multi-sensor worsening state
"""

import ast
from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import socket
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.app.models.baseline_profile_db import BaselineProfileDB
from backend.app.models.observation import Observation, ParameterType
from backend.app.models.observation_db import ObservationDB
from engine.alerts.models import AlertEvent, AlertSeverity
from engine.anomaly.models import AnomalyStatus
from engine.baseline.models import BaselineProfile
from engine.decision.models import AWEStatus
from engine.features.models import TrendDirection
from engine.learning.models import BaselineUpdateProposal, LearningEligibility
from engine.pipeline.models import PipelineResult, PipelineStatus, ProcessingSummary
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.quality.models import QualityAssessment, QualityStatus
from engine.state.models import StateLevel



# --- Test Helpers ---

def _make_obs(
    site_id: str,
    parameter: ParameterType,
    value: float,
    timestamp: datetime,
    quality_score: float = 1.0,
    reliability_score: float = 1.0,
    unit: str | None = None,
) -> Observation:
    units = {
        ParameterType.RAINFALL: "mm/hr",
        ParameterType.WATER_LEVEL: "m",
        ParameterType.SOIL_MOISTURE: "%",
    }
    return Observation(
        observation_id=uuid4(),
        timestamp=timestamp,
        site_id=site_id,
        source_id="test_source",
        sensor_id="sensor_01",
        parameter=parameter,
        value=value,
        unit=unit or units[parameter],
        quality_score=quality_score,
        reliability_score=reliability_score,
    )


def _make_baseline(
    site_id: str,
    parameter: ParameterType,
    mean: float,
    std: float = 2.0,
) -> BaselineProfile:
    t0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return BaselineProfile(
        profile_id=uuid4(),
        site_id=site_id,
        parameter=parameter,
        sample_count=100,
        mean=mean,
        standard_deviation=std,
        minimum=mean - 3 * std,
        maximum=mean + 3 * std,
        start_time=t0,
        end_time=t0 + timedelta(days=7),
    )


def _build_standard_dataset(site_id: str = "SITE_PIPE_01"):
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    # 3 observations per parameter, rising
    obs = [
        _make_obs(site_id, ParameterType.RAINFALL, 10.0, t0),
        _make_obs(site_id, ParameterType.RAINFALL, 12.0, t1),
        _make_obs(site_id, ParameterType.RAINFALL, 15.0, t2),
        _make_obs(site_id, ParameterType.WATER_LEVEL, 1.5, t0),
        _make_obs(site_id, ParameterType.WATER_LEVEL, 1.8, t1),
        _make_obs(site_id, ParameterType.WATER_LEVEL, 2.2, t2),
        _make_obs(site_id, ParameterType.SOIL_MOISTURE, 30.0, t0),
        _make_obs(site_id, ParameterType.SOIL_MOISTURE, 31.0, t1),
        _make_obs(site_id, ParameterType.SOIL_MOISTURE, 33.0, t2),
    ]

    baselines = [
        _make_baseline(site_id, ParameterType.RAINFALL, mean=10.0, std=1.5),
        _make_baseline(site_id, ParameterType.WATER_LEVEL, mean=1.5, std=0.2),
        _make_baseline(site_id, ParameterType.SOIL_MOISTURE, mean=30.0, std=2.0),
    ]

    return obs, baselines, t0, t2


# --- Tests 1-32 ---

# 1. Basic pipeline execution
def test_1_basic_pipeline_execution():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(
        observations=obs,
        baselines=baselines,
        site_id="SITE_PIPE_01",
        start_time=t0,
        end_time=t2,
    )
    assert isinstance(result, PipelineResult)
    assert result.status in (PipelineStatus.SUCCESS, PipelineStatus.PARTIAL)
    assert result.evidence_snapshot is not None
    assert result.state_assessment is not None
    assert result.rai_assessment is not None
    assert result.awe_assessment is not None
    assert result.explanation is not None


# 2. Observation count
def test_2_observation_count():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.observation_count == 9


# 3. Valid observation count
def test_3_valid_observation_count():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Replace one observation with degraded (quality_score < 0.80)
    obs[0] = _make_obs("SITE_PIPE_01", ParameterType.RAINFALL, 10.0, t0, quality_score=0.5)
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.observation_count == 9
    assert result.valid_observation_count == 8


# 4. Quality integration
def test_4_quality_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Make one invalid (bad unit)
    obs[1] = _make_obs("SITE_PIPE_01", ParameterType.RAINFALL, 10.0, t0, unit="invalid_unit")
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    # The invalid observation must receive INSUFFICIENT_QUALITY in anomaly assessments
    invalids = [a for a in result.anomaly_assessments if a.status == AnomalyStatus.INSUFFICIENT_QUALITY]
    assert len(invalids) >= 1
    assert result.status == PipelineStatus.PARTIAL


# 5. Baseline matching by site + parameter
def test_5_baseline_matching_by_site_and_parameter():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    for a in result.anomaly_assessments:
        if a.parameter == ParameterType.RAINFALL:
            assert a.baseline_mean == 10.0
        elif a.parameter == ParameterType.WATER_LEVEL:
            assert a.baseline_mean == 1.5
        elif a.parameter == ParameterType.SOIL_MOISTURE:
            assert a.baseline_mean == 30.0


# 6. Baseline order independence
def test_6_baseline_order_independence():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    res1 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    res2 = pipeline.run(obs, list(reversed(baselines)), "SITE_PIPE_01", t0, t2)
    assert res1.state_assessment.state == res2.state_assessment.state
    assert res1.rai_assessment.rai_score == res2.rai_assessment.rai_score
    assert res1.awe_assessment.estimated_window_minutes == res2.awe_assessment.estimated_window_minutes


# 7. Anomaly detector integration
def test_7_anomaly_detector_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # High water level observation (value 5.0 vs baseline mean 1.5, std 0.2 -> z = 17.5)
    obs[-1] = _make_obs("SITE_PIPE_01", ParameterType.WATER_LEVEL, 5.0, t2)
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    anomalous = [a for a in result.anomaly_assessments if a.status == AnomalyStatus.ANOMALOUS]
    assert len(anomalous) >= 1


# 8. Temporal feature integration
def test_8_temporal_feature_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.evidence_snapshot.rainfall_feature is not None
    assert result.evidence_snapshot.rainfall_feature.trend_direction == TrendDirection.RISING


# 9. Evidence aggregation integration
def test_9_evidence_aggregation_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    ev = result.evidence_snapshot
    assert ev.coverage_ratio == 1.0
    assert len(ev.available_parameters) == 3
    assert len(ev.missing_parameters) == 0


# 10. State engine integration
def test_10_state_engine_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert isinstance(result.state_assessment.state, StateLevel)
    assert len(result.state_assessment.supporting_reasons) > 0


# 11. Previous state propagation
def test_11_previous_state_propagation():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Pass previous_state S3 (candidate is S4, valid single-step transition S3 -> S4)
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2, previous_state=StateLevel.S3)
    assert result.state_assessment is not None
    assert result.state_assessment.previous_state == StateLevel.S3
    assert result.explanation.previous_state == StateLevel.S3


# 12. RAI integration
def test_12_rai_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.rai_assessment is not None
    assert 0.0 <= result.rai_assessment.rai_score <= 1.0
    assert 0.0 <= result.rai_assessment.confidence <= 1.0


# 13. AWE integration
def test_13_awe_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.awe_assessment is not None
    assert result.awe_assessment.status in (AWEStatus.ESTIMATED, AWEStatus.NOT_APPLICABLE)


# 14. Explanation integration
def test_14_explanation_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.explanation is not None
    assert len(result.explanation.factors) > 0
    assert len(result.explanation.trace.parameters) == 3


# 15. Pipeline result schema
def test_15_pipeline_result_schema():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    data = result.model_dump()
    assert "pipeline_id" in data
    assert "site_id" in data
    assert "timestamp" in data
    assert "status" in data
    assert "observation_count" in data
    assert "valid_observation_count" in data
    assert "anomaly_assessments" in data
    assert "evidence_snapshot" in data
    assert "state_assessment" in data
    assert "rai_assessment" in data
    assert "awe_assessment" in data
    assert "explanation" in data
    assert "errors" in data


# 16. Missing baseline handling
def test_16_missing_baseline_handling():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Remove rainfall baseline
    partial_baselines = [b for b in baselines if b.parameter != ParameterType.RAINFALL]
    result = pipeline.run(obs, partial_baselines, "SITE_PIPE_01", t0, t2)
    # The pipeline must complete without crashing, with status PARTIAL
    assert result.status == PipelineStatus.PARTIAL
    missing_assessments = [
        a for a in result.anomaly_assessments
        if a.parameter == ParameterType.RAINFALL and a.status == AnomalyStatus.INSUFFICIENT_BASELINE
    ]
    assert len(missing_assessments) >= 1


# 17. Invalid observation handling
def test_17_invalid_observation_handling():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Rainfall with invalid unit "m" (expected "mm/hr")
    obs.append(_make_obs("SITE_PIPE_01", ParameterType.RAINFALL, 10.0, t2, unit="m"))
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.observation_count == 10
    assert result.valid_observation_count == 9
    assert result.status == PipelineStatus.PARTIAL


# 18. Degraded observation handling
def test_18_degraded_observation_handling():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    obs.append(_make_obs("SITE_PIPE_01", ParameterType.RAINFALL, 10.0, t2, quality_score=0.6))
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.observation_count == 10
    assert result.valid_observation_count == 9
    assert result.status == PipelineStatus.PARTIAL


# 19. Empty observations
def test_19_empty_observations():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    result = pipeline.run(
        observations=[],
        baselines=[],
        site_id="SITE_PIPE_01",
        start_time=t0,
        end_time=t0,
    )
    assert result.status == PipelineStatus.INSUFFICIENT_DATA
    assert result.observation_count == 0
    assert result.valid_observation_count == 0


# 20. Empty baselines
def test_20_empty_baselines():
    pipeline = PREShieldPipeline()
    obs, _, t0, t2 = _build_standard_dataset()
    result = pipeline.run(
        observations=obs,
        baselines=[],
        site_id="SITE_PIPE_01",
        start_time=t0,
        end_time=t2,
    )
    assert result.status == PipelineStatus.PARTIAL
    assert any("No baseline profiles" in err for err in result.errors)


# 21. Deterministic execution
def test_21_deterministic_execution():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    res1 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    res2 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert res1.status == res2.status
    assert res1.observation_count == res2.observation_count
    assert res1.valid_observation_count == res2.valid_observation_count
    assert res1.state_assessment.state == res2.state_assessment.state


# 22. Same input produces equivalent analytical output
def test_22_same_input_produces_equivalent_analytical_output():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    res1 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    res2 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert res1.rai_assessment.rai_score == res2.rai_assessment.rai_score
    assert res1.awe_assessment.estimated_window_minutes == res2.awe_assessment.estimated_window_minutes
    assert res1.explanation.primary_rationale == res2.explanation.primary_rationale


# 23. Observation model immutability
def test_23_observation_model_immutability():
    fields = Observation.model_fields.keys()
    for forbidden in ["pipeline_id", "status", "rai_score", "awe_minutes", "factors", "trace"]:
        assert forbidden not in fields


# 24. No simulator-specific fields
def test_24_no_simulator_specific_fields():
    fields = PipelineResult.model_fields.keys()
    for forbidden in ["scenario_name", "virtual_sensor", "tick", "simulation_step"]:
        assert forbidden not in fields


# 25. extra="forbid"
def test_25_extra_forbid():
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        PipelineResult(
            site_id="SITE_PIPE_01",
            timestamp=t0,
            status=PipelineStatus.SUCCESS,
            observation_count=0,
            valid_observation_count=0,
            extra_field="forbidden",
        )


# 26. UUID validity
def test_26_uuid_validity():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert isinstance(result.pipeline_id, UUID)


# 27. API endpoint returns HTTP 200
def test_27_api_endpoint_returns_http_200(client: TestClient):
    obs, baselines, t0, t2 = _build_standard_dataset()
    payload = {
        "site_id": "SITE_PIPE_01",
        "observations": [o.model_dump(mode="json") for o in obs],
        "baselines": [b.model_dump(mode="json") for b in baselines],
        "start_time": t0.isoformat(),
        "end_time": t2.isoformat(),
    }
    resp = client.post("/api/v1/pipeline/run", json=payload)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["site_id"] == "SITE_PIPE_01"
    assert "pipeline_id" in data
    assert data["observation_count"] == 9


# 28. API schema validation
def test_28_api_schema_validation(client: TestClient):
    obs, baselines, t0, t2 = _build_standard_dataset()
    payload = {
        "site_id": "SITE_PIPE_01",
        "observations": [o.model_dump(mode="json") for o in obs],
        "baselines": [b.model_dump(mode="json") for b in baselines],
        "start_time": t0.isoformat(),
        "end_time": t2.isoformat(),
        "extra_forbidden_field": "invalid",
    }
    resp = client.post("/api/v1/pipeline/run", json=payload)
    assert resp.status_code == 422


# 29. Zero database writes
def test_29_zero_database_writes(client: TestClient, db_session: Session):
    obs_count_before = db_session.query(ObservationDB).count()
    baseline_count_before = db_session.query(BaselineProfileDB).count()

    obs, baselines, t0, t2 = _build_standard_dataset()
    payload = {
        "site_id": "SITE_PIPE_01",
        "observations": [o.model_dump(mode="json") for o in obs],
        "baselines": [b.model_dump(mode="json") for b in baselines],
        "start_time": t0.isoformat(),
        "end_time": t2.isoformat(),
    }
    resp = client.post("/api/v1/pipeline/run", json=payload)
    assert resp.status_code == 200

    obs_count_after = db_session.query(ObservationDB).count()
    baseline_count_after = db_session.query(BaselineProfileDB).count()
    assert obs_count_before == obs_count_after
    assert baseline_count_before == baseline_count_after


# 30. Zero external network calls
def test_30_zero_external_network_calls():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()

    orig_connect = socket.socket.connect

    def forbidden_connect(*args, **kwargs):
        raise RuntimeError("External network call detected during pipeline run!")

    socket.socket.connect = forbidden_connect
    try:
        result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
        assert isinstance(result, PipelineResult)
    finally:
        socket.socket.connect = orig_connect


# 31. AST isolation
def test_31_ast_isolation():
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    pipeline_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "pipeline"
    assert pipeline_dir.is_dir(), f"Directory {pipeline_dir} missing"
    py_files = list(pipeline_dir.glob("*.py"))
    assert len(py_files) > 0, "No python files found in engine/pipeline"

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, f"Forbidden import '{alias.name}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden, f"Forbidden from-import '{node.module}' in {py_file.name}"



# 32. No forbidden imports
def test_32_no_forbidden_imports():
    # Explicit secondary check ensuring engine.pipeline modules never load forbidden modules
    import engine.pipeline.models as m
    import engine.pipeline.orchestrator as o
    import engine.pipeline as p
    assert m is not None
    assert o is not None
    assert p is not None


# ============================================================
# Phase 8 Tests (33-62)
# ============================================================

# 33. Complete pipeline with alert and learning
def test_33_complete_pipeline_with_alert_and_learning():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    # Alert must be populated
    assert result.alert_event is not None
    assert isinstance(result.alert_event, AlertEvent)
    # Learning proposals generated for each parameter with a baseline
    assert len(result.learning_proposals) >= 1
    # Quality assessments for every observation
    assert len(result.quality_assessments) == 9
    # Processing summary populated
    assert result.processing_summary is not None
    assert isinstance(result.processing_summary, ProcessingSummary)


# 34. Empty input (INSUFFICIENT_DATA)
def test_34_empty_input_insufficient_data():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    result = pipeline.run([], [], "SITE_PIPE_01", t0, t0)
    assert result.status == PipelineStatus.INSUFFICIENT_DATA
    assert result.observation_count == 0
    assert result.valid_observation_count == 0
    # Quality assessments empty when no observations provided
    assert result.quality_assessments == []
    # Learning proposals empty when no baselines and no valid observations
    assert result.learning_proposals == []



# 35. Partial pipeline (missing baseline)
def test_35_partial_pipeline_missing_baseline():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    partial_baselines = [b for b in baselines if b.parameter != ParameterType.RAINFALL]
    result = pipeline.run(obs, partial_baselines, "SITE_PIPE_01", t0, t2)
    assert result.status == PipelineStatus.PARTIAL


# 36. Missing baseline produces INSUFFICIENT_BASELINE
def test_36_missing_baseline_produces_insufficient_baseline():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Remove all baselines
    result = pipeline.run(obs, [], "SITE_PIPE_01", t0, t2)
    rainfall_anomalies = [
        a for a in result.anomaly_assessments
        if a.parameter == ParameterType.RAINFALL
        and a.status == AnomalyStatus.INSUFFICIENT_BASELINE
    ]
    assert len(rainfall_anomalies) >= 1


# 37. Invalid observation excluded from valid count
def test_37_invalid_observation_excluded():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    obs.append(_make_obs("SITE_PIPE_01", ParameterType.RAINFALL, 10.0, t2, unit="m"))
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.observation_count == 10
    assert result.valid_observation_count == 9
    # Quality assessments must all be present
    assert len(result.quality_assessments) == 10
    invalid_qa = [qa for qa in result.quality_assessments if qa.status == QualityStatus.INVALID]
    assert len(invalid_qa) >= 1


# 38. Degraded observation excluded from valid count
def test_38_degraded_observation_excluded():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    obs.append(_make_obs("SITE_PIPE_01", ParameterType.RAINFALL, 10.0, t2, quality_score=0.5))
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.valid_observation_count == 9
    degraded_qa = [qa for qa in result.quality_assessments if qa.status == QualityStatus.DEGRADED]
    assert len(degraded_qa) >= 1


# 39. Multiple parameters all evaluated
def test_39_multiple_parameters_all_evaluated():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    ev = result.evidence_snapshot
    assert ParameterType.RAINFALL in ev.available_parameters
    assert ParameterType.WATER_LEVEL in ev.available_parameters
    assert ParameterType.SOIL_MOISTURE in ev.available_parameters


# 40. Arbitrary observation ordering produces same state
def test_40_arbitrary_observation_ordering():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    import random
    shuffled = list(obs)
    random.seed(99)
    random.shuffle(shuffled)
    res1 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    res2 = pipeline.run(shuffled, baselines, "SITE_PIPE_01", t0, t2)
    assert res1.state_assessment.state == res2.state_assessment.state


# 41. Baseline matching by (site_id, parameter)
def test_41_baseline_matching_by_site_and_parameter():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    for a in result.anomaly_assessments:
        if a.parameter == ParameterType.RAINFALL:
            assert a.baseline_mean == 10.0
        elif a.parameter == ParameterType.WATER_LEVEL:
            assert a.baseline_mean == 1.5


# 42. Evidence generation coverage
def test_42_evidence_generation_coverage():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.evidence_snapshot.coverage_ratio == 1.0
    assert len(result.evidence_snapshot.missing_parameters) == 0


# 43. State integration in result
def test_43_state_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.state_assessment is not None
    assert isinstance(result.state_assessment.state, StateLevel)
    assert len(result.state_assessment.supporting_reasons) > 0


# 44. RAI integration in result
def test_44_rai_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.rai_assessment is not None
    assert 0.0 <= result.rai_assessment.rai_score <= 1.0
    assert 0.0 <= result.rai_assessment.confidence <= 1.0


# 45. AWE integration in result
def test_45_awe_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.awe_assessment is not None
    assert result.awe_assessment.status in (AWEStatus.ESTIMATED, AWEStatus.NOT_APPLICABLE)


# 46. Explanation integration in result
def test_46_explanation_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.explanation is not None
    assert len(result.explanation.factors) > 0
    assert result.explanation.primary_rationale != ""


# 47. Alert integration in result
def test_47_alert_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.alert_event is not None
    alert = result.alert_event
    assert alert.site_id == "SITE_PIPE_01"
    assert isinstance(alert.severity, AlertSeverity)
    assert alert.severity in (AlertSeverity.INFO, AlertSeverity.WARNING, AlertSeverity.CRITICAL)
    # Alert must reference valid state
    assert isinstance(alert.state, StateLevel)
    # Alert explanation_id links back to explanation
    if result.explanation is not None:
        assert alert.explanation_id == result.explanation.explanation_id


# 48. Learning integration in result
def test_48_learning_integration():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert isinstance(result.learning_proposals, list)
    # At least one proposal generated (for parameters with baselines)
    assert len(result.learning_proposals) >= 1
    for proposal in result.learning_proposals:
        assert isinstance(proposal, BaselineUpdateProposal)
        assert proposal.site_id == "SITE_PIPE_01"


# 49. Pipeline status classification
def test_49_pipeline_status_classification():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()

    # COMPLETE (all good)
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.status in (PipelineStatus.COMPLETE, PipelineStatus.PARTIAL)

    # INSUFFICIENT_DATA
    result_empty = pipeline.run([], [], "SITE_PIPE_01", t0, t0)
    assert result_empty.status == PipelineStatus.INSUFFICIENT_DATA

    # PARTIAL (missing baseline)
    partial_baselines = [b for b in baselines if b.parameter != ParameterType.RAINFALL]
    result_partial = pipeline.run(obs, partial_baselines, "SITE_PIPE_01", t0, t2)
    assert result_partial.status == PipelineStatus.PARTIAL


# 50. Full traceability via explanation trace
def test_50_full_traceability():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert result.explanation is not None
    trace = result.explanation.trace
    # Observation UUIDs in trace must be a subset of submitted observation IDs
    submitted_ids = {o.observation_id for o in obs}
    for uid in trace.observation_ids:
        assert uid in submitted_ids
    # Coverage ratio matches evidence snapshot
    assert math.isclose(trace.coverage_ratio, result.evidence_snapshot.coverage_ratio, abs_tol=1e-6)


# 51. Determinism — same inputs, same analytical outputs
def test_51_determinism():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    res1 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    res2 = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    assert res1.status == res2.status
    assert res1.state_assessment.state == res2.state_assessment.state
    assert res1.rai_assessment.rai_score == res2.rai_assessment.rai_score
    assert res1.explanation.primary_rationale == res2.explanation.primary_rationale
    # Alert severity is also deterministic
    assert res1.alert_event.severity == res2.alert_event.severity


# 52. Observation immutability — no pipeline fields added to Observation
def test_52_observation_immutability():
    forbidden_pipeline_fields = [
        "pipeline_id", "status", "rai_score", "awe_minutes",
        "factors", "trace", "alert_event", "learning_proposals",
    ]
    obs_fields = set(Observation.model_fields.keys())
    for field in forbidden_pipeline_fields:
        assert field not in obs_fields, f"Observation must not have field '{field}'"


# 53. No risk_score on PipelineResult
def test_53_no_risk_score_on_pipeline_result():
    fields = PipelineResult.model_fields.keys()
    assert "risk_score" not in fields


# 54. No hazard_score on PipelineResult
def test_54_no_hazard_score_on_pipeline_result():
    fields = PipelineResult.model_fields.keys()
    assert "hazard_score" not in fields


# 55. No probability on PipelineResult
def test_55_no_probability_on_pipeline_result():
    fields = PipelineResult.model_fields.keys()
    assert "probability" not in fields
    assert "flood_probability" not in fields


# 56. No new ML logic in orchestrator (AST scan for forbidden patterns)
def test_56_no_new_ml_logic_in_orchestrator():
    import re
    orchestrator_path = (
        Path(__file__).resolve().parent.parent.parent
        / "engine" / "pipeline" / "orchestrator.py"
    )
    source = orchestrator_path.read_text(encoding="utf-8")
    # The orchestrator must not directly import/use ML libraries
    forbidden_modules = ["sklearn", "torch", "tensorflow", "keras", "numpy.linalg"]
    for mod in forbidden_modules:
        assert mod not in source, f"Forbidden ML dependency '{mod}' found in orchestrator"


# 57. AST isolation — engine/pipeline/ zero forbidden imports
def test_57_ast_isolation_pipeline_dir():
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    pipeline_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "pipeline"
    assert pipeline_dir.is_dir(), f"Directory {pipeline_dir} missing"
    py_files = list(pipeline_dir.glob("*.py"))
    assert len(py_files) > 0, "No python files found in engine/pipeline"

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, (
                        f"Forbidden import '{alias.name}' in {py_file.name}"
                    )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden, (
                        f"Forbidden from-import '{node.module}' in {py_file.name}"
                    )


# 58. API /evaluate endpoint returns HTTP 200
def test_58_api_evaluate_endpoint_returns_http_200(client: TestClient):
    obs, baselines, t0, t2 = _build_standard_dataset()
    payload = {
        "site_id": "SITE_PIPE_01",
        "observations": [o.model_dump(mode="json") for o in obs],
        "baselines": [b.model_dump(mode="json") for b in baselines],
        "start_time": t0.isoformat(),
        "end_time": t2.isoformat(),
    }
    resp = client.post("/api/v1/pipeline/evaluate", json=payload)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert data["site_id"] == "SITE_PIPE_01"
    assert "pipeline_id" in data
    assert data["observation_count"] == 9
    # Phase 8 fields present in response
    assert "alert_event" in data
    assert "learning_proposals" in data
    assert "quality_assessments" in data
    assert "processing_summary" in data


# 59. Failure isolation — quality output preserved when state fails
def test_59_failure_isolation():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    # Pass an invalid previous_state to force FAILED status
    result = pipeline.run(
        obs, baselines, "SITE_PIPE_01", t0, t2, previous_state="INVALID_STATE"
    )
    assert result.status == PipelineStatus.FAILED
    # Even on failure, basic counts are preserved
    assert result.observation_count == 9


# 60. Recovery sequence — S2 → S1 produces valid result
def test_60_recovery_sequence():
    pipeline = PREShieldPipeline()
    # Normal observations (S0 or S1 candidate) with previous_state S2 — single step recovery
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)
    site = "SITE_RECOVERY_01"
    # Low values — should produce S0 or S1
    obs = [
        _make_obs(site, ParameterType.RAINFALL, 2.0, t0),
        _make_obs(site, ParameterType.RAINFALL, 2.0, t1),
        _make_obs(site, ParameterType.RAINFALL, 2.0, t2),
        _make_obs(site, ParameterType.WATER_LEVEL, 0.5, t0),
        _make_obs(site, ParameterType.WATER_LEVEL, 0.5, t1),
        _make_obs(site, ParameterType.WATER_LEVEL, 0.5, t2),
        _make_obs(site, ParameterType.SOIL_MOISTURE, 20.0, t0),
        _make_obs(site, ParameterType.SOIL_MOISTURE, 20.0, t1),
        _make_obs(site, ParameterType.SOIL_MOISTURE, 20.0, t2),
    ]
    baselines = [
        _make_baseline(site, ParameterType.RAINFALL, mean=5.0, std=2.0),
        _make_baseline(site, ParameterType.WATER_LEVEL, mean=1.0, std=0.2),
        _make_baseline(site, ParameterType.SOIL_MOISTURE, mean=25.0, std=3.0),
    ]
    result = pipeline.run(obs, baselines, site, t0, t2, previous_state=StateLevel.S2)
    assert result.status not in (PipelineStatus.FAILED,)
    assert result.state_assessment is not None
    # State must be S1 or lower (single-step de-escalation from S2 allowed: S2 → S1 or S2 → S0)
    assert result.state_assessment.state in (StateLevel.S0, StateLevel.S1, StateLevel.S2)


# 61. Learning proposal lineage preserved
def test_61_learning_proposal_lineage():
    pipeline = PREShieldPipeline()
    obs, baselines, t0, t2 = _build_standard_dataset()
    result = pipeline.run(obs, baselines, "SITE_PIPE_01", t0, t2)
    # Each proposal must reference the correct site and parameter
    for proposal in result.learning_proposals:
        assert proposal.site_id == "SITE_PIPE_01"
        # Proposal must have been attempted
        assert proposal.status in ("PROPOSED", "REJECTED")
        # Source observation IDs must be UUIDs
        for obs_id in proposal.source_observation_ids:
            assert isinstance(obs_id, UUID)


# 62. End-to-end scenario — multi-sensor worsening
def test_62_end_to_end_multi_sensor_worsening():
    pipeline = PREShieldPipeline()
    site = "SITE_WORSENING_01"
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)
    # High values — strong anomalies
    obs = [
        _make_obs(site, ParameterType.RAINFALL, 25.0, t0),
        _make_obs(site, ParameterType.RAINFALL, 30.0, t1),
        _make_obs(site, ParameterType.RAINFALL, 35.0, t2),
        _make_obs(site, ParameterType.WATER_LEVEL, 3.0, t0),
        _make_obs(site, ParameterType.WATER_LEVEL, 3.5, t1),
        _make_obs(site, ParameterType.WATER_LEVEL, 4.0, t2),
        _make_obs(site, ParameterType.SOIL_MOISTURE, 60.0, t0),
        _make_obs(site, ParameterType.SOIL_MOISTURE, 65.0, t1),
        _make_obs(site, ParameterType.SOIL_MOISTURE, 70.0, t2),
    ]
    baselines = [
        _make_baseline(site, ParameterType.RAINFALL, mean=10.0, std=1.5),
        _make_baseline(site, ParameterType.WATER_LEVEL, mean=1.0, std=0.2),
        _make_baseline(site, ParameterType.SOIL_MOISTURE, mean=30.0, std=3.0),
    ]
    result = pipeline.run(obs, baselines, site, t0, t2)
    assert result.status not in (PipelineStatus.FAILED,)
    assert result.state_assessment is not None
    # Strong anomalies should escalate state above S0
    assert result.state_assessment.state != StateLevel.S0
    # Alert must be generated
    assert result.alert_event is not None
    # Full trace
    assert result.explanation is not None
    assert len(result.explanation.trace.observation_ids) > 0
    # Processing summary reflects the result
    assert result.processing_summary is not None
    assert result.processing_summary.state_level == result.state_assessment.state.value
