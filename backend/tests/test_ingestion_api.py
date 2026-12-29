"""API tests for single and batch observation ingestion endpoints."""

from datetime import datetime, timezone
import uuid
from fastapi.testclient import TestClient


def _sample_payload(
    observation_id: str | None = None,
    parameter: str = "rainfall",
    quality_score: float = 0.98,
    reliability_score: float = 0.95,
    site_id: str = "SITE-001",
    value: float = 48.2,
) -> dict:
    return {
        "observation_id": observation_id or str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "site_id": site_id,
        "source_id": "SIM",
        "sensor_id": "RAIN-001",
        "parameter": parameter,
        "value": value,
        "unit": "mm/hr",
        "quality_score": quality_score,
        "reliability_score": reliability_score,
        "latitude": 12.9716,
        "longitude": 77.5946,
        "metadata": {"test": True},
    }


def test_1_valid_single_observation(client: TestClient) -> None:
    """1. Verify valid single observation returns HTTP 201 with accepted status and UUID."""
    payload = _sample_payload()
    response = client.post("/api/v1/observations", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "accepted"
    assert data["observation_id"] == payload["observation_id"]


def test_2_invalid_observation_uuid(client: TestClient) -> None:
    """2. Verify non-UUID observation_id returns HTTP 422 validation error."""
    payload = _sample_payload(observation_id="invalid-not-a-uuid")
    response = client.post("/api/v1/observations", json=payload)
    assert response.status_code == 422
    assert "error" in response.json()


def test_3_invalid_quality_score(client: TestClient) -> None:
    """3. Verify quality_score > 1.0 returns HTTP 422 validation error."""
    payload = _sample_payload(quality_score=1.5)
    response = client.post("/api/v1/observations", json=payload)
    assert response.status_code == 422


def test_4_invalid_reliability_score(client: TestClient) -> None:
    """4. Verify reliability_score < 0.0 returns HTTP 422 validation error."""
    payload = _sample_payload(reliability_score=-0.1)
    response = client.post("/api/v1/observations", json=payload)
    assert response.status_code == 422


def test_5_invalid_parameter(client: TestClient) -> None:
    """5. Verify unsupported parameter type returns HTTP 422 validation error."""
    payload = _sample_payload(parameter="tsunami")
    response = client.post("/api/v1/observations", json=payload)
    assert response.status_code == 422


def test_6_missing_required_field(client: TestClient) -> None:
    """6. Verify payload missing required field returns HTTP 422."""
    payload = _sample_payload()
    del payload["site_id"]
    response = client.post("/api/v1/observations", json=payload)
    assert response.status_code == 422


def test_7_duplicate_observation_id(client: TestClient) -> None:
    """7. Verify submitting duplicate observation_id returns HTTP 409 Conflict."""
    payload = _sample_payload()
    # First submission succeeds
    resp1 = client.post("/api/v1/observations", json=payload)
    assert resp1.status_code == 201

    # Second submission with same ID must fail with 409
    resp2 = client.post("/api/v1/observations", json=payload)
    assert resp2.status_code == 409
    error_data = resp2.json()
    assert error_data["error"]["code"] == "CONFLICT_ERROR"
    assert "already exists" in error_data["error"]["message"]


def test_8_valid_batch(client: TestClient) -> None:
    """8. Verify valid batch returns HTTP 201 with count and observation_ids."""
    obs1 = _sample_payload(parameter="rainfall", value=30.0)
    obs2 = _sample_payload(parameter="water_level", value=2.1)
    batch_payload = {"observations": [obs1, obs2]}

    response = client.post("/api/v1/observations/batch", json=batch_payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "accepted"
    assert data["count"] == 2
    assert obs1["observation_id"] in data["observation_ids"]
    assert obs2["observation_id"] in data["observation_ids"]


def test_9_empty_batch(client: TestClient) -> None:
    """9. Verify empty batch payload returns HTTP 422 validation error."""
    response = client.post("/api/v1/observations/batch", json={"observations": []})
    assert response.status_code == 422


def test_10_batch_containing_invalid_observation(client: TestClient) -> None:
    """10. Verify batch containing an invalid observation element is rejected with 422."""
    obs1 = _sample_payload(parameter="rainfall")
    obs2 = _sample_payload(parameter="invalid_hazard_type")
    batch_payload = {"observations": [obs1, obs2]}

    response = client.post("/api/v1/observations/batch", json=batch_payload)
    assert response.status_code == 422


def test_11_batch_containing_internal_duplicates(client: TestClient) -> None:
    """Verify batch containing duplicate UUIDs within itself returns HTTP 409 Conflict."""
    shared_id = str(uuid.uuid4())
    obs1 = _sample_payload(observation_id=shared_id, parameter="rainfall")
    obs2 = _sample_payload(observation_id=shared_id, parameter="water_level")
    batch_payload = {"observations": [obs1, obs2]}

    response = client.post("/api/v1/observations/batch", json=batch_payload)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT_ERROR"


def test_12_batch_conflicting_with_existing_db_record(client: TestClient) -> None:
    """Verify batch containing an observation already persisted returns HTTP 409 Conflict."""
    obs_single = _sample_payload()
    resp_single = client.post("/api/v1/observations", json=obs_single)
    assert resp_single.status_code == 201

    # Attempt batch that includes obs_single's ID
    obs_new = _sample_payload()
    batch_payload = {"observations": [obs_new, obs_single]}
    response = client.post("/api/v1/observations/batch", json=batch_payload)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT_ERROR"
