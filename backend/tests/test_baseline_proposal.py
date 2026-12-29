"""Unit tests for Phase 7 BaselineProposalBuilder."""

from datetime import datetime, timedelta, timezone
import math
from uuid import uuid4
import pytest

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.baseline.models import BaselineProfile
from engine.learning.models import BaselineStatistics, BaselineUpdateProposal
from engine.learning.proposal import BaselineProposalBuilder


def _make_obs(
    site_id: str = "SITE_01",
    parameter: ParameterType = ParameterType.RAINFALL,
    value: float = 15.0,
    timestamp: datetime | None = None,
    quality_score: float = 1.0,
    unit: str = "mm/hr",
) -> Observation:
    return Observation(
        observation_id=uuid4(),
        timestamp=timestamp or datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc),
        site_id=site_id,
        source_id="test_adapter",
        parameter=parameter,
        value=value,
        unit=unit,
        quality_score=quality_score,
        reliability_score=1.0,
    )


def _make_anomaly(
    observation_id: uuid4,
    site_id: str = "SITE_01",
    parameter: ParameterType = ParameterType.RAINFALL,
    status: AnomalyStatus = AnomalyStatus.NORMAL,
    value: float = 15.0,
) -> AnomalyAssessment:
    return AnomalyAssessment(
        observation_id=observation_id,
        site_id=site_id,
        parameter=parameter,
        status=status,
        value=value,
    )


