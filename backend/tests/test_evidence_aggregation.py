"""Unit and integration tests for multi-sensor evidence aggregation (engine/features/evidence.py).

Covers:
21. All three sensors available
22. One sensor missing
23. Two sensors missing
24. Coverage ratio calculations (1.0, 0.6667, 0.3333)
25. Anomalous parameter detection
26. Observation/anomaly ID matching
27. Reordered sensor observations
28. Missing parameter handling
29. Sensor failure scenario compatibility
30. Conflicting evidence remains descriptive
31. Verification: No risk_score field in EvidenceSnapshot
32. Verification: No hazard_state field in EvidenceSnapshot
33. Verification: No alert_level field in EvidenceSnapshot
34. AST isolation: engine/features/ modules contain no forbidden imports
35. API integration test: POST /api/v1/features/temporal
"""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.features.evidence import CANONICAL_PARAMETERS, EvidenceAggregator, EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection


def make_obs(
    site_id: str = "SITE_ALPHA",
    parameter: ParameterType = ParameterType.WATER_LEVEL,
    value: float = 2.0,
    unit: str = "m",
    timestamp: datetime | None = None,
    quality_score: float = 1.0,
    reliability_score: float = 1.0,
    observation_id: UUID | None = None,
) -> Observation:
    """Helper to generate valid canonical Observation instances."""
    return Observation(
        observation_id=observation_id or uuid4(),
        timestamp=timestamp or datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        site_id=site_id,
        source_id="test_source",
        sensor_id="sensor_01",
        parameter=parameter,
        value=value,
        unit=unit,
        quality_score=quality_score,
        reliability_score=reliability_score,
    )


# 21. All three sensors available
def test_21_all_three_sensors_available():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=10.0, timestamp=t0),
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=15.0, timestamp=t0 + timedelta(minutes=10)),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.0, timestamp=t0),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.4, timestamp=t0 + timedelta(minutes=10)),
        make_obs(parameter=ParameterType.SOIL_MOISTURE, unit="%", value=40.0, timestamp=t0),
        make_obs(parameter=ParameterType.SOIL_MOISTURE, unit="%", value=42.0, timestamp=t0 + timedelta(minutes=10)),
    ]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t0 + timedelta(minutes=15))
    assert snapshot.rainfall_feature is not None
    assert snapshot.water_level_feature is not None
    assert snapshot.soil_moisture_feature is not None
    assert snapshot.available_parameters == [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ]
    assert snapshot.missing_parameters == []
    assert snapshot.coverage_ratio == 1.0


# 22. One sensor missing
def test_22_one_sensor_missing():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    # Only rainfall and water level present; soil moisture missing
    obs = [
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=10.0, timestamp=t0),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.0, timestamp=t0),
    ]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t0 + timedelta(minutes=10))
    assert snapshot.rainfall_feature is not None
    assert snapshot.water_level_feature is not None
    assert snapshot.soil_moisture_feature is None
    assert snapshot.available_parameters == [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]
    assert snapshot.missing_parameters == [ParameterType.SOIL_MOISTURE]
    assert round(snapshot.coverage_ratio, 4) == round(2.0 / 3.0, 4)


# 23. Two sensors missing
def test_23_two_sensors_missing():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    # Only rainfall present
    obs = [
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=10.0, timestamp=t0),
    ]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t0 + timedelta(minutes=10))
    assert snapshot.rainfall_feature is not None
    assert snapshot.water_level_feature is None
    assert snapshot.soil_moisture_feature is None
    assert snapshot.available_parameters == [ParameterType.RAINFALL]
    assert snapshot.missing_parameters == [ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE]
    assert round(snapshot.coverage_ratio, 4) == round(1.0 / 3.0, 4)


