"""Unit tests for Action Window Estimation (AWE) engine.

Covers:
20. S0 => NOT_APPLICABLE
21. S1 => ESTIMATED
22. S2 => ESTIMATED
23. S3 => ESTIMATED
24. S4 => ESTIMATED
25. S5 => ESTIMATED
26. Higher RAI shortens synthetic window
27. Window minimum >= 1.0
28. Window <= base window
29. Zero coverage => INSUFFICIENT_EVIDENCE
30. Missing evidence does not fabricate a window
31. Deterministic output
32. No emergency recommendation/evacuation fields
"""

from datetime import datetime, timezone
from uuid import uuid4
import pytest

from backend.app.models.observation import ParameterType
from engine.decision.awe import AWEEstimator, BASE_WINDOWS
from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.models import StateAssessment, StateLevel


def make_feature(
    param: ParameterType,
    trend: TrendDirection = TrendDirection.STABLE,
    rate_of_change: float = 0.0,
    anomaly_count: int = 0,
    sample_count: int = 5,
) -> TemporalFeature:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    effective_samples = max(sample_count, anomaly_count, 1)
    return TemporalFeature(
        site_id="SITE_TEST",
        parameter=param,
        window_start=t0,
        window_end=t0,
        sample_count=effective_samples,
        latest_value=10.0,
        first_value=10.0,
        mean=10.0,
        minimum=10.0,
        maximum=10.0,
        absolute_change=0.0,
        rate_of_change=rate_of_change,
        trend_direction=trend,
        anomaly_count=anomaly_count,
        anomaly_ratio=min(1.0, anomaly_count / effective_samples),
    )


def make_evidence(
    rainfall: TemporalFeature | None = None,
    water_level: TemporalFeature | None = None,
    soil_moisture: TemporalFeature | None = None,
    coverage_ratio: float | None = None,
) -> EvidenceSnapshot:
    available = []
    missing = []
    for p, f in [
        (ParameterType.RAINFALL, rainfall),
        (ParameterType.WATER_LEVEL, water_level),
        (ParameterType.SOIL_MOISTURE, soil_moisture),
    ]:
        if f is not None:
            available.append(p)
        else:
            missing.append(p)

    cov = coverage_ratio if coverage_ratio is not None else (len(available) / 3.0)
    return EvidenceSnapshot(
        site_id="SITE_TEST",
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        rainfall_feature=rainfall,
        water_level_feature=water_level,
        soil_moisture_feature=soil_moisture,
        available_parameters=available,
        missing_parameters=missing,
        coverage_ratio=cov,
        anomaly_count=0,
        anomalous_parameters=[],
    )


def make_state(state: StateLevel = StateLevel.S1) -> StateAssessment:
    return StateAssessment(
        site_id="SITE_TEST",
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        state=state,
        previous_state=None,
        state_changed=True,
        evidence_coverage=1.0,
        anomaly_count=0,
        anomalous_parameters=[],
        supporting_reasons=["Test state"],
    )


def make_rai(state: StateLevel = StateLevel.S1, rai_score: float = 0.5, confidence: float = 1.0) -> RAIAssessment:
    return RAIAssessment(
        assessment_id=uuid4(),
        site_id="SITE_TEST",
        state=state,
        evidence_coverage=1.0,
        anomaly_ratio=0.0,
        rising_parameter_count=0,
        anomalous_parameter_count=0,
        rai_score=rai_score,
        confidence=confidence,
        computed_at=datetime.now(timezone.utc),
        reasons=["Test RAI reason"],
    )


# 20. S0 => NOT_APPLICABLE
def test_20_s0_produces_not_applicable():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S0)
    rai = make_rai(StateLevel.S0, rai_score=0.25)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.NOT_APPLICABLE
    assert awe.estimated_window_minutes is None
    assert any("normal" in r.lower() or "not applicable" in r.lower() for r in awe.reasons)


# 21-25. S1 through S5 produce ESTIMATED with correct base window scaling
def test_21_s1_produces_estimated():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S1)
    rai = make_rai(StateLevel.S1, rai_score=0.4)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.ESTIMATED
    assert awe.estimated_window_minutes is not None
    # S1 base = 120.0, window = 120 * (1 - 0.5 * 0.4) = 120 * 0.8 = 96.0
    assert abs(awe.estimated_window_minutes - 96.0) < 1e-6


def test_22_s2_produces_estimated():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S2)
    rai = make_rai(StateLevel.S2, rai_score=0.5)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.ESTIMATED
    # S2 base = 90.0, window = 90 * (1 - 0.5 * 0.5) = 90 * 0.75 = 67.5
    assert abs(awe.estimated_window_minutes - 67.5) < 1e-6


