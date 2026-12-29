"""Tests 1-28 for PRE-SHIELD Phase 4E: Decision Explanation & Evidence Traceability.

Covers:
1. Basic explanation construction
2. site_id propagation
3. state propagation
4. previous_state propagation
5. state_changed propagation
6. evidence_coverage propagation
7. anomaly_count propagation
8. anomalous_parameters propagation
9. rising parameter extraction
10. falling parameter extraction
11. stable parameter extraction
12. missing parameter handling
13. RAI score propagation
14. RAI confidence propagation
15. AWE status propagation
16. AWE estimated minutes propagation
17. Existing state rationale preservation
18. Evidence factor generation
19. EvidenceTrace observation ID preservation
20. EvidenceTrace parameter preservation
21. Deterministic analytical content
22. Observation model immutability
23. No simulator-specific fields
24. Pydantic extra="forbid" enforcement
25. API endpoint HTTP 200 and schema validation
26. Zero database writes
27. Zero external network calls
28. AST isolation check (no sqlalchemy, psycopg, psycopg2, fastapi, requests, httpx, simulator)
"""

import ast
from datetime import datetime, timezone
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
from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.explanation.builder import DecisionExplanationBuilder
from engine.explanation.models import DecisionExplanation, EvidenceTrace, ExplanationFactor
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.models import StateAssessment, StateLevel


# --- Test Fixture Helpers ---

def _make_temporal_feature(
    parameter: ParameterType,
    trend: TrendDirection = TrendDirection.STABLE,
    anomaly_count: int = 0,
    sample_count: int = 5,
    site_id: str = "SITE_EXP_01",
) -> TemporalFeature:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    ratio = float(anomaly_count) / float(sample_count) if sample_count > 0 else 0.0
    return TemporalFeature(
        site_id=site_id,
        parameter=parameter,
        window_start=t0,
        window_end=t0,
        sample_count=sample_count,
        latest_value=10.0,
        first_value=10.0,
        mean=10.0,
        minimum=10.0,
        maximum=10.0,
        absolute_change=0.0,
        rate_of_change=0.0,
        trend_direction=trend,
        anomaly_count=anomaly_count,
        anomaly_ratio=min(ratio, 1.0),
    )


def _make_evidence_snapshot(
    site_id: str = "SITE_EXP_01",
    coverage_ratio: float = 1.0,
    anomaly_count: int = 0,
    anomalous_parameters: list[ParameterType] | None = None,
    rainfall_feature: TemporalFeature | None = None,
    water_level_feature: TemporalFeature | None = None,
    soil_moisture_feature: TemporalFeature | None = None,
    available_parameters: list[ParameterType] | None = None,
) -> EvidenceSnapshot:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    if available_parameters is None:
        available_parameters = [
            p for p, f in [
                (ParameterType.RAINFALL, rainfall_feature),
                (ParameterType.WATER_LEVEL, water_level_feature),
                (ParameterType.SOIL_MOISTURE, soil_moisture_feature),
            ]
            if f is not None
        ]
    return EvidenceSnapshot(
        site_id=site_id,
        timestamp=t0,
        rainfall_feature=rainfall_feature,
        water_level_feature=water_level_feature,
        soil_moisture_feature=soil_moisture_feature,
        available_parameters=available_parameters,
        missing_parameters=[p for p in [ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE] if p not in available_parameters],
        coverage_ratio=coverage_ratio,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
    )


def _make_state_assessment(
    site_id: str = "SITE_EXP_01",
    state: StateLevel = StateLevel.S3,
    previous_state: StateLevel | None = StateLevel.S2,
    state_changed: bool = True,
    evidence_coverage: float = 1.0,
    anomaly_count: int = 2,
    anomalous_parameters: list[ParameterType] | None = None,
    supporting_reasons: list[str] | None = None,
) -> StateAssessment:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    return StateAssessment(
        site_id=site_id,
        timestamp=t0,
        state=state,
        previous_state=previous_state,
        state_changed=state_changed,
        evidence_coverage=evidence_coverage,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
        supporting_reasons=supporting_reasons or ["Strong multi-sensor worsening evidence detected."],
    )