def test_24_valid_observations_accepted() -> None:
    """Test 24: Verify valid normal observations are included in proposal."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs = [_make_obs(value=10.0, timestamp=t0), _make_obs(value=20.0, timestamp=t0 + timedelta(minutes=5))]
    anomalies = [_make_anomaly(o.observation_id, value=o.value) for o in obs]

    proposal = builder.build(
        existing_baseline=None,
        observations=obs,
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.status == "PROPOSED"
    assert proposal.added_sample_count == 2
    assert proposal.proposed_sample_count == 2
    assert proposal.proposed_statistics.mean == 15.0


def test_25_degraded_observations_excluded() -> None:
    """Test 25: Verify degraded observations are excluded from proposed statistics."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs_valid = _make_obs(value=10.0, timestamp=t0)
    obs_degraded = _make_obs(value=50.0, timestamp=t0 + timedelta(minutes=5), quality_score=0.7)
    anomalies = [
        _make_anomaly(obs_valid.observation_id, value=10.0),
        _make_anomaly(obs_degraded.observation_id, value=50.0),
    ]

    proposal = builder.build(
        existing_baseline=None,
        observations=[obs_valid, obs_degraded],
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.added_sample_count == 1
    assert proposal.proposed_statistics.mean == 10.0
    assert obs_degraded.observation_id not in proposal.source_observation_ids


def test_26_invalid_observations_excluded() -> None:
    """Test 26: Verify invalid observations (wrong unit) are excluded."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs_valid = _make_obs(value=10.0, timestamp=t0)
    obs_invalid = _make_obs(value=50.0, timestamp=t0 + timedelta(minutes=5), unit="m")
    anomalies = [
        _make_anomaly(obs_valid.observation_id, value=10.0),
        _make_anomaly(obs_invalid.observation_id, value=50.0),
    ]

    proposal = builder.build(
        existing_baseline=None,
        observations=[obs_valid, obs_invalid],
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.added_sample_count == 1
    assert proposal.proposed_statistics.mean == 10.0


def test_27_anomalous_observations_excluded() -> None:
    """Test 27: Verify anomalous observations are excluded from proposal."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs_normal = _make_obs(value=10.0, timestamp=t0)
    obs_anomaly = _make_obs(value=100.0, timestamp=t0 + timedelta(minutes=5))
    anomalies = [
        _make_anomaly(obs_normal.observation_id, value=10.0, status=AnomalyStatus.NORMAL),
        _make_anomaly(obs_anomaly.observation_id, value=100.0, status=AnomalyStatus.ANOMALOUS),
    ]

    proposal = builder.build(
        existing_baseline=None,
        observations=[obs_normal, obs_anomaly],
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.added_sample_count == 1
    assert proposal.proposed_statistics.mean == 10.0
    assert obs_anomaly.observation_id not in proposal.source_observation_ids


def test_28_site_filtering() -> None:
    """Test 28: Verify observations from other sites are filtered out."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs1 = _make_obs(site_id="SITE_01", value=10.0, timestamp=t0)
    obs2 = _make_obs(site_id="SITE_02", value=99.0, timestamp=t0 + timedelta(minutes=5))
    anomalies = [
        _make_anomaly(obs1.observation_id, site_id="SITE_01", value=10.0),
        _make_anomaly(obs2.observation_id, site_id="SITE_02", value=99.0),
    ]

    proposal = builder.build(
        existing_baseline=None,
        observations=[obs1, obs2],
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.added_sample_count == 1
    assert proposal.proposed_statistics.mean == 10.0


def test_29_parameter_filtering() -> None:
    """Test 29: Verify observations with other parameters are filtered out."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs_rain = _make_obs(parameter=ParameterType.RAINFALL, value=10.0, timestamp=t0)
    obs_water = _make_obs(parameter=ParameterType.WATER_LEVEL, value=2.0, timestamp=t0 + timedelta(minutes=5), unit="m")
    anomalies = [
        _make_anomaly(obs_rain.observation_id, parameter=ParameterType.RAINFALL, value=10.0),
        _make_anomaly(obs_water.observation_id, parameter=ParameterType.WATER_LEVEL, value=2.0),
    ]

    proposal = builder.build(
        existing_baseline=None,
        observations=[obs_rain, obs_water],
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.added_sample_count == 1
    assert proposal.parameter == ParameterType.RAINFALL


def test_30_chronological_ordering() -> None:
    """Test 30: Verify observations supplied out of order are sorted chronologically."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    obs_late = _make_obs(value=30.0, timestamp=t2)
    obs_early = _make_obs(value=10.0, timestamp=t0)
    obs_mid = _make_obs(value=20.0, timestamp=t1)

    obs_shuffled = [obs_late, obs_early, obs_mid]
    anomalies = [_make_anomaly(o.observation_id, value=o.value) for o in obs_shuffled]

    proposal = builder.build(
        existing_baseline=None,
        observations=obs_shuffled,
        anomaly_assessments=anomalies,
        site_id="SITE_01",
        parameter=ParameterType.RAINFALL,
    )
    assert proposal.added_sample_count == 3
    # Source observation IDs should be sorted in chronological order
    assert proposal.source_observation_ids == [obs_early.observation_id, obs_mid.observation_id, obs_late.observation_id]


def test_31_proposal_sample_count() -> None:
    """Test 31: Verify proposed sample count reflects existing + added."""
    builder = BaselineProposalBuilder()
    existing = BaselineStatistics(sample_count=4, mean=13.0, standard_deviation=math.sqrt(5.0), minimum=10.0, maximum=16.0)
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs = [_make_obs(value=18.0, timestamp=t0), _make_obs(value=20.0, timestamp=t0 + timedelta(minutes=5))]
    anomalies = [_make_anomaly(o.observation_id, value=o.value) for o in obs]

    proposal = builder.build(existing, obs, anomalies, "SITE_01", ParameterType.RAINFALL)
    assert proposal.previous_sample_count == 4
    assert proposal.added_sample_count == 2
    assert proposal.proposed_sample_count == 6


def test_32_proposal_statistics() -> None:
    """Test 32: Verify proposed statistics match exact mathematical expectation."""
    builder = BaselineProposalBuilder()
    existing = BaselineStatistics(sample_count=4, mean=13.0, standard_deviation=math.sqrt(5.0), minimum=10.0, maximum=16.0)
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs = [_make_obs(value=18.0, timestamp=t0), _make_obs(value=20.0, timestamp=t0 + timedelta(minutes=5))]
    anomalies = [_make_anomaly(o.observation_id, value=o.value) for o in obs]

    proposal = builder.build(existing, obs, anomalies, "SITE_01", ParameterType.RAINFALL)
    assert proposal.proposed_statistics.mean == 15.0
    assert math.isclose(proposal.proposed_statistics.standard_deviation, math.sqrt(35.0 / 3.0), rel_tol=1e-9)
    assert proposal.proposed_statistics.minimum == 10.0
    assert proposal.proposed_statistics.maximum == 20.0


def test_33_source_observation_ids() -> None:
    """Test 33: Verify proposal contains exact eligible observation IDs."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs = [_make_obs(value=18.0, timestamp=t0)]
    anomalies = [_make_anomaly(obs[0].observation_id, value=18.0)]

    proposal = builder.build(None, obs, anomalies, "SITE_01", ParameterType.RAINFALL)
    assert proposal.source_observation_ids == [obs[0].observation_id]


def test_34_rejected_proposal_when_no_eligible_observations() -> None:
    """Test 34: Verify a REJECTED proposal is generated when no observations qualify."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs_degraded = _make_obs(value=18.0, timestamp=t0, quality_score=0.5)
    anomalies = [_make_anomaly(obs_degraded.observation_id, value=18.0)]

    proposal = builder.build(None, [obs_degraded], anomalies, "SITE_01", ParameterType.RAINFALL)
    assert proposal.status == "REJECTED"
    assert proposal.added_sample_count == 0
    assert len(proposal.rejection_reasons) > 0


def test_35_deterministic_proposal() -> None:
    """Test 35: Verify repeated proposal generation produces identical outputs."""
    builder = BaselineProposalBuilder()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs = [_make_obs(value=18.0, timestamp=t0)]
    anomalies = [_make_anomaly(obs[0].observation_id, value=18.0)]

    p1 = builder.build(None, obs, anomalies, "SITE_01", ParameterType.RAINFALL)
    p2 = builder.build(None, obs, anomalies, "SITE_01", ParameterType.RAINFALL)
    assert p1.proposed_statistics == p2.proposed_statistics
    assert p1.source_observation_ids == p2.source_observation_ids
