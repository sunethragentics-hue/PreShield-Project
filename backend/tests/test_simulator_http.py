"""Unit and integration tests for the HTTP telemetry client and end-to-end simulator ingestion."""

from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import MagicMock, patch
import httpx
import pytest
from sqlalchemy.orm import Session
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.observation_repository import ObservationRepository
from simulator.adapters.client import (
    HttpTelemetryClient,
    TelemetryConflictError,
    TelemetryConnectionError,
    TelemetryHttpError,
    TelemetryResponseError,
    TelemetryTimeoutError,
    TelemetryValidationError,
)
from simulator.config import SimulatorConfig
from simulator.scenarios.normal import NormalScenario


# --- HTTP Client Unit Tests ---


def test_1_successful_batch_transmission() -> None:
    """1. Verify successful batch transmission returns accepted response."""
    scenario = NormalScenario(seed=42)
    observations = scenario.step()

    mock_response = httpx.Response(
        status_code=201,
        json={"status": "accepted", "count": 3, "observation_ids": [str(o.observation_id) for o in observations]},
        request=httpx.Request("POST", "http://127.0.0.1:8000/api/v1/observations/batch"),
    )
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = mock_response

    client = HttpTelemetryClient(base_url="http://127.0.0.1:8000", client=mock_client)
    res = client.send_batch(observations)

    assert res["status"] == "accepted"
    assert res["count"] == 3


def test_2_correct_endpoint_url_construction() -> None:
    """2. Verify client posts strictly to /api/v1/observations/batch appended to base_url.

    PRE_SHIELD_API_URL is the backend base URL only (e.g. http://127.0.0.1:8000).
    The HttpTelemetryClient appends /api/v1/observations/batch deterministically.
    Ambiguous configurations where base_url contains /api/v1 are not magically rewritten.
    """
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = httpx.Response(status_code=201, json={"status": "accepted", "count": 1})

    # Standard base URL
    client = HttpTelemetryClient(base_url="http://127.0.0.1:8000", client=mock_client)
    assert client.endpoint_url == "http://127.0.0.1:8000/api/v1/observations/batch"

    # Base URL with trailing slash is cleanly normalized
    client_slash = HttpTelemetryClient(base_url="http://127.0.0.1:8000/", client=mock_client)
    assert client_slash.endpoint_url == "http://127.0.0.1:8000/api/v1/observations/batch"

    # Strict appending: do not support ambiguous configurations containing /api/v1
    client_ambiguous = HttpTelemetryClient(base_url="http://127.0.0.1:8000/api/v1", client=mock_client)
    assert client_ambiguous.endpoint_url == "http://127.0.0.1:8000/api/v1/api/v1/observations/batch"

    obs = NormalScenario(seed=42).step()
    client.send_batch(obs)

    mock_client.post.assert_called_once()
    called_url = mock_client.post.call_args[0][0]
    assert called_url == "http://127.0.0.1:8000/api/v1/observations/batch"


def test_3_and_4_correct_json_payload_and_count() -> None:
    """3 & 4. Verify JSON payload matches canonical schema and observation count."""
    scenario = NormalScenario(seed=42)
    observations = scenario.step()
    assert len(observations) == 3

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = httpx.Response(status_code=201, json={"status": "accepted", "count": 3})

    client = HttpTelemetryClient(base_url="http://127.0.0.1:8000", client=mock_client)
    client.send_batch(observations)

    call_kwargs = mock_client.post.call_args[1]
    payload = call_kwargs["json"]
    assert "observations" in payload
    assert len(payload["observations"]) == 3
    assert payload["observations"][0]["parameter"] == "rainfall"
    assert payload["observations"][1]["parameter"] == "water_level"
    assert payload["observations"][2]["parameter"] == "soil_moisture"


def test_5_http_409_conflict_raises_telemetry_conflict_error() -> None:
    """5. Verify HTTP 409 Conflict triggers TelemetryConflictError."""
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = httpx.Response(
        status_code=409,
        text='{"error": {"code": "CONFLICT_ERROR", "message": "Duplicate observation"}}',
    )

    client = HttpTelemetryClient(client=mock_client)
    obs = NormalScenario(seed=42).step()

    with pytest.raises(TelemetryConflictError) as exc_info:
        client.send_batch(obs)
    assert "Duplicate observation" in str(exc_info.value)


def test_6_http_422_validation_raises_telemetry_validation_error() -> None:
    """6. Verify HTTP 422 Unprocessable Content triggers TelemetryValidationError."""
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = httpx.Response(
        status_code=422,
        text='{"error": {"code": "VALIDATION_ERROR", "message": "Invalid value"}}',
    )

    client = HttpTelemetryClient(client=mock_client)
    obs = NormalScenario(seed=42).step()

    with pytest.raises(TelemetryValidationError):
        client.send_batch(obs)


def test_7_http_500_server_error_raises_telemetry_http_error() -> None:
    """7. Verify HTTP 500 Server Error triggers TelemetryHttpError with status code."""
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = httpx.Response(
        status_code=500,
        text='{"error": {"code": "INTERNAL_SERVER_ERROR"}}',
    )

    client = HttpTelemetryClient(client=mock_client)
    obs = NormalScenario(seed=42).step()

    with pytest.raises(TelemetryHttpError) as exc_info:
        client.send_batch(obs)
    assert exc_info.value.status_code == 500