def test_23_s3_produces_estimated():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S3)
    rai = make_rai(StateLevel.S3, rai_score=0.6)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.ESTIMATED
    # S3 base = 60.0, window = 60 * (1 - 0.5 * 0.6) = 60 * 0.7 = 42.0
    assert abs(awe.estimated_window_minutes - 42.0) < 1e-6


def test_24_s4_produces_estimated():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S4)
    rai = make_rai(StateLevel.S4, rai_score=0.8)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.ESTIMATED
    # S4 base = 30.0, window = 30 * (1 - 0.5 * 0.8) = 30 * 0.6 = 18.0
    assert abs(awe.estimated_window_minutes - 18.0) < 1e-6


def test_25_s5_produces_estimated():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S5)
    rai = make_rai(StateLevel.S5, rai_score=1.0)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.ESTIMATED
    # S5 base = 15.0, window = 15 * (1 - 0.5 * 1.0) = 15 * 0.5 = 7.5
    assert abs(awe.estimated_window_minutes - 7.5) < 1e-6


# 26. Higher RAI shortens synthetic window
def test_26_higher_rai_shortens_synthetic_window():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S3)
    rai_low = make_rai(StateLevel.S3, rai_score=0.2)
    rai_high = make_rai(StateLevel.S3, rai_score=0.8)

    awe_low = estimator.estimate(st, ev, rai_low)
    awe_high = estimator.estimate(st, ev, rai_high)

    assert awe_high.estimated_window_minutes < awe_low.estimated_window_minutes


# 27. Window minimum >= 1.0
def test_27_window_minimum_clamped_to_one_minute():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S5)
    # With hypothetical extreme calculation, window never drops below 1.0
    rai_peak = make_rai(StateLevel.S5, rai_score=1.0)
    awe = estimator.estimate(st, ev, rai_peak)
    assert awe.estimated_window_minutes >= 1.0


# 28. Window <= base window
def test_28_window_never_exceeds_base_window():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    for state, base in BASE_WINDOWS.items():
        st = make_state(state)
        rai_zero = make_rai(state, rai_score=0.0)
        awe = estimator.estimate(st, ev, rai_zero)
        assert awe.estimated_window_minutes <= base
        # At rai=0.0, window == base
        assert abs(awe.estimated_window_minutes - base) < 1e-6


# 29. Zero coverage => INSUFFICIENT_EVIDENCE
def test_29_zero_coverage_produces_insufficient_evidence():
    estimator = AWEEstimator()
    ev = make_evidence(coverage_ratio=0.0)
    st = make_state(StateLevel.S3)
    rai = make_rai(StateLevel.S3, rai_score=0.5)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.INSUFFICIENT_EVIDENCE
    assert awe.estimated_window_minutes is None


# 30. Missing evidence does not fabricate a window
def test_30_missing_evidence_does_not_fabricate_window():
    estimator = AWEEstimator()
    # Empty available parameters
    ev = EvidenceSnapshot(
        site_id="SITE_TEST",
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        rainfall_feature=None,
        water_level_feature=None,
        soil_moisture_feature=None,
        available_parameters=[],
        missing_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
        coverage_ratio=0.0,
        anomaly_count=0,
        anomalous_parameters=[],
    )
    st = make_state(StateLevel.S2)
    rai = make_rai(StateLevel.S2, rai_score=0.5)
    awe = estimator.estimate(st, ev, rai)
    assert awe.status == AWEStatus.INSUFFICIENT_EVIDENCE
    assert awe.estimated_window_minutes is None


# 31. Deterministic output
def test_31_deterministic_output():
    estimator = AWEEstimator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S3)
    rai = make_rai(StateLevel.S3, rai_score=0.6)
    awe1 = estimator.estimate(st, ev, rai)
    awe2 = estimator.estimate(st, ev, rai)

    assert awe1.status == awe2.status
    assert awe1.estimated_window_minutes == awe2.estimated_window_minutes
    assert awe1.confidence == awe2.confidence
    assert awe1.reasons == awe2.reasons


# 32. No emergency recommendation/evacuation fields
def test_32_no_emergency_recommendation_fields_in_awe():
    fields = AWEAssessment.model_fields.keys()
    assert "evacuation" not in fields
    assert "evacuation_order" not in fields
    assert "recommendation" not in fields
    assert "action" not in fields
    assert "hazard_level" not in fields
    assert "probability" not in fields
