"""Unit tests for deterministic hazard state classifier (engine/state/classifier.py).

Covers:
16. Normal evidence -> S0
17. Early anomaly evidence -> S1
18. Multi-sensor worsening -> S2
19. Strong multi-sensor worsening -> S3
20. Severe synthetic evidence -> S4
21. Strongest synthetic evidence -> S5
22. Low coverage handled explicitly
23. Missing parameter does not create fabricated evidence
24. One anomalous parameter
25. Multiple anomalous parameters
26. All three anomalous parameters
27. Rising trend evidence
28. Stable evidence
29. Falling/recovery evidence
30. Deterministic repeated evaluation
31. Supporting reasons are populated
32. No risk_score field in StateAssessment
33. No probability field in StateAssessment
34. No alert_level field in StateAssessment
35. No action_window field in StateAssessment
"""

from datetime import datetime, timezone
import pytest

from backend.app.models.observation import ParameterType
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.classifier import StateClassifier
from engine.state.config import StateConfig
from engine.state.models import StateAssessment, StateLevel


def make_feature(
    parameter: ParameterType,
    trend: TrendDirection = TrendDirection.STABLE,
    rate_of_change: float | None = 0.0,
    anomaly_count: int = 0,
    sample_count: int = 5,
) -> TemporalFeature:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    return TemporalFeature(
        site_id="SITE_TEST",
        parameter=parameter,
        window_start=t0,
        window_end=t0,
        sample_count=sample_count,
        latest_value=10.0,
        first_value=10.0,
        mean=10.0,
        minimum=10.0,
        maximum=10.0,
        absolute_change=0.0,
        rate_of_change=rate_of_change,
        trend_direction=trend,
        anomaly_count=anomaly_count,
        anomaly_ratio=anomaly_count / sample_count if sample_count > 0 else 0.0,
    )


def make_snapshot(
    rainfall: TemporalFeature | None = None,
    water_level: TemporalFeature | None = None,
    soil_moisture: TemporalFeature | None = None,
    anomalous_parameters: list[ParameterType] | None = None,
    anomaly_count: int = 0,
    site_id: str = "SITE_TEST",
) -> EvidenceSnapshot:
    available = []
    missing = []
    for param, feat in [
        (ParameterType.RAINFALL, rainfall),
        (ParameterType.WATER_LEVEL, water_level),
        (ParameterType.SOIL_MOISTURE, soil_moisture),
    ]:
        if feat is not None:
            available.append(param)
        else:
            missing.append(param)

    return EvidenceSnapshot(
        site_id=site_id,
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        rainfall_feature=rainfall,
        water_level_feature=water_level,
        soil_moisture_feature=soil_moisture,
        available_parameters=available,
        missing_parameters=missing,
        coverage_ratio=len(available) / 3.0,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
    )


# 16. Normal evidence -> S0
def test_16_normal_evidence_produces_s0():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=0,
        anomalous_parameters=[],
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S0
    assert any("normal" in r.lower() for r in reasons)


# 17. Early anomaly evidence -> S1
def test_17_early_anomaly_evidence_produces_s1():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S1
    assert any("early deviation" in r.lower() for r in reasons)


# 18. Multi-sensor worsening -> S2
def test_18_multi_sensor_worsening_produces_s2():
    classifier = StateClassifier()
    # 2 rising parameters
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S2
    assert any("multiple supporting" in r.lower() for r in reasons)


# 19. Strong multi-sensor worsening -> S3
def test_19_strong_multi_sensor_worsening_produces_s3():
    classifier = StateClassifier()
    # 3 rising parameters, moderate anomaly ratio
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.05, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.005, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=0),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S3
    assert any("strong multi-sensor worsening" in r.lower() for r in reasons)


# 20. Severe synthetic evidence -> S4
def test_20_severe_synthetic_evidence_produces_s4():
    classifier = StateClassifier()
    # All 3 anomalous with high rising rate
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.15, anomaly_count=3),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=3),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, rate_of_change=0.00, anomaly_count=2),
        anomaly_count=8,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S4
    assert any("severe multi-sensor" in r.lower() for r in reasons)


