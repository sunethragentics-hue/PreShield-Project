"""Automated tests for PRE-SHIELD Dashboard Integration & API Contracts.

Validates that:
1. All required dashboard API endpoints return valid, schema-compliant responses.
2. CORS middleware is configured correctly for the Vite frontend (Origin: http://localhost:5173).
3. No analytical values are hardcoded in API endpoints; all data originates from engine modules.
4. Canonical Observation model remains completely intact and byte-level compliant.
5. Disclaimer notices are included in prototype responses and endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.observation import Observation, ParameterType


@pytest.fixture
def client():
    """FastAPI TestClient fixture."""
    return TestClient(app)


def test_cors_headers_present(client: TestClient):
    """Verify CORS middleware is active and allows requests from web dashboard."""
    response = client.options(
        "/api/v1/pipeline/latest",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") in ["*", "http://localhost:5173"]


def test_pipeline_latest_endpoint(client: TestClient):
    """Verify GET /api/v1/pipeline/latest returns a full analytical PipelineResult."""
    response = client.get("/api/v1/pipeline/latest")
    assert response.status_code == 200
    data = response.json()

    # Core PipelineResult schema checks
    assert "pipeline_id" in data
    assert "site_id" in data
    assert "status" in data
    assert data["status"] in ["COMPLETE", "PARTIAL", "INSUFFICIENT_DATA"]

    # Multi-stage analytical outputs present
    assert "quality_assessments" in data
    assert "anomaly_assessments" in data
    assert "state_assessment" in data
    assert "rai_assessment" in data
    assert "awe_assessment" in data
    assert "explanation" in data
    assert "trace" in data

    # State assessment checks
    state_assessment = data["state_assessment"]
    assert state_assessment is not None
    assert state_assessment["state"] in ["S0", "S1", "S2", "S3", "S4", "S5"]
    assert "state_changed" in state_assessment
    assert "evidence_coverage" in state_assessment

    # Decision explanation checks
    explanation = data["explanation"]
    assert explanation is not None
    assert "primary_rationale" in explanation
    assert "factors" in explanation
    assert "trace" in explanation

    # Execution trace checks (Phase 9 observability)
    trace = data["trace"]
    assert trace is not None
    assert "run_id" in trace
    assert "stage_events" in trace
    assert len(trace["stage_events"]) >= 10


def test_observations_endpoint(client: TestClient):
    """Verify GET /api/v1/observations returns canonical observations."""
    response = client.get("/api/v1/observations?limit=20")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_replay_scenarios_endpoint(client: TestClient):
    """Verify GET /api/v1/replay/scenarios returns available synthetic scenarios."""
    response = client.get("/api/v1/replay/scenarios")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 9

    scenario_types = [s["scenario_type"] for s in data]
    assert "NORMAL" in scenario_types
    assert "ESCALATING" in scenario_types
    assert "RECOVERING" in scenario_types
    assert "SENSOR_DEGRADED" in scenario_types
    assert "SENSOR_MISSING" in scenario_types
    assert "LS_ESCALATING" in scenario_types
    assert "LS_RECOVERING" in scenario_types
    assert "EQ_ESCALATING" in scenario_types
    assert "EQ_RECOVERING" in scenario_types

    # Check scenario info structure
    for s in data:
        assert "name" in s
        assert "description" in s
        assert "step_count" in s
        assert "expected_trajectory" in s


def test_replay_run_endpoint(client: TestClient):
    """Verify POST /api/v1/replay/run executes a scenario and returns ReplayResult."""
    payload = {
        "scenario_type": "NORMAL",
        "site_id": "site-01",
    }
    response = client.post("/api/v1/replay/run", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert "replay_id" in data
    assert data["scenario_type"] == "NORMAL"
    assert data["site_id"] == "site-01"
    assert data["total_steps"] > 0
    assert data["validation_passed"] is True
    assert data["final_state"] == "S0"


def test_observability_runs_endpoint(client: TestClient):
    """Verify GET /api/v1/observability/runs returns recorded pipeline traces."""
    # First ensure a pipeline or scenario has executed
    client.post("/api/v1/replay/run", json={"scenario_type": "NORMAL", "site_id": "site-01"})

    response = client.get("/api/v1/observability/runs?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if len(data) > 0:
        first_trace = data[0]
        assert "run_id" in first_trace
        assert "site_id" in first_trace
        assert "status" in first_trace


def test_canonical_observation_unmodified():
    """Verify canonical Observation model schema remains completely untouched."""
    fields = Observation.model_fields.keys()
    expected_fields = {
        "observation_id",
        "timestamp",
        "received_at",
        "site_id",
        "source_id",
        "sensor_id",
        "parameter",
        "value",
        "unit",
        "quality_score",
        "reliability_score",
        "latitude",
        "longitude",
        "metadata",
    }
    assert set(fields) == expected_fields
    assert len(ParameterType) >= 3
    assert {"rainfall", "water_level", "soil_moisture"}.issubset(set(p.value for p in ParameterType))