# 24. Coverage ratio calculations
def test_24_coverage_ratio_all_cases():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

    # 0 sensors
    snap0 = aggregator.aggregate([], None, "SITE_ALPHA", t0)
    assert snap0.coverage_ratio == 0.0

    # 1 sensor -> 1/3
    obs1 = [make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", timestamp=t0)]
    snap1 = aggregator.aggregate(obs1, None, "SITE_ALPHA", t0)
    assert round(snap1.coverage_ratio, 4) == round(1.0 / 3.0, 4)

    # 2 sensors -> 2/3
    obs2 = obs1 + [make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", timestamp=t0)]
    snap2 = aggregator.aggregate(obs2, None, "SITE_ALPHA", t0)
    assert round(snap2.coverage_ratio, 4) == round(2.0 / 3.0, 4)

    # 3 sensors -> 1.0
    obs3 = obs2 + [make_obs(parameter=ParameterType.SOIL_MOISTURE, unit="%", timestamp=t0)]
    snap3 = aggregator.aggregate(obs3, None, "SITE_ALPHA", t0)
    assert snap3.coverage_ratio == 1.0


# 25. Anomalous parameter detection
def test_25_anomalous_parameter_detection():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    rain_id = uuid4()
    water_id = uuid4()

    obs = [
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=50.0, timestamp=t0, observation_id=rain_id),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.0, timestamp=t0, observation_id=water_id),
    ]

    assessments = [
        AnomalyAssessment(
            observation_id=rain_id,
            site_id="SITE_ALPHA",
            parameter=ParameterType.RAINFALL,
            status=AnomalyStatus.ANOMALOUS,
            value=50.0,
        ),
        AnomalyAssessment(
            observation_id=water_id,
            site_id="SITE_ALPHA",
            parameter=ParameterType.WATER_LEVEL,
            status=AnomalyStatus.NORMAL,
            value=2.0,
        ),
    ]

    snapshot = aggregator.aggregate(obs, assessments, "SITE_ALPHA", t0 + timedelta(minutes=10))
    assert snapshot.anomaly_count == 1
    assert snapshot.anomalous_parameters == [ParameterType.RAINFALL]


# 26. Observation/anomaly ID matching
def test_26_observation_anomaly_id_matching():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    id_matched = uuid4()
    id_unmatched = uuid4()

    obs = [
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=3.0, timestamp=t0, observation_id=id_matched),
    ]

    # Assessment belongs to a different observation id
    assessments = [
        AnomalyAssessment(
            observation_id=id_unmatched,
            site_id="SITE_ALPHA",
            parameter=ParameterType.WATER_LEVEL,
            status=AnomalyStatus.ANOMALOUS,
            value=9.0,
        ),
    ]

    snapshot = aggregator.aggregate(obs, assessments, "SITE_ALPHA", t0 + timedelta(minutes=10))
    assert snapshot.anomaly_count == 0
    assert snapshot.anomalous_parameters == []


# 27. Reordered sensor observations
def test_27_reordered_observations_preserve_canonical_order():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    # Observations passed in reversed order: soil, water, rain
    obs = [
        make_obs(parameter=ParameterType.SOIL_MOISTURE, unit="%", value=45.0, timestamp=t0),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.5, timestamp=t0),
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=12.0, timestamp=t0),
    ]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t0 + timedelta(minutes=10))
    # Available parameters must be strictly canonical: rainfall, water_level, soil_moisture
    assert snapshot.available_parameters == [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ]


# 28. Missing parameter handling
def test_28_missing_parameters_in_canonical_order():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    # Only water level present
    obs = [make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.5, timestamp=t0)]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t0 + timedelta(minutes=10))
    assert snapshot.missing_parameters == [
        ParameterType.RAINFALL,
        ParameterType.SOIL_MOISTURE,
    ]


# 29. Sensor failure scenario compatibility
def test_29_sensor_failure_scenario_omits_dropped_sensor():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    # Simulates sensor failure where soil moisture sensor dropped out
    obs = [
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=5.0, timestamp=t0),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=1.8, timestamp=t0),
    ]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t0 + timedelta(minutes=10))
    assert ParameterType.SOIL_MOISTURE in snapshot.missing_parameters
    assert snapshot.soil_moisture_feature is None
    assert snapshot.coverage_ratio == pytest.approx(2.0 / 3.0)


