"""Tests for ObservationRepository data access layer."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy.orm import Session
from backend.app.models.observation import Observation, ParameterType
from backend.app.services.observation_repository import ObservationRepository


def _create_sample_observation(
    site_id: str = "SITE-001",
    parameter: ParameterType = ParameterType.RAINFALL,
    value: float = 25.0,
    timestamp: datetime | None = None,
) -> Observation:
    return Observation(
        observation_id=uuid4(),
        timestamp=timestamp or datetime.now(timezone.utc),
        site_id=site_id,
        source_id="SIM",
        sensor_id="RAIN-01",
        parameter=parameter,
        value=value,
        unit="mm",
        quality_score=1.0,
        reliability_score=1.0,
        metadata={"calibrated": True},
    )


def test_create_and_get_by_id(db_session: Session) -> None:
    """Verify creating an observation persists it and get_by_id retrieves it."""
    repo = ObservationRepository(db_session)
    obs = _create_sample_observation()

    record = repo.create(obs)
    db_session.commit()

    assert record.observation_id == obs.observation_id
    assert record.site_id == obs.site_id
    assert record.parameter == obs.parameter.value
    assert record.value == obs.value
    assert record.metadata_json == {"calibrated": True}

    retrieved = repo.get_by_id(obs.observation_id)
    assert retrieved is not None
    assert retrieved.observation_id == obs.observation_id


def test_get_by_id_not_found(db_session: Session) -> None:
    """Verify get_by_id returns None for non-existent UUID."""
    repo = ObservationRepository(db_session)
    non_existent_id = uuid4()
    assert repo.get_by_id(non_existent_id) is None


def test_create_batch(db_session: Session) -> None:
    """Verify creating a batch of observations persists all elements."""
    repo = ObservationRepository(db_session)
    obs1 = _create_sample_observation(parameter=ParameterType.RAINFALL, value=10.0)
    obs2 = _create_sample_observation(parameter=ParameterType.WATER_LEVEL, value=2.5)

    records = repo.create_batch([obs1, obs2])
    db_session.commit()

    assert len(records) == 2
    assert repo.get_by_id(obs1.observation_id) is not None
    assert repo.get_by_id(obs2.observation_id) is not None


def test_get_by_site_id(db_session: Session) -> None:
    """Verify filtering observations by site_id returns only that site's records."""
    repo = ObservationRepository(db_session)
    t0 = datetime.now(timezone.utc)
    obs_site_a = _create_sample_observation(site_id="SITE-ALPHA", timestamp=t0)
    obs_site_b = _create_sample_observation(site_id="SITE-BETA", timestamp=t0 + timedelta(minutes=1))

    repo.create_batch([obs_site_a, obs_site_b])
    db_session.commit()

    site_a_records = repo.get_by_site_id("SITE-ALPHA")
    assert len(site_a_records) == 1
    assert site_a_records[0].observation_id == obs_site_a.observation_id


def test_get_by_time_range(db_session: Session) -> None:
    """Verify filtering observations within a time range and parameter."""
    repo = ObservationRepository(db_session)
    t_base = datetime(2026, 9, 12, 10, 0, 0, tzinfo=timezone.utc)

    obs1 = _create_sample_observation(timestamp=t_base, parameter=ParameterType.RAINFALL)
    obs2 = _create_sample_observation(timestamp=t_base + timedelta(hours=1), parameter=ParameterType.RAINFALL)
    obs3 = _create_sample_observation(timestamp=t_base + timedelta(hours=3), parameter=ParameterType.RAINFALL)
    obs4 = _create_sample_observation(timestamp=t_base + timedelta(hours=1), parameter=ParameterType.WATER_LEVEL)

    repo.create_batch([obs1, obs2, obs3, obs4])
    db_session.commit()

    # Query window [t_base + 30m, t_base + 2h] for RAINFALL
    results = repo.get_by_time_range(
        start_time=t_base + timedelta(minutes=30),
        end_time=t_base + timedelta(hours=2),
        parameter="rainfall",
    )
    assert len(results) == 1
    assert results[0].observation_id == obs2.observation_id


def test_count(db_session: Session) -> None:
    """Verify count returns accurate counts with and without filters."""
    repo = ObservationRepository(db_session)
    initial_count = repo.count()

    obs1 = _create_sample_observation(site_id="COUNT-SITE-1", parameter=ParameterType.RAINFALL)
    obs2 = _create_sample_observation(site_id="COUNT-SITE-1", parameter=ParameterType.WATER_LEVEL)
    obs3 = _create_sample_observation(site_id="COUNT-SITE-2", parameter=ParameterType.RAINFALL)

    repo.create_batch([obs1, obs2, obs3])
    db_session.commit()

    assert repo.count() == initial_count + 3
    assert repo.count(site_id="COUNT-SITE-1") == 2
    assert repo.count(site_id="COUNT-SITE-1", parameter="rainfall") == 1