def _make_rai(
    site_id: str = "SITE_EXP_01",
    state: StateLevel = StateLevel.S3,
    rai_score: float = 0.77,
    confidence: float = 1.0,
) -> RAIAssessment:
    return RAIAssessment(
        site_id=site_id,
        state=state,
        evidence_coverage=1.0,
        anomaly_ratio=0.2,
        rising_parameter_count=2,
        anomalous_parameter_count=2,
        rai_score=rai_score,
        confidence=confidence,
        reasons=["Evaluated synthetic prototype RAI score: 0.7700."],
    )


def _make_awe(
    site_id: str = "SITE_EXP_01",
    state: StateLevel = StateLevel.S3,
    rai_score: float = 0.77,
    window: float | None = 36.9,
    status: AWEStatus = AWEStatus.ESTIMATED,
) -> AWEAssessment:
    return AWEAssessment(
        site_id=site_id,
        state=state,
        rai_score=rai_score,
        estimated_window_minutes=window,
        confidence=1.0,
        status=status,
        reasons=["Synthetic prototype action window evaluated."],
    )


# --- Tests 1-28 ---

# 1. Basic explanation construction
def test_1_basic_explanation_construction():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.RISING, 1)
    water = _make_temporal_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, 1)
    soil = _make_temporal_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, 0)
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        water_level_feature=water,
        soil_moisture_feature=soil,
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    state = _make_state_assessment()
    rai = _make_rai()
    awe = _make_awe()
    obs_id = uuid4()

    explanation = builder.build(
        state_assessment=state,
        evidence_snapshot=evidence,
        rai_assessment=rai,
        awe_assessment=awe,
        observation_ids=[obs_id],
    )

    assert isinstance(explanation, DecisionExplanation)
    assert isinstance(explanation.explanation_id, UUID)
    assert explanation.site_id == "SITE_EXP_01"
    assert explanation.state == StateLevel.S3
    assert explanation.trace.observation_ids == [obs_id]


# 2. site_id propagation
def test_2_site_id_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot(site_id="BASIN_WEST_09")
    state = _make_state_assessment(site_id="BASIN_WEST_09")
    explanation = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert explanation.site_id == "BASIN_WEST_09"


# 3. state propagation
def test_3_state_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment(state=StateLevel.S4)
    explanation = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert explanation.state == StateLevel.S4


# 4. previous_state propagation
def test_4_previous_state_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state_with_prev = _make_state_assessment(previous_state=StateLevel.S1)
    explanation = builder.build(state_assessment=state_with_prev, evidence_snapshot=evidence)
    assert explanation.previous_state == StateLevel.S1

    state_initial = _make_state_assessment(previous_state=None)
    explanation_initial = builder.build(state_assessment=state_initial, evidence_snapshot=evidence)
    assert explanation_initial.previous_state is None


# 5. state_changed propagation
def test_5_state_changed_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()

    state_changed = _make_state_assessment(state_changed=True)
    exp1 = builder.build(state_assessment=state_changed, evidence_snapshot=evidence)
    assert exp1.state_changed is True

    state_unchanged = _make_state_assessment(state_changed=False)
    exp2 = builder.build(state_assessment=state_unchanged, evidence_snapshot=evidence)
    assert exp2.state_changed is False


# 6. evidence_coverage propagation
def test_6_evidence_coverage_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot(coverage_ratio=0.67)
    state = _make_state_assessment(evidence_coverage=0.67)
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.evidence_coverage == 0.67


# 7. anomaly_count propagation
def test_7_anomaly_count_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot(anomaly_count=7)
    state = _make_state_assessment(anomaly_count=7)
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.anomaly_count == 7


# 8. anomalous_parameters propagation
def test_8_anomalous_parameters_propagation():
    builder = DecisionExplanationBuilder()
    anom_params = [ParameterType.RAINFALL, ParameterType.SOIL_MOISTURE]
    evidence = _make_evidence_snapshot(anomalous_parameters=anom_params)
    state = _make_state_assessment(anomalous_parameters=anom_params)
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.anomalous_parameters == anom_params


