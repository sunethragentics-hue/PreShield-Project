"""Integration tests for Phase 7 Adaptive Baseline Learning REST API (Tests 51-56).

Rules tested:
- 51. POST /api/v1/learning/evaluate returns 200 with structured LearningDecision
- 52. POST /api/v1/learning/propose returns 200 with structured BaselineUpdateProposal
- 53. POST /api/v1/learning/approve returns 200 with validated proposal
- 54. POST /api/v1/learning/version returns 200 with structured BaselineVersion
- 55. Malformed request rejected with HTTP 422
- 56. Extra fields rejected with HTTP 422
"""

from uuid import uuid4
import pytest
from fastapi.testclient import TestClient


def _sample_observation_payload(obs_id: str | None = None, value: float = 12.5) -> dict:
    return {
        "observation_id": obs_id or str(uuid4()),
        "timestamp": "2026-09-17T12:00:00Z",
        "received_at": "2026-09-17T12:00:01Z",
        "site_id": "SITE-ALPHA",
        "source_id": "SENSOR-01",
        "sensor_id": "SENS-WATER-01",
        "parameter": "water_level",
        "value": value,
        "unit": "m",
        "quality_score": 1.0,
        "reliability_score": 1.0,
        "latitude": 0.0,
        "longitude": 0.0,
        "metadata": {},
    }


def _sample_anomaly_payload(obs_id: str, value: float = 12.5) -> dict:
    return {
        "observation_id": obs_id,
        "site_id": "SITE-ALPHA",
        "parameter": "water_level",
        "status": "NORMAL",
        "value": value,
    }


def test_51_evaluate_endpoint(client: TestClient):
    """POST /api/v1/learning/evaluate returns 200 with LearningDecision."""
    obs = _sample_observation_payload()
    anomaly = _sample_anomaly_payload(obs_id=obs["observation_id"], value=obs["value"])

    payload = {
        "observation": obs,
        "anomaly_assessment": anomaly,
        "expected_site_id": "SITE-ALPHA",
        "expected_parameter": "water_level",
    }
    response = client.post("/api/v1/learning/evaluate", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["decision"] == "ELIGIBLE"
    assert data["site_id"] == "SITE-ALPHA"
    assert data["parameter"] == "water_level"


def test_52_propose_endpoint(client: TestClient):
    """POST /api/v1/learning/propose returns 200 with BaselineUpdateProposal."""
    obs1 = _sample_observation_payload(value=10.0)
    obs2 = _sample_observation_payload(value=20.0)
    obs2["timestamp"] = "2026-09-17T12:05:00Z"
    obs2["received_at"] = "2026-09-17T12:05:01Z"

    anom1 = _sample_anomaly_payload(obs_id=obs1["observation_id"], value=10.0)
    anom2 = _sample_anomaly_payload(obs_id=obs2["observation_id"], value=20.0)

    payload = {
        "existing_baseline": None,
        "observations": [obs1, obs2],
        "anomaly_assessments": [anom1, anom2],
        "site_id": "SITE-ALPHA",
        "parameter": "water_level",
    }
    response = client.post("/api/v1/learning/propose", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "PROPOSED"
    assert data["proposed_sample_count"] == 2
    assert data["proposed_statistics"]["mean"] == 15.0


def test_53_approve_endpoint(client: TestClient):
    """POST /api/v1/learning/approve returns 200 with validated status."""
    id1 = str(uuid4())
    id2 = str(uuid4())
    payload = {
        "proposal": {
            "proposal_id": str(uuid4()),
            "site_id": "SITE-ALPHA",
            "parameter": "water_level",
            "previous_sample_count": 0,
            "added_sample_count": 2,
            "proposed_sample_count": 2,
            "previous_statistics": {
                "sample_count": 0,
                "mean": 0.0,
                "standard_deviation": 0.0,
                "minimum": 0.0,
                "maximum": 0.0,
            },
            "proposed_statistics": {
                "sample_count": 2,
                "mean": 15.0,
                "standard_deviation": 5.0,
                "minimum": 10.0,
                "maximum": 20.0,
            },
            "source_observation_ids": [id1, id2],
            "created_at": "2026-09-17T12:00:00Z",
            "status": "PROPOSED",
            "rejection_reasons": [],
        }
    }
    response = client.post("/api/v1/learning/approve", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "APPROVED"
    assert data["rejection_reasons"] == []


def test_54_version_endpoint(client: TestClient):
    """POST /api/v1/learning/version returns 200 with structured BaselineVersion."""
    id1 = str(uuid4())
    payload = {
        "approved_proposal": {
            "proposal_id": str(uuid4()),
            "site_id": "SITE-ALPHA",
            "parameter": "water_level",
            "previous_sample_count": 0,
            "added_sample_count": 1,
            "proposed_sample_count": 1,
            "previous_statistics": {
                "sample_count": 0,
                "mean": 0.0,
                "standard_deviation": 0.0,
                "minimum": 0.0,
                "maximum": 0.0,
            },
            "proposed_statistics": {
                "sample_count": 1,
                "mean": 12.0,
                "standard_deviation": 0.0,
                "minimum": 12.0,
                "maximum": 12.0,
            },
            "source_observation_ids": [id1],
            "created_at": "2026-09-17T12:00:00Z",
            "status": "APPROVED",
            "rejection_reasons": [],
        },
        "parent_version": None,
    }
    response = client.post("/api/v1/learning/version", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["version_number"] == 1
    assert data["site_id"] == "SITE-ALPHA"
    assert data["parent_version_id"] is None


def test_55_malformed_request_rejected(client: TestClient):
    """Missing required fields return HTTP 422."""
    response = client.post("/api/v1/learning/evaluate", json={})
    assert response.status_code == 422


def test_56_extra_fields_rejected(client: TestClient):
    """Requests containing forbidden extra fields return HTTP 422."""
    payload = {
        "observation": _sample_observation_payload(),
        "extra_unknown_field": "disallowed",
    }
    response = client.post("/api/v1/learning/evaluate", json=payload)
    assert response.status_code == 422
