"""Unit and integration tests for PRE-SHIELD Phase 4A.1 Baseline Engine."""

from datetime import datetime, timedelta, timezone
import math
from typing import Any
from uuid import uuid4
import pytest
from sqlalchemy.orm import Session
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.observation_repository import ObservationRepository
from engine.baseline.builder import BaselineBuilder
from engine.baseline.models import BaselineProfile, InsufficientDataError
from engine.baseline.service import BaselineService


def make_obs(
    param: ParameterType,
    val: float,
    unit: str,
    ts: datetime,
    quality: float = 0.95,
    reliability: float = 0.90,
    site_id: str = "SITE-001",
) -> Observation:
    """Helper to generate canonical test observations."""
    return Observation(
        observation_id=uuid4(),
        timestamp=ts,
        received_at=datetime.now(timezone.utc),
        site_id=site_id,
        source_id="TEST",
        sensor_id="SENSOR-TEST",
        parameter=param,
        value=val,
        unit=unit,
        quality_score=quality,
        reliability_score=reliability,
        latitude=12.9716,
        longitude=77.5946,
        metadata={},
    )


def test_1_and_2_sample_count_and_mean() -> None:
    """1 & 2. Verify sample count and arithmetic mean calculations."""
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    values = [10.0, 20.0, 30.0, 40.0]  # Sum: 100, Count: 4, Mean: 25.0
    obs_list = [
        make_obs(ParameterType.RAINFALL, v, "mm/hr", t0 + timedelta(minutes=i))
        for i, v in enumerate(values)
    ]

    profile = BaselineBuilder.build_parameter_profile(obs_list, ParameterType.RAINFALL)

    assert profile.sample_count == 4
    assert profile.mean == 25.0


def test_3_population_standard_deviation() -> None:
    """3. Verify population standard deviation calculation."""
    # Values: [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    # N = 8, Mean = 40 / 8 = 5.0
    # Variance = sum((x - 5)^2) / 8 = (9 + 1 + 1 + 1 + 0 + 0 + 4 + 16) / 8 = 32 / 8 = 4.0
    # Population Std Dev = sqrt(4.0) = 2.0
    values = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    obs_list = [
        make_obs(ParameterType.WATER_LEVEL, v, "m", t0 + timedelta(minutes=i))
        for i, v in enumerate(values)
    ]

    profile = BaselineBuilder.build_parameter_profile(obs_list, ParameterType.WATER_LEVEL)

    assert profile.sample_count == 8
    assert profile.mean == 5.0
    assert profile.standard_deviation == 2.0


def test_4_and_5_minimum_and_maximum() -> None:
    """4 & 5. Verify minimum and maximum observed valid values."""
    values = [15.5, 3.2, 42.8, 8.1]
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    obs_list = [
        make_obs(ParameterType.SOIL_MOISTURE, v, "%", t0 + timedelta(minutes=i))
        for i, v in enumerate(values)
    ]

    profile = BaselineBuilder.build_parameter_profile(obs_list, ParameterType.SOIL_MOISTURE)

    assert profile.minimum == 3.2
    assert profile.maximum == 42.8


def test_6_and_7_start_time_and_end_time() -> None:
    """6 & 7. Verify start_time and end_time represent the earliest and latest valid timestamps."""
    t0 = datetime(2026, 9, 1, 10, 0, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 9, 1, 11, 30, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 9, 1, 14, 0, 0, tzinfo=timezone.utc)

    obs_list = [
        make_obs(ParameterType.RAINFALL, 1.0, "mm/hr", t1),
        make_obs(ParameterType.RAINFALL, 2.0, "mm/hr", t0),
        make_obs(ParameterType.RAINFALL, 3.0, "mm/hr", t2),
    ]

    profile = BaselineBuilder.build_parameter_profile(obs_list, ParameterType.RAINFALL)

    assert profile.start_time == t0
    assert profile.end_time == t2


def test_8_and_9_invalid_and_degraded_observations_excluded() -> None:
    """8 & 9. Verify that degraded and invalid observations are strictly excluded from the baseline."""
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)

    # Valid observations: [10.0, 20.0] -> Mean: 15.0
    valid_1 = make_obs(ParameterType.RAINFALL, 10.0, "mm/hr", t0, quality=0.95, reliability=0.90)
    valid_2 = make_obs(ParameterType.RAINFALL, 20.0, "mm/hr", t0 + timedelta(minutes=1), quality=0.90, reliability=0.85)

    # Degraded observations (should be excluded): value 100.0 would spike mean to 43.3 if included
    degraded = make_obs(ParameterType.RAINFALL, 100.0, "mm/hr", t0 + timedelta(minutes=2), quality=0.50, reliability=0.90)

    # Invalid observations (should be excluded): unit mismatch
    invalid = make_obs(ParameterType.RAINFALL, 500.0, "m", t0 + timedelta(minutes=3), quality=0.95, reliability=0.90)

    mixed = [valid_1, valid_2, degraded, invalid]
    profile = BaselineBuilder.build_parameter_profile(mixed, ParameterType.RAINFALL)

    assert profile.sample_count == 2
    assert profile.mean == 15.0
    assert profile.maximum == 20.0
    assert profile.standard_deviation == 5.0