def test_8_timeout_raises_telemetry_timeout_error() -> None:
    """8. Verify network timeout triggers TelemetryTimeoutError."""
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.side_effect = httpx.TimeoutException("Connection timed out")

    client = HttpTelemetryClient(client=mock_client, timeout=2.0)
    obs = NormalScenario(seed=42).step()

    with pytest.raises(TelemetryTimeoutError) as exc_info:
        client.send_batch(obs)
    assert "timed out after 2.0s" in str(exc_info.value)


def test_9_connection_failure_raises_telemetry_connection_error() -> None:
    """9. Verify connection failure triggers TelemetryConnectionError."""
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.side_effect = httpx.ConnectError("Connection refused")

    client = HttpTelemetryClient(client=mock_client)
    obs = NormalScenario(seed=42).step()

    with pytest.raises(TelemetryConnectionError) as exc_info:
        client.send_batch(obs)
    assert "Failed to connect to backend" in str(exc_info.value)


def test_10_malformed_response_raises_telemetry_response_error() -> None:
    """10. Verify malformed non-JSON response triggers TelemetryResponseError."""
    mock_client = MagicMock(spec=httpx.Client)
    mock_client.post.return_value = httpx.Response(
        status_code=201,
        content=b"not-json-content",
    )

    client = HttpTelemetryClient(client=mock_client)
    obs = NormalScenario(seed=42).step()

    with pytest.raises(TelemetryResponseError):
        client.send_batch(obs)


# --- End-to-End Pipeline Integration Tests ---


def test_end_to_end_simulator_to_api_to_database(client: Any, db_session: Session) -> None:
    """Integration Test: Simulator -> HttpTelemetryClient -> FastAPI -> Database.

    Runs 3 simulation steps (3 * 3 = 9 observations).
    Verifies:
    - 9 observations generated
    - 9 observations transmitted in 3 distinct batches
    - 9 observations persisted in test database
    - Distribution: 3 rainfall, 3 water_level, 3 soil_moisture
    - Timestamps advance by time_step (T, T+60, T+120)
    """
    start_time = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    config = SimulatorConfig(
        site_id="SITE-INTEGRATION",
        source_id="SIM",
        start_time=start_time,
        time_step_seconds=60,
        seed=101,
    )
    scenario = NormalScenario(config=config)

    # Use HttpTelemetryClient wired directly to the FastAPI TestClient
    http_telemetry = HttpTelemetryClient(
        base_url="http://testserver",
        client=client,
    )

    total_generated = 0
    total_accepted = 0

    # 3 simulation steps
    for step_idx in range(1, 4):
        batch = scenario.step()
        assert len(batch) == 3
        total_generated += len(batch)

        result = http_telemetry.send_batch(batch)
        assert result["status"] == "accepted"
        assert result["count"] == 3
        total_accepted += result["count"]

    assert total_generated == 9
    assert total_accepted == 9

    # Verify records in database via repository
    repo = ObservationRepository(db_session)
    site_observations = repo.get_by_site_id("SITE-INTEGRATION", limit=50)
    assert len(site_observations) == 9

    # Verify parameter distribution
    rainfall_obs = [o for o in site_observations if o.parameter == "rainfall"]
    water_obs = [o for o in site_observations if o.parameter == "water_level"]
    soil_obs = [o for o in site_observations if o.parameter == "soil_moisture"]

    assert len(rainfall_obs) == 3
    assert len(water_obs) == 3
    assert len(soil_obs) == 3

    # Verify simulation timestamps advance according to clock (T, T+60s, T+120s)
    expected_times = [
        start_time,
        start_time + timedelta(seconds=60),
        start_time + timedelta(seconds=120),
    ]
    # Sorted chronologically
    sorted_rainfall = sorted(rainfall_obs, key=lambda o: o.timestamp)
    for obs, exp_time in zip(sorted_rainfall, expected_times, strict=True):
        obs_time = obs.timestamp if obs.timestamp.tzinfo is not None else obs.timestamp.replace(tzinfo=timezone.utc)
        assert obs_time == exp_time
        assert obs.source_id == "SIM"
        assert obs.site_id == "SITE-INTEGRATION"


def test_database_isolation_rule() -> None:
    """Verify simulator modules never import SQLAlchemy or database packages directly."""
    import ast
    import glob

    simulator_files = glob.glob("simulator/**/*.py", recursive=True)
    assert len(simulator_files) > 0

    forbidden_imports = {
        "sqlalchemy",
        "psycopg",
        "psycopg2",
        "backend.app.database",
        "backend.app.services.observation_repository",
    }

    for file_path in simulator_files:
        with open(file_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=file_path)

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for forbidden in forbidden_imports:
                        assert forbidden not in alias.name, f"Forbidden import '{alias.name}' in {file_path}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    for forbidden in forbidden_imports:
                        assert forbidden not in node.module, f"Forbidden import from '{node.module}' in {file_path}"