# 9. rising parameter extraction
def test_9_rising_parameter_extraction():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.RISING)
    water = _make_temporal_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING)
    soil = _make_temporal_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE)
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        water_level_feature=water,
        soil_moisture_feature=soil,
    )
    state = _make_state_assessment()
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.rising_parameters == [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]


# 10. falling parameter extraction
def test_10_falling_parameter_extraction():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.FALLING)
    water = _make_temporal_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE)
    soil = _make_temporal_feature(ParameterType.SOIL_MOISTURE, TrendDirection.FALLING)
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        water_level_feature=water,
        soil_moisture_feature=soil,
    )
    state = _make_state_assessment()
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.falling_parameters == [ParameterType.RAINFALL, ParameterType.SOIL_MOISTURE]


# 11. stable parameter extraction
def test_11_stable_parameter_extraction():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.STABLE)
    water = _make_temporal_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE)
    soil = _make_temporal_feature(ParameterType.SOIL_MOISTURE, TrendDirection.RISING)
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        water_level_feature=water,
        soil_moisture_feature=soil,
    )
    state = _make_state_assessment()
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.stable_parameters == [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]


# 12. missing parameter handling
def test_12_missing_parameter_handling():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.RISING)
    # water_level and soil_moisture are None
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        water_level_feature=None,
        soil_moisture_feature=None,
        coverage_ratio=0.33,
        available_parameters=[ParameterType.RAINFALL],
    )
    state = _make_state_assessment(evidence_coverage=0.33)
    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.rising_parameters == [ParameterType.RAINFALL]
    assert exp.falling_parameters == []
    assert exp.stable_parameters == []
    assert exp.evidence_coverage == 0.33


# 13. RAI score propagation
def test_13_rai_score_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment()
    rai = _make_rai(rai_score=0.85)

    exp_with_rai = builder.build(state_assessment=state, evidence_snapshot=evidence, rai_assessment=rai)
    assert exp_with_rai.rai_score == 0.85

    exp_without_rai = builder.build(state_assessment=state, evidence_snapshot=evidence, rai_assessment=None)
    assert exp_without_rai.rai_score is None


# 14. RAI confidence propagation
def test_14_rai_confidence_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment()
    rai = _make_rai(confidence=0.75)

    exp_with_rai = builder.build(state_assessment=state, evidence_snapshot=evidence, rai_assessment=rai)
    assert exp_with_rai.rai_confidence == 0.75

    exp_without_rai = builder.build(state_assessment=state, evidence_snapshot=evidence, rai_assessment=None)
    assert exp_without_rai.rai_confidence is None


# 15. AWE status propagation
def test_15_awe_status_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment()
    awe = _make_awe(status=AWEStatus.ESTIMATED)

    exp_with_awe = builder.build(state_assessment=state, evidence_snapshot=evidence, awe_assessment=awe)
    assert exp_with_awe.awe_status == "ESTIMATED"

    exp_without_awe = builder.build(state_assessment=state, evidence_snapshot=evidence, awe_assessment=None)
    assert exp_without_awe.awe_status is None


# 16. AWE estimated minutes propagation
def test_16_awe_estimated_minutes_propagation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment()
    awe = _make_awe(window=42.5)

    exp_with_awe = builder.build(state_assessment=state, evidence_snapshot=evidence, awe_assessment=awe)
    assert exp_with_awe.awe_estimated_minutes == 42.5

    exp_without_awe = builder.build(state_assessment=state, evidence_snapshot=evidence, awe_assessment=None)
    assert exp_without_awe.awe_estimated_minutes is None


# 17. Existing state rationale preservation
def test_17_existing_state_rationale_preservation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    custom_rationale = "Custom state transition reasoning from upstream classifier."
    state = _make_state_assessment(supporting_reasons=[custom_rationale])

    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.primary_rationale == custom_rationale


