"""Unit tests for Phase 7 LearningEligibilityEvaluator."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from pydantic import ValidationError

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.learning.eligibility import LearningEligibilityEvaluator
from engine.learning.models import LearningDecision, LearningEligibility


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


def test_1_valid_normal_observation_eligible() -> None:
    """Test 1: Verify valid, normal observation is classified as ELIGIBLE."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs()
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert decision.decision == LearningEligibility.ELIGIBLE
    assert decision.observation_id == obs.observation_id


def test_2_degraded_observation_rejected() -> None:
    """Test 2: Verify degraded observation (quality < 0.80) is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs(quality_score=0.75)
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert decision.decision == LearningEligibility.REJECTED_QUALITY
    assert "degraded" in decision.reason.lower()


def test_3_invalid_observation_rejected() -> None:
    """Test 3: Verify invalid observation (wrong unit) is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs(unit="m")  # expected mm/hr for rainfall
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert decision.decision == LearningEligibility.REJECTED_QUALITY
    assert "INVALID" in decision.reason


def test_4_anomalous_observation_rejected() -> None:
    """Test 4: Verify anomalous observation is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs()
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.ANOMALOUS)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert decision.decision == LearningEligibility.REJECTED_ANOMALY
    assert "anomalous" in decision.reason.lower()


def test_5_insufficient_quality_anomaly_rejected() -> None:
    """Test 5: Verify INSUFFICIENT_QUALITY anomaly status is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs()
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.INSUFFICIENT_QUALITY)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert decision.decision == LearningEligibility.REJECTED_QUALITY


def test_6_insufficient_baseline_anomaly_rejected() -> None:
    """Test 6: Verify INSUFFICIENT_BASELINE anomaly status is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs()
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.INSUFFICIENT_BASELINE)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert decision.decision == LearningEligibility.REJECTED_ANOMALY
    assert "insufficient baseline" in decision.reason.lower()


def test_7_site_mismatch_rejected() -> None:
    """Test 7: Verify site mismatch is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs(site_id="SITE_01")
    anomaly = _make_anomaly(obs.observation_id, site_id="SITE_01", status=AnomalyStatus.NORMAL)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly, expected_site_id="SITE_02")
    assert decision.decision == LearningEligibility.REJECTED_SITE
    assert "Site mismatch" in decision.reason


def test_8_parameter_mismatch_rejected() -> None:
    """Test 8: Verify parameter mismatch is rejected."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs(parameter=ParameterType.RAINFALL)
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)
    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly, expected_parameter=ParameterType.WATER_LEVEL)
    assert decision.decision == LearningEligibility.REJECTED_PARAMETER
    assert "Parameter mismatch" in decision.reason


def test_9_timestamp_regression_rejected() -> None:
    """Test 9: Verify out-of-order or duplicate timestamp is rejected."""
    evaluator = LearningEligibilityEvaluator()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    obs = _make_obs(timestamp=t0)
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)

    # Same timestamp as previous
    decision_same = evaluator.evaluate(obs, anomaly_assessment=anomaly, previous_timestamp=t0)
    assert decision_same.decision == LearningEligibility.REJECTED_TIMESTAMP

    # Older timestamp than previous
    decision_older = evaluator.evaluate(obs, anomaly_assessment=anomaly, previous_timestamp=t0 + timedelta(minutes=5))
    assert decision_older.decision == LearningEligibility.REJECTED_TIMESTAMP


def test_10_valid_chronological_observation_accepted() -> None:
    """Test 10: Verify strictly advancing chronological timestamp is accepted."""
    evaluator = LearningEligibilityEvaluator()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = _make_obs(timestamp=t1)
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)

    decision = evaluator.evaluate(obs, anomaly_assessment=anomaly, previous_timestamp=t0)
    assert decision.decision == LearningEligibility.ELIGIBLE


def test_11_deterministic_decision() -> None:
    """Test 11: Verify repeated evaluation produces identical results."""
    evaluator = LearningEligibilityEvaluator()
    obs = _make_obs()
    anomaly = _make_anomaly(obs.observation_id, status=AnomalyStatus.NORMAL)

    d1 = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    d2 = evaluator.evaluate(obs, anomaly_assessment=anomaly)
    assert d1.decision == d2.decision
    assert d1.reason == d2.reason
    assert d1.observation_id == d2.observation_id


def test_12_extra_fields_rejected() -> None:
    """Test 12: Verify LearningDecision rejects extra fields."""
    with pytest.raises(ValidationError):
        LearningDecision(
            observation_id=uuid4(),
            site_id="SITE_01",
            parameter=ParameterType.RAINFALL,
            decision=LearningEligibility.ELIGIBLE,
            reason="Valid",
            forbidden_field="disallowed",
        )
