"""Tests 51-56: State API endpoint (POST /api/v1/state/evaluate).

Tests:
51. POST /api/v1/state/evaluate returns HTTP 200 with valid StateAssessment response
52. POST /api/v1/state/evaluate with invalid transition returns HTTP 400
53. POST /api/v1/state/evaluate with invalid payload schema returns HTTP 422
54. POST /api/v1/state/evaluate extra fields in request rejected (HTTP 422)
55. POST /api/v1/state/evaluate creates zero database records
56. Response matches StateAssessment schema precisely
"""

from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.models.baseline_profile_db import BaselineProfileDB
from backend.app.models.observation_db import ObservationDB
from engine.state.models import StateAssessment, StateLevel


def make_api_evidence_payload(
    site_id: str = "SITE_API_TEST",
    rainfall_trend: str = "STABLE",
    rainfall_anomalies: int = 0,
    water_trend: str = "STABLE",
    water_anomalies: int = 0,
    anomalous_parameters: list[str] | None = None,
    anomaly_count: int = 0,
) -> dict:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc).isoformat()
    anom_params = anomalous_parameters or []

    rainfall_feature = {
        "site_id": site_id,
        "parameter": "rainfall",
        "window_start": t0,
        "window_end": t0,
        "sample_count": 5,
        "latest_value": 10.0,
        "first_value": 10.0,
        "mean": 10.0,
        "minimum": 10.0,
        "maximum": 10.0,
        "absolute_change": 0.0,
        "rate_of_change": 0.0,
        "trend_direction": rainfall_trend,
        "anomaly_count": rainfall_anomalies,
        "anomaly_ratio": rainfall_anomalies / 5.0,
    }
    water_feature = {
        "site_id": site_id,
        "parameter": "water_level",
        "window_start": t0,
        "window_end": t0,
        "sample_count": 5,
        "latest_value": 1.5,
        "first_value": 1.5,
        "mean": 1.5,
        "minimum": 1.5,
        "maximum": 1.5,
        "absolute_change": 0.0,
        "rate_of_change": 0.0,
        "trend_direction": water_trend,
        "anomaly_count": water_anomalies,
        "anomaly_ratio": water_anomalies / 5.0,
    }
    soil_feature = {
        "site_id": site_id,
        "parameter": "soil_moisture",
        "window_start": t0,
        "window_end": t0,
        "sample_count": 5,
        "latest_value": 25.0,
        "first_value": 25.0,
        "mean": 25.0,
        "minimum": 25.0,
        "maximum": 25.0,
        "absolute_change": 0.0,
        "rate_of_change": 0.0,
        "trend_direction": "STABLE",
        "anomaly_count": 0,
        "anomaly_ratio": 0.0,
    }

    return {
        "site_id": site_id,
        "timestamp": t0,
        "rainfall_feature": rainfall_feature,
        "water_level_feature": water_feature,
        "soil_moisture_feature": soil_feature,
        "available_parameters": ["rainfall", "water_level", "soil_moisture"],
        "missing_parameters": [],
        "coverage_ratio": 1.0,
        "anomaly_count": anomaly_count,
        "anomalous_parameters": anom_params,
    }


# 51. POST /api/v1/state/evaluate returns HTTP 200 with valid StateAssessment response
def test_51_api_evaluate_valid_state(client: TestClient):
    evidence = make_api_evidence_payload(site_id="SITE_51")
    payload = {
        "evidence_snapshot": evidence,
        "previous_state": None,
    }
    response = client.post("/api/v1/state/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["site_id"] == "SITE_51"
    assert data["state"] == "S0"
    assert data["previous_state"] is None
    assert data["state_changed"] is True
    assert data["evidence_coverage"] == 1.0
    assert data["anomaly_count"] == 0
    assert isinstance(data["supporting_reasons"], list)
    assert len(data["supporting_reasons"]) > 0


# 52. POST /api/v1/state/evaluate with invalid transition returns HTTP 400
def test_52_api_evaluate_invalid_transition_rejected(client: TestClient):
    # 2 rising channels with anomalies -> classifies to S2
    evidence = make_api_evidence_payload(
        site_id="SITE_52",
        rainfall_trend="RISING",
        rainfall_anomalies=1,
        water_trend="RISING",
        water_anomalies=1,
        anomalous_parameters=["rainfall", "water_level"],
        anomaly_count=2,
    )
    # Trying to transition directly from S0 to S2
    payload = {
        "evidence_snapshot": evidence,
        "previous_state": "S0",
    }
    response = client.post("/api/v1/state/evaluate", json=payload)
    assert response.status_code == 400
    err = response.json()
    assert "error" in err
    assert err["error"]["code"] == "INVALID_STATE_TRANSITION"
    assert "transition from 'S0' to 'S2'" in err["error"]["message"]


# 53. POST /api/v1/state/evaluate with invalid payload schema returns HTTP 422
def test_53_api_evaluate_invalid_payload_schema(client: TestClient):
    # Missing required evidence_snapshot
    response = client.post("/api/v1/state/evaluate", json={"previous_state": "S0"})
    assert response.status_code == 422


# 54. POST /api/v1/state/evaluate extra fields in request rejected (HTTP 422)
def test_54_api_evaluate_extra_fields_rejected(client: TestClient):
    evidence = make_api_evidence_payload(site_id="SITE_54")
    payload = {
        "evidence_snapshot": evidence,
        "previous_state": None,
        "risk_score": 0.85,  # Forbidden extra field
    }
    response = client.post("/api/v1/state/evaluate", json=payload)
    assert response.status_code == 422


# 55. POST /api/v1/state/evaluate creates zero database records
def test_55_api_evaluate_creates_zero_database_records(client: TestClient, db_session: Session):
    obs_count_before = db_session.query(ObservationDB).count()
    base_count_before = db_session.query(BaselineProfileDB).count()

    evidence = make_api_evidence_payload(site_id="SITE_55")
    payload = {
        "evidence_snapshot": evidence,
        "previous_state": None,
    }
    response = client.post("/api/v1/state/evaluate", json=payload)
    assert response.status_code == 200

    obs_count_after = db_session.query(ObservationDB).count()
    base_count_after = db_session.query(BaselineProfileDB).count()

    assert obs_count_after == obs_count_before
    assert base_count_after == base_count_before


# 56. Response matches StateAssessment schema precisely
def test_56_api_evaluate_schema_matches_state_assessment(client: TestClient):
    evidence = make_api_evidence_payload(
        site_id="SITE_56",
        rainfall_trend="RISING",
        rainfall_anomalies=1,
        anomalous_parameters=["rainfall"],
        anomaly_count=1,
    )
    payload = {
        "evidence_snapshot": evidence,
        "previous_state": "S0",
    }
    response = client.post("/api/v1/state/evaluate", json=payload)
    assert response.status_code == 200

    # Validate that Pydantic can parse response into frozen StateAssessment
    assessment = StateAssessment.model_validate(response.json())
    assert assessment.site_id == "SITE_56"
    assert assessment.state == StateLevel.S1
    assert assessment.previous_state == StateLevel.S0
    assert assessment.state_changed is True
    assert assessment.evidence_coverage == 1.0
    assert assessment.anomaly_count == 1
    assert len(assessment.anomalous_parameters) == 1
    assert len(assessment.supporting_reasons) > 0

    # Check that forbidden fields are absent from response
    raw_data = response.json()
    assert "risk_score" not in raw_data
    assert "probability" not in raw_data
    assert "alert_level" not in raw_data
    assert "action_window" not in raw_data
    assert "rai" not in raw_data
    assert "awe" not in raw_data