# 18. Evidence factor generation
def test_18_evidence_factor_generation():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.RISING, 1)
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        available_parameters=[ParameterType.RAINFALL],
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    state = _make_state_assessment()
    rai = _make_rai()
    awe = _make_awe()

    exp = builder.build(
        state_assessment=state,
        evidence_snapshot=evidence,
        rai_assessment=rai,
        awe_assessment=awe,
    )
    factors_map = {f.factor: f for f in exp.factors}

    assert "evidence_coverage" in factors_map
    assert "state_transition" in factors_map
    assert "anomaly_channels" in factors_map
    assert "rising_channels" in factors_map
    assert "rainfall_trend" in factors_map
    assert "rai_score" in factors_map
    assert "awe_status" in factors_map
    assert "awe_window" in factors_map

    for factor in exp.factors:
        assert isinstance(factor, ExplanationFactor)
        assert len(factor.factor) > 0
        assert len(factor.description) > 0


# 19. EvidenceTrace observation ID preservation
def test_19_evidence_trace_observation_id_preservation():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment()
    ids = [uuid4(), uuid4(), uuid4()]

    exp = builder.build(state_assessment=state, evidence_snapshot=evidence, observation_ids=ids)
    assert exp.trace.observation_ids == ids

    exp_empty = builder.build(state_assessment=state, evidence_snapshot=evidence, observation_ids=None)
    assert exp_empty.trace.observation_ids == []


# 20. EvidenceTrace parameter preservation
def test_20_evidence_trace_parameter_preservation():
    builder = DecisionExplanationBuilder()
    params = [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]
    evidence = _make_evidence_snapshot(available_parameters=params)
    state = _make_state_assessment()

    exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
    assert exp.trace.parameters == params
    assert exp.trace.anomaly_count == evidence.anomaly_count
    assert exp.trace.coverage_ratio == evidence.coverage_ratio