# 30. Conflicting evidence preserved descriptively
def test_30_conflicting_evidence_remains_purely_descriptive():
    aggregator = EvidenceAggregator()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=20)

    # Conflicting scenario: heavy rain rising, water level falling, soil moisture saturated
    obs = [
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=10.0, timestamp=t0),
        make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=50.0, timestamp=t1),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=3.0, timestamp=t0),
        make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=1.5, timestamp=t1),
        make_obs(parameter=ParameterType.SOIL_MOISTURE, unit="%", value=85.0, timestamp=t0),
        make_obs(parameter=ParameterType.SOIL_MOISTURE, unit="%", value=90.0, timestamp=t1),
    ]

    snapshot = aggregator.aggregate(obs, None, "SITE_ALPHA", t1)
    assert snapshot.rainfall_feature.trend_direction == TrendDirection.RISING
    assert snapshot.water_level_feature.trend_direction == TrendDirection.FALLING
    assert snapshot.soil_moisture_feature.trend_direction == TrendDirection.RISING
    # No conflict_score attribute exists on snapshot
    assert not hasattr(snapshot, "conflict_score")


# 31. Verification: No risk_score field exists
def test_31_no_risk_score_field():
    snapshot_fields = EvidenceSnapshot.model_fields.keys()
    assert "risk_score" not in snapshot_fields
    assert "risk" not in snapshot_fields


# 32. Verification: No hazard_state field exists
def test_32_no_hazard_state_field():
    snapshot_fields = EvidenceSnapshot.model_fields.keys()
    assert "hazard_state" not in snapshot_fields
    assert "state" not in snapshot_fields
    assert "s0" not in str(snapshot_fields).lower()


# 33. Verification: No alert_level field exists
def test_33_no_alert_level_field():
    snapshot_fields = EvidenceSnapshot.model_fields.keys()
    assert "alert_level" not in snapshot_fields
    assert "alert" not in snapshot_fields
    assert "action_window" not in snapshot_fields


# 34. AST isolation: engine/features/ contains no forbidden imports
def test_34_engine_features_ast_isolation():
    forbidden_prefixes = ("sqlalchemy", "psycopg", "fastapi", "simulator", "httpx")
    paths = [
        Path("engine/features/models.py"),
        Path("engine/features/temporal.py"),
        Path("engine/features/evidence.py"),
        Path("engine/features/__init__.py"),
    ]

    for p in paths:
        assert p.exists(), f"File {p} must exist"
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for name in node.names:
                    for forbidden in forbidden_prefixes:
                        assert not name.name.startswith(forbidden), (
                            f"{p} imports forbidden module '{name.name}'"
                        )
            elif isinstance(node, ast.ImportFrom) and node.module:
                for forbidden in forbidden_prefixes:
                    assert not node.module.startswith(forbidden), (
                        f"{p} imports forbidden module '{node.module}'"
                    )


# 35. API integration test: POST /api/v1/features/temporal
def test_35_api_temporal_features_endpoint(client: TestClient):
    site_id = f"SITE_API_FEATURE_{uuid4().hex[:8]}"
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=30)

    # Ingest 2 observations via API
    obs_batch = [
        {
            "observation_id": str(uuid4()),
            "timestamp": t0.isoformat(),
            "site_id": site_id,
            "source_id": "api_test",
            "parameter": "water_level",
            "value": 2.0,
            "unit": "m",
            "quality_score": 1.0,
            "reliability_score": 1.0,
        },
        {
            "observation_id": str(uuid4()),
            "timestamp": t1.isoformat(),
            "site_id": site_id,
            "source_id": "api_test",
            "parameter": "water_level",
            "value": 2.6,
            "unit": "m",
            "quality_score": 1.0,
            "reliability_score": 1.0,
        },
    ]

    ingest_res = client.post("/api/v1/observations/batch", json={"observations": obs_batch})
    assert ingest_res.status_code == 201

    # Request temporal feature
    req_payload = {
        "site_id": site_id,
        "parameter": "water_level",
        "start_time": (t0 - timedelta(minutes=5)).isoformat(),
        "end_time": (t1 + timedelta(minutes=5)).isoformat(),
    }

    feat_res = client.post("/api/v1/features/temporal", json=req_payload)
    assert feat_res.status_code == 200

    data = feat_res.json()
    assert data["site_id"] == site_id
    assert data["parameter"] == "water_level"
    assert data["sample_count"] == 2
    assert data["first_value"] == 2.0
    assert data["latest_value"] == 2.6
    assert data["trend_direction"] == "RISING"
    assert round(data["absolute_change"], 4) == 0.6
    assert round(data["rate_of_change"], 4) == round(0.6 / 30.0, 4)

