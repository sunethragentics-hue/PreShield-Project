"""Integration tests for Phase 6 Alert & Notification REST API endpoints."""

from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app.database.session import SessionLocal
from backend.app.main import app
from backend.app.models.observation import ParameterType
from engine.alerts.models import AlertSeverity, AlertStatus, NotificationChannel
from engine.state.models import StateLevel

client = TestClient(app)


def _valid_create_payload() -> dict:
    now_iso = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc).isoformat()
    return {
        "state_assessment": {
            "site_id": "SITE_API_01",
            "timestamp": now_iso,
            "state": "S3",
            "previous_state": "S2",
            "state_changed": True,
            "evidence_coverage": 1.0,
            "anomaly_count": 2,
            "anomalous_parameters": ["rainfall", "water_level"],
            "supporting_reasons": ["Moderate worsening multi-sensor evidence."],
        },
        "evidence_snapshot": {
            "site_id": "SITE_API_01",
            "timestamp": now_iso,
            "available_parameters": ["rainfall", "water_level", "soil_moisture"],
            "missing_parameters": [],
            "coverage_ratio": 1.0,
            "anomaly_count": 2,
            "anomalous_parameters": ["rainfall", "water_level"],
        },
        "explanation": None,
        "rai_assessment": None,
        "awe_assessment": None,
        "previous_alert": None,
    }


def test_53_post_alerts_create_returns_200() -> None:
    """Test 53: Verify POST /api/v1/alerts/create succeeds with HTTP 200."""
    payload = _valid_create_payload()
    response = client.post("/api/v1/alerts/create", json=payload)
    assert response.status_code == 200, response.text


def test_54_response_schema_correct() -> None:
    """Test 54: Verify the response matches the AlertEvent schema."""
    payload = _valid_create_payload()
    response = client.post("/api/v1/alerts/create", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["site_id"] == "SITE_API_01"
    assert data["state"] == "S3"
    assert data["severity"] == "WARNING"
    assert data["status"] == "CREATED"
    assert data["evidence_coverage"] == 1.0
    assert data["anomaly_count"] == 2
    assert "rainfall" in data["anomalous_parameters"]
    assert "water_level" in data["anomalous_parameters"]
    assert data["notification_channels"] == ["CONSOLE", "EMAIL"]
    assert "alert_id" in data
    assert "created_at" in data


def test_55_post_alerts_dispatch_returns_200() -> None:
    """Test 55: Verify POST /api/v1/alerts/dispatch succeeds with HTTP 200 and valid NotificationResult."""
    # First create an alert
    create_resp = client.post("/api/v1/alerts/create", json=_valid_create_payload())
    assert create_resp.status_code == 200
    alert_event = create_resp.json()

    dispatch_payload = {
        "alert": alert_event,
        "recipients": {
            "CONSOLE": "operator-1",
            "EMAIL": "ops@preshield.local",
        },
    }
    dispatch_resp = client.post("/api/v1/alerts/dispatch", json=dispatch_payload)
    assert dispatch_resp.status_code == 200, dispatch_resp.text
    res_data = dispatch_resp.json()

    assert res_data["alert_id"] == alert_event["alert_id"]
    assert res_data["overall_status"] == "DISPATCHED"
    assert "CONSOLE" in res_data["successful_channels"]
    assert "EMAIL" in res_data["successful_channels"]
    assert len(res_data["attempts"]) == 2


def test_56_malformed_request_rejected() -> None:
    """Test 56: Verify invalid payload structure returns HTTP 422."""
    response = client.post("/api/v1/alerts/create", json={"incomplete": "data"})
    assert response.status_code == 422


def test_57_extra_fields_rejected() -> None:
    """Test 57: Verify extra='forbid' is enforced via HTTP 422."""
    payload = _valid_create_payload()
    payload["forbidden_extra_arg"] = "disallowed"
    response = client.post("/api/v1/alerts/create", json=payload)
    assert response.status_code == 422

    # Also test dispatch endpoint extra field
    create_resp = client.post("/api/v1/alerts/create", json=_valid_create_payload())
    alert_event = create_resp.json()
    dispatch_payload = {
        "alert": alert_event,
        "forbidden_extra": 123,
    }
    dispatch_resp = client.post("/api/v1/alerts/dispatch", json=dispatch_payload)
    assert dispatch_resp.status_code == 422


def test_58_api_performs_zero_persistence() -> None:
    """Test 58: Verify POST /api/v1/alerts/create and /dispatch write zero database rows."""
    db = SessionLocal()
    try:
        count_obs_before = db.execute(text("SELECT COUNT(*) FROM observations")).scalar() or 0
        count_base_before = db.execute(text("SELECT COUNT(*) FROM baseline_profiles")).scalar() or 0

        # Execute endpoints
        create_resp = client.post("/api/v1/alerts/create", json=_valid_create_payload())
        assert create_resp.status_code == 200
        alert_event = create_resp.json()

        dispatch_resp = client.post("/api/v1/alerts/dispatch", json={"alert": alert_event})
        assert dispatch_resp.status_code == 200

        count_obs_after = db.execute(text("SELECT COUNT(*) FROM observations")).scalar() or 0
        count_base_after = db.execute(text("SELECT COUNT(*) FROM baseline_profiles")).scalar() or 0

        assert count_obs_after == count_obs_before
        assert count_base_after == count_base_before
    finally:
        db.close()