# 21. Deterministic analytical content
def test_21_deterministic_analytical_content():
    builder = DecisionExplanationBuilder()
    rain = _make_temporal_feature(ParameterType.RAINFALL, TrendDirection.RISING, 1)
    water = _make_temporal_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, 1)
    soil = _make_temporal_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, 0)
    evidence = _make_evidence_snapshot(
        rainfall_feature=rain,
        water_level_feature=water,
        soil_moisture_feature=soil,
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    state = _make_state_assessment()
    rai = _make_rai()
    awe = _make_awe()
    ids = [uuid4()]

    exp1 = builder.build(state, evidence, rai, awe, ids)
    exp2 = builder.build(state, evidence, rai, awe, ids)

    assert exp1.site_id == exp2.site_id
    assert exp1.state == exp2.state
    assert exp1.previous_state == exp2.previous_state
    assert exp1.state_changed == exp2.state_changed
    assert exp1.evidence_coverage == exp2.evidence_coverage
    assert exp1.anomaly_count == exp2.anomaly_count
    assert exp1.anomalous_parameters == exp2.anomalous_parameters
    assert exp1.rising_parameters == exp2.rising_parameters
    assert exp1.falling_parameters == exp2.falling_parameters
    assert exp1.stable_parameters == exp2.stable_parameters
    assert exp1.rai_score == exp2.rai_score
    assert exp1.rai_confidence == exp2.rai_confidence
    assert exp1.awe_status == exp2.awe_status
    assert exp1.awe_estimated_minutes == exp2.awe_estimated_minutes
    assert exp1.primary_rationale == exp2.primary_rationale
    assert len(exp1.factors) == len(exp2.factors)
    for f1, f2 in zip(exp1.factors, exp2.factors):
        assert f1.factor == f2.factor
        assert f1.value == f2.value
        assert f1.description == f2.description
    assert exp1.trace.observation_ids == exp2.trace.observation_ids
    assert exp1.trace.parameters == exp2.trace.parameters


# 22. Observation model immutability
def test_22_observation_model_immutability():
    fields = Observation.model_fields.keys()
    assert "explanation_id" not in fields
    assert "factors" not in fields
    assert "trace" not in fields
    assert "primary_rationale" not in fields
    assert "rising_parameters" not in fields
    assert "awe_status" not in fields
    assert "rai_score" not in fields


# 23. No simulator-specific fields
def test_23_no_simulator_specific_fields():
    exp_fields = DecisionExplanation.model_fields.keys()
    trace_fields = EvidenceTrace.model_fields.keys()
    factor_fields = ExplanationFactor.model_fields.keys()

    for forbidden in ["scenario_name", "virtual_sensor", "tick", "simulation_step"]:
        assert forbidden not in exp_fields
        assert forbidden not in trace_fields
        assert forbidden not in factor_fields


# 24. Pydantic extra="forbid" enforcement
def test_24_extra_forbid_enforced():
    now = datetime.now(timezone.utc)
    trace = EvidenceTrace(
        observation_ids=[],
        parameters=[ParameterType.RAINFALL],
        anomaly_count=0,
        coverage_ratio=1.0,
    )

    with pytest.raises(ValidationError):
        EvidenceTrace(
            observation_ids=[],
            parameters=[ParameterType.RAINFALL],
            anomaly_count=0,
            coverage_ratio=1.0,
            extra_field="disallowed",
        )

    with pytest.raises(ValidationError):
        ExplanationFactor(
            factor="test_factor",
            value="1.0",
            description="A test factor description.",
            extra_field="disallowed",
        )

    with pytest.raises(ValidationError):
        DecisionExplanation(
            site_id="SITE_TEST",
            timestamp=now,
            state=StateLevel.S1,
            state_changed=False,
            evidence_coverage=1.0,
            anomaly_count=0,
            primary_rationale="Test rationale",
            trace=trace,
            extra_field="disallowed",
        )


# 25. API endpoint HTTP 200 and schema validation
def test_25_api_endpoint_http_200_and_schema_validation(client: TestClient):
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc).isoformat()
    site_id = "SITE_API_EXP_TEST"
    payload = {
        "state_assessment": {
            "site_id": site_id,
            "timestamp": t0,
            "state": "S3",
            "previous_state": "S2",
            "state_changed": True,
            "evidence_coverage": 1.0,
            "anomaly_count": 2,
            "anomalous_parameters": ["rainfall", "water_level"],
            "supporting_reasons": ["Strong multi-sensor worsening evidence detected."],
        },
        "evidence_snapshot": {
            "site_id": site_id,
            "timestamp": t0,
            "rainfall_feature": {
                "site_id": site_id,
                "parameter": "rainfall",
                "window_start": t0,
                "window_end": t0,
                "sample_count": 5,
                "latest_value": 15.0,
                "first_value": 10.0,
                "mean": 12.5,
                "minimum": 10.0,
                "maximum": 15.0,
                "absolute_change": 5.0,
                "rate_of_change": 1.0,
                "trend_direction": "RISING",
                "anomaly_count": 1,
                "anomaly_ratio": 0.2,
            },
            "water_level_feature": {
                "site_id": site_id,
                "parameter": "water_level",
                "window_start": t0,
                "window_end": t0,
                "sample_count": 5,
                "latest_value": 2.0,
                "first_value": 1.5,
                "mean": 1.75,
                "minimum": 1.5,
                "maximum": 2.0,
                "absolute_change": 0.5,
                "rate_of_change": 0.1,
                "trend_direction": "RISING",
                "anomaly_count": 1,
                "anomaly_ratio": 0.2,
            },
            "soil_moisture_feature": {
                "site_id": site_id,
                "parameter": "soil_moisture",
                "window_start": t0,
                "window_end": t0,
                "sample_count": 5,
                "latest_value": 30.0,
                "first_value": 30.0,
                "mean": 30.0,
                "minimum": 30.0,
                "maximum": 30.0,
                "absolute_change": 0.0,
                "rate_of_change": 0.0,
                "trend_direction": "STABLE",
                "anomaly_count": 0,
                "anomaly_ratio": 0.0,
            },
            "available_parameters": ["rainfall", "water_level", "soil_moisture"],
            "missing_parameters": [],
            "coverage_ratio": 1.0,
            "anomaly_count": 2,
            "anomalous_parameters": ["rainfall", "water_level"],
        },
        "rai_assessment": {
            "site_id": site_id,
            "state": "S3",
            "evidence_coverage": 1.0,
            "anomaly_ratio": 0.2,
            "rising_parameter_count": 2,
            "anomalous_parameter_count": 2,
            "rai_score": 0.77,
            "confidence": 1.0,
            "reasons": ["Synthetic prototype RAI score: 0.7700."],
        },
        "awe_assessment": {
            "site_id": site_id,
            "state": "S3",
            "rai_score": 0.77,
            "estimated_window_minutes": 36.9,
            "confidence": 1.0,
            "status": "ESTIMATED",
            "reasons": ["Synthetic prototype action window evaluated."],
        },
        "observation_ids": [str(uuid4()), str(uuid4())],
    }

    resp = client.post("/api/v1/explanation/build", json=payload)
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert data["site_id"] == site_id
    assert data["state"] == "S3"
    assert data["previous_state"] == "S2"
    assert data["state_changed"] is True
    assert data["evidence_coverage"] == 1.0
    assert data["anomaly_count"] == 2
    assert data["anomalous_parameters"] == ["rainfall", "water_level"]
    assert data["rising_parameters"] == ["rainfall", "water_level"]
    assert data["stable_parameters"] == ["soil_moisture"]
    assert data["rai_score"] == 0.77
    assert data["awe_status"] == "ESTIMATED"
    assert data["awe_estimated_minutes"] == 36.9
    assert len(data["factors"]) > 0
    assert len(data["trace"]["observation_ids"]) == 2

    # Extra fields must be rejected with 422
    payload_extra = dict(payload)
    payload_extra["extra_unrecognized_key"] = "forbidden"
    resp_extra = client.post("/api/v1/explanation/build", json=payload_extra)
    assert resp_extra.status_code == 422