# 21. Strongest synthetic evidence -> S5
def test_21_strongest_synthetic_evidence_produces_s5():
    classifier = StateClassifier()
    # All 3 anomalous, all 3 rising, strong water level surge
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.20, anomaly_count=4),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.03, anomaly_count=4),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, rate_of_change=0.08, anomaly_count=4),
        anomaly_count=12,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S5
    assert any("strongest multi-sensor evidence" in r.lower() for r in reasons)


# 22. Low coverage handled explicitly
def test_22_low_coverage_handled_explicitly():
    classifier = StateClassifier()
    # Only 1 parameter -> coverage = 1/3 = 0.3333 < 0.6667
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=None,
        soil_moisture=None,
    )
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S0
    assert any("coverage" in r.lower() and "below minimum threshold" in r.lower() for r in reasons)


# 23. Missing parameter does not create fabricated evidence
def test_23_missing_parameter_does_not_fabricate_evidence():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=None,
    )
    assert snap.soil_moisture_feature is None
    assert ParameterType.SOIL_MOISTURE in snap.missing_parameters
    state, reasons = classifier.classify(snap)
    assert state == StateLevel.S0


# 24. One anomalous parameter -> S1
def test_24_one_anomalous_parameter():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    state, _ = classifier.classify(snap)
    assert state == StateLevel.S1


# 25. Multiple anomalous parameters -> S2
def test_25_multiple_anomalous_parameters():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    state, _ = classifier.classify(snap)
    assert state == StateLevel.S2


# 26. All three anomalous parameters -> S4
def test_26_all_three_anomalous_parameters():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, anomaly_count=1),
        anomaly_count=3,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
    )
    state, _ = classifier.classify(snap)
    assert state == StateLevel.S4


# 27. Rising trend evidence -> triggers S1 or S2
def test_27_rising_trend_evidence():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    state, _ = classifier.classify(snap)
    assert state == StateLevel.S1


# 28. Stable evidence -> S0
def test_28_stable_evidence():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    state, _ = classifier.classify(snap)
    assert state == StateLevel.S0


# 29. Falling / recovery evidence -> S0
def test_29_falling_recovery_evidence():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.FALLING),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.FALLING),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.FALLING),
    )
    state, _ = classifier.classify(snap)
    assert state == StateLevel.S0


# 30. Deterministic repeated evaluation
def test_30_deterministic_repeated_evaluation():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    state1, reasons1 = classifier.classify(snap)
    state2, reasons2 = classifier.classify(snap)
    assert state1 == state2 == StateLevel.S2
    assert reasons1 == reasons2


# 31. Supporting reasons are populated
def test_31_supporting_reasons_populated():
    classifier = StateClassifier()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    _, reasons = classifier.classify(snap)
    assert len(reasons) > 0
    assert any("early deviation" in r.lower() for r in reasons)


# 32. Verification: No risk_score field in StateAssessment
def test_32_no_risk_score_field_in_state_assessment():
    fields = StateAssessment.model_fields.keys()
    assert "risk_score" not in fields
    assert "risk" not in fields


# 33. Verification: No probability field in StateAssessment
def test_33_no_probability_field_in_state_assessment():
    fields = StateAssessment.model_fields.keys()
    assert "probability" not in fields
    assert "flood_probability" not in fields


# 34. Verification: No alert_level field in StateAssessment
def test_34_no_alert_level_field_in_state_assessment():
    fields = StateAssessment.model_fields.keys()
    assert "alert_level" not in fields
    assert "alert" not in fields


# 35. Verification: No action_window field in StateAssessment
def test_35_no_action_window_field_in_state_assessment():
    fields = StateAssessment.model_fields.keys()
    assert "action_window" not in fields
    assert "awe" not in fields
    assert "rai" not in fields
