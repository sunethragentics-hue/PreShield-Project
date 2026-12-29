"""Comprehensive unit tests for the temporal feature builder (engine/features/temporal.py).

Covers:
1. Increasing values -> RISING
2. Decreasing values -> FALLING
3. Stable values -> STABLE
4. Absolute change
5. Rate of change
6. Elapsed time calculation
7. Single observation -> INSUFFICIENT_DATA
8. Empty dataset -> INSUFFICIENT_DATA
9. Invalid observations excluded
10. Degraded observations excluded
11. Chronological sorting
12. Mean calculation
13. Minimum calculation
14. Maximum calculation
15. Anomaly count integration
16. Anomaly ratio calculation
17. Site filtering
18. Parameter filtering
19. Time-window filtering
20. Deterministic output
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
import pytest

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.features.models import TemporalFeature, TrendDirection
from engine.features.temporal import TemporalFeatureBuilder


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


# 1. Increasing values -> RISING
def test_1_increasing_values_produces_rising_trend():
    builder = TemporalFeatureBuilder(trend_tolerance=0.01)
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=2.0, timestamp=t0),
        make_obs(value=2.2, timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=2.5, timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.trend_direction == TrendDirection.RISING
    assert feat.sample_count == 3
    assert feat.first_value == 2.0
    assert feat.latest_value == 2.5


# 2. Decreasing values -> FALLING
def test_2_decreasing_values_produces_falling_trend():
    builder = TemporalFeatureBuilder(trend_tolerance=0.01)
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=20.0, parameter=ParameterType.RAINFALL, unit="mm/hr", timestamp=t0),
        make_obs(value=15.0, parameter=ParameterType.RAINFALL, unit="mm/hr", timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=10.0, parameter=ParameterType.RAINFALL, unit="mm/hr", timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.RAINFALL, t0, t0 + timedelta(minutes=30))
    assert feat.trend_direction == TrendDirection.FALLING
    assert feat.first_value == 20.0
    assert feat.latest_value == 10.0


# 3. Stable values -> STABLE
def test_3_stable_values_within_tolerance_produces_stable_trend():
    builder = TemporalFeatureBuilder(trend_tolerance=0.05)
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=40.00, parameter=ParameterType.SOIL_MOISTURE, unit="%", timestamp=t0),
        make_obs(value=40.02, parameter=ParameterType.SOIL_MOISTURE, unit="%", timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=40.01, parameter=ParameterType.SOIL_MOISTURE, unit="%", timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.SOIL_MOISTURE, t0, t0 + timedelta(minutes=30))
    assert feat.trend_direction == TrendDirection.STABLE
    assert round(feat.absolute_change, 4) == 0.01


# 4. Absolute change calculation
def test_4_absolute_change_calculation():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=2.0, timestamp=t0),
        make_obs(value=2.8, timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert round(feat.absolute_change, 4) == 0.8


# 5. Rate of change calculation
def test_5_rate_of_change_calculation():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    # Change = 2.8 - 2.0 = 0.8 over 20 minutes -> 0.04 per minute
    obs = [
        make_obs(value=2.0, timestamp=t0),
        make_obs(value=2.8, timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert round(feat.rate_of_change, 4) == 0.04


# 6. Elapsed time calculation (same timestamp -> rate_of_change is None)
def test_6_zero_elapsed_time_yields_none_rate_of_change():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=2.0, timestamp=t0),
        make_obs(value=2.5, timestamp=t0),  # Exactly identical timestamp
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=10))
    assert feat.rate_of_change is None
    assert feat.sample_count == 2


# 7. Single observation -> INSUFFICIENT_DATA
def test_7_single_observation_produces_insufficient_data():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [make_obs(value=2.5, timestamp=t0)]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=10))
    assert feat.trend_direction == TrendDirection.INSUFFICIENT_DATA
    assert feat.sample_count == 1
    assert feat.first_value == 2.5
    assert feat.latest_value == 2.5
    assert feat.mean == 2.5
    assert feat.minimum == 2.5
    assert feat.maximum == 2.5
    assert feat.absolute_change is None
    assert feat.rate_of_change is None


# 8. Empty dataset -> INSUFFICIENT_DATA
def test_8_empty_dataset_produces_insufficient_data():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    feat = builder.build([], None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=10))
    assert feat.trend_direction == TrendDirection.INSUFFICIENT_DATA
    assert feat.sample_count == 0
    assert feat.latest_value is None
    assert feat.first_value is None
    assert feat.mean is None
    assert feat.minimum is None
    assert feat.maximum is None
    assert feat.absolute_change is None
    assert feat.rate_of_change is None
    assert feat.anomaly_count == 0
    assert feat.anomaly_ratio == 0.0


# 9. Invalid observations excluded
def test_9_invalid_observations_excluded():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    valid1 = make_obs(value=2.0, timestamp=t0)
    valid2 = make_obs(value=2.6, timestamp=t0 + timedelta(minutes=10))
    # Unit mismatch -> INVALID
    invalid_obs = Observation.model_construct(
        observation_id=uuid4(),
        timestamp=t0 + timedelta(minutes=5),
        received_at=datetime.now(timezone.utc),
        site_id="SITE_ALPHA",
        source_id="test",
        sensor_id="sensor_01",
        parameter=ParameterType.WATER_LEVEL,
        value=99.0,
        unit="INVALID_UNIT",
        quality_score=1.0,
        reliability_score=1.0,
        metadata={},
    )

    feat = builder.build([valid1, invalid_obs, valid2], None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=20))
    assert feat.sample_count == 2
    assert feat.maximum == 2.6
    assert 99.0 not in [feat.first_value, feat.latest_value, feat.maximum]


# 10. Degraded observations excluded
def test_10_degraded_observations_excluded():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    valid1 = make_obs(value=2.0, timestamp=t0)
    valid2 = make_obs(value=2.4, timestamp=t0 + timedelta(minutes=10))
    # Score 0.65 < 0.80 -> DEGRADED
    degraded = make_obs(value=88.0, quality_score=0.65, timestamp=t0 + timedelta(minutes=5))

    feat = builder.build([valid1, degraded, valid2], None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=20))
    assert feat.sample_count == 2
    assert feat.maximum == 2.4
    assert feat.latest_value == 2.4


# 11. Chronological sorting (out-of-order input correctly sorted)
def test_11_out_of_order_observations_sorted_chronologically():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs_t0 = make_obs(value=2.0, timestamp=t0)
    obs_t1 = make_obs(value=2.3, timestamp=t0 + timedelta(minutes=10))
    obs_t2 = make_obs(value=2.8, timestamp=t0 + timedelta(minutes=20))

    # Input shuffled: [t2, t0, t1]
    feat = builder.build([obs_t2, obs_t0, obs_t1], None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.first_value == 2.0
    assert feat.latest_value == 2.8
    assert feat.trend_direction == TrendDirection.RISING


# 12. Mean calculation
def test_12_mean_calculation():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=10.0, timestamp=t0),
        make_obs(value=20.0, timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=30.0, timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.mean == 20.0


# 13. Minimum calculation
def test_13_minimum_calculation():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=15.0, timestamp=t0),
        make_obs(value=5.0, timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=25.0, timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.minimum == 5.0


# 14. Maximum calculation
def test_14_maximum_calculation():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=15.0, timestamp=t0),
        make_obs(value=35.0, timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=25.0, timestamp=t0 + timedelta(minutes=20)),
    ]
    feat = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.maximum == 35.0


# 15. Anomaly count integration
def test_15_anomaly_count_integration():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    id1 = uuid4()
    id2 = uuid4()
    id3 = uuid4()

    obs = [
        make_obs(value=2.0, timestamp=t0, observation_id=id1),
        make_obs(value=2.5, timestamp=t0 + timedelta(minutes=10), observation_id=id2),
        make_obs(value=3.0, timestamp=t0 + timedelta(minutes=20), observation_id=id3),
    ]

    assessments = [
        AnomalyAssessment(
            observation_id=id1,
            site_id="SITE_ALPHA",
            parameter=ParameterType.WATER_LEVEL,
            status=AnomalyStatus.NORMAL,
            value=2.0,
        ),
        AnomalyAssessment(
            observation_id=id2,
            site_id="SITE_ALPHA",
            parameter=ParameterType.WATER_LEVEL,
            status=AnomalyStatus.ANOMALOUS,
            value=2.5,
        ),
        AnomalyAssessment(
            observation_id=id3,
            site_id="SITE_ALPHA",
            parameter=ParameterType.WATER_LEVEL,
            status=AnomalyStatus.ANOMALOUS,
            value=3.0,
        ),
    ]

    feat = builder.build(obs, assessments, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.anomaly_count == 2


# 16. Anomaly ratio calculation
def test_16_anomaly_ratio_calculation():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    id1, id2, id3, id4 = uuid4(), uuid4(), uuid4(), uuid4()

    obs = [
        make_obs(value=2.0, timestamp=t0, observation_id=id1),
        make_obs(value=2.2, timestamp=t0 + timedelta(minutes=5), observation_id=id2),
        make_obs(value=2.4, timestamp=t0 + timedelta(minutes=10), observation_id=id3),
        make_obs(value=2.6, timestamp=t0 + timedelta(minutes=15), observation_id=id4),
    ]

    assessments = [
        AnomalyAssessment(observation_id=id1, site_id="SITE_ALPHA", parameter=ParameterType.WATER_LEVEL, status=AnomalyStatus.ANOMALOUS, value=2.0),
        AnomalyAssessment(observation_id=id2, site_id="SITE_ALPHA", parameter=ParameterType.WATER_LEVEL, status=AnomalyStatus.NORMAL, value=2.2),
        AnomalyAssessment(observation_id=id3, site_id="SITE_ALPHA", parameter=ParameterType.WATER_LEVEL, status=AnomalyStatus.NORMAL, value=2.4),
        AnomalyAssessment(observation_id=id4, site_id="SITE_ALPHA", parameter=ParameterType.WATER_LEVEL, status=AnomalyStatus.NORMAL, value=2.6),
    ]

    feat = builder.build(obs, assessments, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    assert feat.anomaly_count == 1
    assert feat.sample_count == 4
    assert feat.anomaly_ratio == 0.25


# 17. Site filtering
def test_17_site_filtering():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs_alpha = make_obs(site_id="SITE_ALPHA", value=2.0, timestamp=t0)
    obs_beta = make_obs(site_id="SITE_BETA", value=8.0, timestamp=t0)

    feat = builder.build([obs_alpha, obs_beta], None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=10))
    assert feat.sample_count == 1
    assert feat.mean == 2.0


# 18. Parameter filtering
def test_18_parameter_filtering():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs_water = make_obs(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.0, timestamp=t0)
    obs_rain = make_obs(parameter=ParameterType.RAINFALL, unit="mm/hr", value=15.0, timestamp=t0)

    feat = builder.build([obs_water, obs_rain], None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=10))
    assert feat.sample_count == 1
    assert feat.mean == 2.0


# 19. Time-window filtering
def test_19_time_window_filtering():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs_before = make_obs(value=1.0, timestamp=t0 - timedelta(minutes=15))
    obs_in_window = make_obs(value=2.0, timestamp=t0)
    obs_after = make_obs(value=3.0, timestamp=t0 + timedelta(minutes=45))

    feat = builder.build(
        [obs_before, obs_in_window, obs_after],
        None,
        "SITE_ALPHA",
        ParameterType.WATER_LEVEL,
        t0 - timedelta(minutes=5),
        t0 + timedelta(minutes=10),
    )
    assert feat.sample_count == 1
    assert feat.latest_value == 2.0


# 20. Deterministic output
def test_20_deterministic_output():
    builder = TemporalFeatureBuilder()
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    obs = [
        make_obs(value=2.0, timestamp=t0),
        make_obs(value=2.5, timestamp=t0 + timedelta(minutes=10)),
        make_obs(value=3.0, timestamp=t0 + timedelta(minutes=20)),
    ]

    res1 = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))
    res2 = builder.build(obs, None, "SITE_ALPHA", ParameterType.WATER_LEVEL, t0, t0 + timedelta(minutes=30))

    assert res1.trend_direction == res2.trend_direction
    assert res1.absolute_change == res2.absolute_change
    assert res1.rate_of_change == res2.rate_of_change
    assert res1.mean == res2.mean
    assert res1.sample_count == res2.sample_count