# 26. Zero database writes
def test_26_zero_database_writes(client: TestClient, db_session: Session):
    obs_count_before = db_session.query(ObservationDB).count()
    baseline_count_before = db_session.query(BaselineProfileDB).count()

    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc).isoformat()
    payload = {
        "state_assessment": {
            "site_id": "SITE_NO_DB",
            "timestamp": t0,
            "state": "S0",
            "previous_state": None,
            "state_changed": True,
            "evidence_coverage": 1.0,
            "anomaly_count": 0,
            "anomalous_parameters": [],
            "supporting_reasons": ["Normal baseline state."],
        },
        "evidence_snapshot": {
            "site_id": "SITE_NO_DB",
            "timestamp": t0,
            "available_parameters": [],
            "missing_parameters": ["rainfall", "water_level", "soil_moisture"],
            "coverage_ratio": 0.0,
            "anomaly_count": 0,
            "anomalous_parameters": [],
        },
    }

    resp = client.post("/api/v1/explanation/build", json=payload)
    assert resp.status_code == 200

    obs_count_after = db_session.query(ObservationDB).count()
    baseline_count_after = db_session.query(BaselineProfileDB).count()

    assert obs_count_before == obs_count_after
    assert baseline_count_before == baseline_count_after


# 27. Zero external network calls
def test_27_zero_external_network_calls():
    builder = DecisionExplanationBuilder()
    evidence = _make_evidence_snapshot()
    state = _make_state_assessment()

    # Monkeypatch socket to ensure no network calls can occur
    orig_connect = socket.socket.connect

    def forbidden_connect(*args, **kwargs):
        raise RuntimeError("External network call detected during pure analytical explanation!")

    socket.socket.connect = forbidden_connect
    try:
        exp = builder.build(state_assessment=state, evidence_snapshot=evidence)
        assert isinstance(exp, DecisionExplanation)
    finally:
        socket.socket.connect = orig_connect


# 28. AST isolation check
def test_28_ast_isolation_check():
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    explanation_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "explanation"
    assert explanation_dir.is_dir(), f"Directory {explanation_dir} does not exist"
    py_files = list(explanation_dir.glob("*.py"))
    assert len(py_files) > 0, "No python files found in engine/explanation"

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