def test_10_separate_baseline_per_parameter() -> None:
    """10. Verify separate baseline profiles are built for rainfall, water_level, and soil_moisture."""
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    obs_list = [
        make_obs(ParameterType.RAINFALL, 5.0, "mm/hr", t0),
        make_obs(ParameterType.RAINFALL, 15.0, "mm/hr", t0 + timedelta(minutes=1)),
        make_obs(ParameterType.WATER_LEVEL, 1.8, "m", t0),
        make_obs(ParameterType.WATER_LEVEL, 2.2, "m", t0 + timedelta(minutes=1)),
        make_obs(ParameterType.SOIL_MOISTURE, 30.0, "%", t0),
        make_obs(ParameterType.SOIL_MOISTURE, 40.0, "%", t0 + timedelta(minutes=1)),
    ]

    profiles = BaselineBuilder.build(obs_list, site_id="SITE-001")

    assert len(profiles) == 3
    params = {p.parameter for p in profiles}
    assert params == {ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE}

    rain_prof = next(p for p in profiles if p.parameter == ParameterType.RAINFALL)
    assert rain_prof.mean == 10.0
    assert rain_prof.sample_count == 2

    water_prof = next(p for p in profiles if p.parameter == ParameterType.WATER_LEVEL)
    assert water_prof.mean == 2.0
    assert water_prof.sample_count == 2

    soil_prof = next(p for p in profiles if p.parameter == ParameterType.SOIL_MOISTURE)
    assert soil_prof.mean == 35.0
    assert soil_prof.sample_count == 2


def test_11_empty_dataset_raises_insufficient_data_error() -> None:
    """11. Verify that building a baseline with empty or zero-valid data raises InsufficientDataError."""
    # Completely empty list
    with pytest.raises(InsufficientDataError) as exc_empty:
        BaselineBuilder.build([])
    assert "zero valid observations" in str(exc_empty.value)

    # List with only degraded/invalid observations
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    degraded = [make_obs(ParameterType.RAINFALL, 10.0, "mm/hr", t0, quality=0.40)]
    with pytest.raises(InsufficientDataError) as exc_degraded:
        BaselineBuilder.build(degraded)
    assert "zero valid observations" in str(exc_degraded.value)


def test_12_deterministic_output() -> None:
    """12. Verify that identical input observations yield identical statistical output."""
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    obs_list = [
        make_obs(ParameterType.RAINFALL, float(i), "mm/hr", t0 + timedelta(minutes=i))
        for i in range(1, 11)
    ]

    p1 = BaselineBuilder.build(obs_list)[0]
    p2 = BaselineBuilder.build(obs_list)[0]

    assert p1.mean == p2.mean
    assert p1.standard_deviation == p2.standard_deviation
    assert p1.sample_count == p2.sample_count
    assert p1.minimum == p2.minimum
    assert p1.maximum == p2.maximum


def test_13_baseline_builder_pure_isolation_rule() -> None:
    """13. Verify BaselineBuilder module does not import SQLAlchemy, database, or FastAPI."""
    import ast

    file_path = "engine/baseline/builder.py"
    with open(file_path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=file_path)

    forbidden = {
        "sqlalchemy",
        "psycopg",
        "psycopg2",
        "fastapi",
        "backend.app.database",
        "simulator",
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                for fb in forbidden:
                    assert fb not in alias.name, f"Forbidden import '{alias.name}' in {file_path}"
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                for fb in forbidden:
                    assert fb not in node.module, f"Forbidden import from '{node.module}' in {file_path}"


def test_14_baseline_service_integration_with_database(db_session: Session) -> None:
    """14. Integration Test: Persist observations, compute baseline via service, and check persistence."""
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    obs_repo = ObservationRepository(db_session)

    # Ingest 5 valid rainfall observations (values: 2.0, 4.0, 6.0, 8.0, 10.0 -> mean 6.0)
    for i, val in enumerate([2.0, 4.0, 6.0, 8.0, 10.0]):
        obs = make_obs(ParameterType.RAINFALL, val, "mm/hr", t0 + timedelta(minutes=i), site_id="SITE-SVC")
        obs_repo.create(obs)

    # Ingest 1 degraded rainfall observation (value 100.0)
    degraded = make_obs(ParameterType.RAINFALL, 100.0, "mm/hr", t0 + timedelta(minutes=10), quality=0.30, site_id="SITE-SVC")
    obs_repo.create(degraded)

    db_session.commit()

    service = BaselineService(db_session)
    profiles = service.compute_and_persist_baseline(site_id="SITE-SVC", persist=True)

    assert len(profiles) == 1
    p = profiles[0]
    assert p.site_id == "SITE-SVC"
    assert p.parameter == ParameterType.RAINFALL
    assert p.sample_count == 5
    assert p.mean == 6.0
    assert p.minimum == 2.0
    assert p.maximum == 10.0


def test_15_baseline_api_endpoint(client: Any, db_session: Session) -> None:
    """15. API Test: POST /api/v1/baselines/build builds and returns profiles."""
    t0 = datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    obs_repo = ObservationRepository(db_session)

    # Insert valid observations for SITE-API
    for i in range(5):
        obs = make_obs(ParameterType.WATER_LEVEL, 2.0 + (i * 0.1), "m", t0 + timedelta(minutes=i), site_id="SITE-API")
        obs_repo.create(obs)
    db_session.commit()

    response = client.post(
        "/api/v1/baselines/build",
        json={"site_id": "SITE-API"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["site_id"] == "SITE-API"
    assert data["count"] == 1
    assert data["profiles"][0]["parameter"] == "water_level"
    assert data["profiles"][0]["sample_count"] == 5

    # Test unknown site returns 404
    resp_404 = client.post(
        "/api/v1/baselines/build",
        json={"site_id": "NON-EXISTENT-SITE"},
    )
    assert resp_404.status_code == 404
    assert resp_404.json()["error"]["code"] == "INSUFFICIENT_DATA"
