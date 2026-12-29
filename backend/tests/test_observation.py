"""Unit tests for the Canonical Observation Contract schema."""

from datetime import datetime, timezone
from uuid import UUID, uuid4
import pytest
from pydantic import ValidationError
from backend.app.models.observation import Observation, ParameterType


def test_valid_rainfall_observation() -> None:
    """Verify valid rainfall observation passes validation."""
    now = datetime.now(timezone.utc)
    obs_id = uuid4()
    obs = Observation(
        observation_id=obs_id,
        timestamp=now,
        site_id="SITE_ALPHA",
        source_id="sim_flood_scenario_01",
        sensor_id="rain_gauge_12",
        parameter=ParameterType.RAINFALL,
        value=42.5,
        unit="mm",
        quality_score=0.98,
        reliability_score=0.95,
        latitude=12.9716,
        longitude=77.5946,
        metadata={"gauge_type": "tipping_bucket"},
    )

    assert obs.observation_id == obs_id
    assert obs.parameter == ParameterType.RAINFALL
    assert obs.value == 42.5
    assert obs.unit == "mm"
    assert obs.quality_score == 0.98
    assert obs.reliability_score == 0.95
    assert obs.latitude == 12.9716
    assert obs.longitude == 77.5946
    assert obs.metadata == {"gauge_type": "tipping_bucket"}
    assert obs.received_at.tzinfo is not None


def test_valid_water_level_observation() -> None:
    """Verify valid water_level observation with string UUID and optional sensor_id passes validation."""
    now = datetime.now(timezone.utc)
    obs_id_str = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    obs = Observation(
        observation_id=obs_id_str,  # type: ignore[arg-type]
        timestamp=now,
        site_id="SITE_BETA",
        source_id="iot_station_south",
        sensor_id=None,  # sensor_id is optional
        parameter=ParameterType.WATER_LEVEL,
        value=3.42,
        unit="m",
    )

    assert obs.observation_id == UUID(obs_id_str)
    assert obs.parameter == ParameterType.WATER_LEVEL
    assert obs.sensor_id is None
    assert obs.value == 3.42
    assert obs.quality_score == 1.0  # default
    assert obs.reliability_score == 1.0  # default
    assert obs.latitude is None
    assert obs.longitude is None


def test_valid_soil_moisture_observation() -> None:
    """Verify valid soil_moisture observation passes validation."""
    now = datetime.now(timezone.utc)
    obs = Observation(
        observation_id=uuid4(),
        timestamp=now,
        site_id="SITE_GAMMA",
        source_id="sim_soil_stream",
        sensor_id="fdr_sensor_09",
        parameter=ParameterType.SOIL_MOISTURE,
        value=78.2,
        unit="%",
    )

    assert obs.parameter == ParameterType.SOIL_MOISTURE
    assert obs.value == 78.2
    assert obs.unit == "%"


def test_invalid_uuid_rejected() -> None:
    """Verify non-UUID string raises validation error."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError) as exc_info:
        Observation(
            observation_id="not-a-valid-uuid",  # type: ignore[arg-type]
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            parameter=ParameterType.RAINFALL,
            value=10.0,
            unit="mm",
        )
    assert "Input should be a valid UUID" in str(exc_info.value)


def test_blank_sensor_id_rejected() -> None:
    """Verify empty/whitespace sensor_id raises validation error."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="   ",
            parameter=ParameterType.RAINFALL,
            value=10.0,
            unit="mm",
        )


def test_invalid_parameter_rejected() -> None:
    """Verify unapproved parameter raises validation error."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError) as exc_info:
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="sensor_01",
            parameter="earthquake",  # type: ignore[arg-type]
            value=6.5,
            unit="richter",
        )
    assert "Input should be" in str(exc_info.value) and "rainfall" in str(exc_info.value)


@pytest.mark.parametrize("invalid_quality", [-0.1, 1.01, 2.5])
def test_out_of_range_quality_score(invalid_quality: float) -> None:
    """Verify quality score outside [0.0, 1.0] is rejected."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="sensor_01",
            parameter=ParameterType.RAINFALL,
            value=10.0,
            unit="mm",
            quality_score=invalid_quality,
        )


@pytest.mark.parametrize("invalid_reliability", [-0.5, 1.1])
def test_out_of_range_reliability_score(invalid_reliability: float) -> None:
    """Verify reliability score outside [0.0, 1.0] is rejected."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="sensor_01",
            parameter=ParameterType.WATER_LEVEL,
            value=2.0,
            unit="m",
            reliability_score=invalid_reliability,
        )


@pytest.mark.parametrize(
    ("lat", "lon"),
    [
        (91.0, 0.0),
        (-90.1, 0.0),
        (0.0, 180.1),
        (0.0, -180.1),
    ],
)
def test_invalid_coordinates(lat: float, lon: float) -> None:
    """Verify geographic coordinates out of WGS84 bounds are rejected."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="sensor_01",
            parameter=ParameterType.RAINFALL,
            value=5.0,
            unit="mm",
            latitude=lat,
            longitude=lon,
        )


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_value_rejected(bad_val: float) -> None:
    """Verify NaN and Infinity values are rejected."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="sensor_01",
            parameter=ParameterType.WATER_LEVEL,
            value=bad_val,
            unit="m",
        )


def test_extra_unregistered_fields_forbidden() -> None:
    """Verify unexpected fields not in the canonical contract are rejected."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        Observation(
            observation_id=uuid4(),
            timestamp=now,
            site_id="SITE_ERR",
            source_id="source_01",
            sensor_id="sensor_01",
            parameter=ParameterType.WATER_LEVEL,
            value=2.0,
            unit="m",
            unexpected_field="disallowed",  # type: ignore[call-arg]
        )


def test_naive_timestamp_converted_to_utc() -> None:
    """Verify naive datetime is safely assigned UTC timezone."""
    naive_dt = datetime(2026, 9, 17, 12, 0, 0)
    obs = Observation(
        observation_id=uuid4(),
        timestamp=naive_dt,
        site_id="SITE_TZ",
        source_id="source_01",
        sensor_id="sensor_01",
        parameter=ParameterType.RAINFALL,
        value=15.0,
        unit="mm",
    )
    assert obs.timestamp.tzinfo == timezone.utc
