"""Unit tests for Risk/Action Intelligence (RAI) calculation engine.

Covers:
1. Full evidence coverage
2. Partial evidence coverage
3. Zero evidence coverage
4. Zero anomalies
5. Increasing anomaly count
6. Increasing rising-channel count
7. S0 contribution
8. S1 contribution
9. S2 contribution
10. S3 contribution
11. S4 contribution
12. S5 contribution
13. RAI always within [0, 1]
14. Deterministic calculation
15. Same input => same analytical values
16. Confidence within [0, 1]
17. No probability field
18. No hazard_state field
19. No alert_level field
"""

from datetime import datetime, timezone
from uuid import uuid4
import pytest

from backend.app.models.observation import ParameterType
from engine.decision.models import RAIAssessment
from engine.decision.rai import RAICalculator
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
    anomalous_parameters: list[ParameterType] | None = None,
    anomaly_count: int = 0,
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
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
    )


def make_state(
    state: StateLevel = StateLevel.S0,
    coverage: float = 1.0,
    anomaly_count: int = 0,
    anomalous_params: list[ParameterType] | None = None,
) -> StateAssessment:
    return StateAssessment(
        site_id="SITE_TEST",
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        state=state,
        previous_state=None,
        state_changed=True,
        evidence_coverage=coverage,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_params or [],
        supporting_reasons=["Test state reason"],
    )


# 1. Full evidence coverage
def test_1_full_evidence_coverage():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S0, coverage=1.0)
    res = calc.calculate(st, ev)
    assert res.evidence_coverage == 1.0
    # coverage_comp=1.0 * 0.25 = 0.25, anomaly_comp=0, trend_comp=0, state_comp=0 => rai=0.25
    assert abs(res.rai_score - 0.25) < 1e-6
    assert res.confidence == 1.0


# 2. Partial evidence coverage
def test_2_partial_evidence_coverage():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=None,
    )
    st = make_state(StateLevel.S0, coverage=2.0 / 3.0)
    res = calc.calculate(st, ev)
    assert abs(res.evidence_coverage - (2.0 / 3.0)) < 1e-6
    expected_rai = 0.25 * (2.0 / 3.0)
    assert abs(res.rai_score - expected_rai) < 1e-6


# 3. Zero evidence coverage
def test_3_zero_evidence_coverage():
    calc = RAICalculator()
    ev = make_evidence(coverage_ratio=0.0)
    st = make_state(StateLevel.S0, coverage=0.0)
    res = calc.calculate(st, ev)
    assert res.evidence_coverage == 0.0
    assert res.rai_score == 0.0
    assert res.confidence == 0.0
    assert res.rising_parameter_count == 0


# 4. Zero anomalies
def test_4_zero_anomalies():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, anomaly_count=0),
        water_level=make_feature(ParameterType.WATER_LEVEL, anomaly_count=0),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, anomaly_count=0),
        anomaly_count=0,
    )
    st = make_state(StateLevel.S0, anomaly_count=0)
    res = calc.calculate(st, ev)
    assert res.anomaly_ratio == 0.0
    assert res.anomalous_parameter_count == 0


# 5. Increasing anomaly count
def test_5_increasing_anomaly_count():
    calc = RAICalculator()
    ev1 = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, anomaly_count=2),
        water_level=make_feature(ParameterType.WATER_LEVEL, anomaly_count=0),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, anomaly_count=0),
        anomaly_count=2,
    )
    ev2 = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, anomaly_count=5),
        water_level=make_feature(ParameterType.WATER_LEVEL, anomaly_count=3),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, anomaly_count=0),
        anomaly_count=8,
    )
    st = make_state(StateLevel.S1)
    res1 = calc.calculate(st, ev1)
    res2 = calc.calculate(st, ev2)
    assert res2.rai_score > res1.rai_score
    assert res2.anomaly_ratio > res1.anomaly_ratio


# 6. Increasing rising-channel count
def test_6_increasing_rising_channel_count():
    calc = RAICalculator()
    ev_1_rising = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, trend=TrendDirection.RISING),
        water_level=make_feature(ParameterType.WATER_LEVEL, trend=TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, trend=TrendDirection.STABLE),
    )
    ev_3_rising = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, trend=TrendDirection.RISING),
        water_level=make_feature(ParameterType.WATER_LEVEL, trend=TrendDirection.RISING),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, trend=TrendDirection.RISING),
    )
    st = make_state(StateLevel.S1)
    res1 = calc.calculate(st, ev_1_rising)
    res3 = calc.calculate(st, ev_3_rising)
    assert res1.rising_parameter_count == 1
    assert res3.rising_parameter_count == 3
    assert res3.rai_score > res1.rai_score


# 7-12. State S0 through S5 contributions
def test_7_state_s0_contribution():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S0)
    res = calc.calculate(st, ev)
    # state_comp = 0/5 = 0.0; rai = 0.25*1.0 = 0.25
    assert abs(res.rai_score - 0.25) < 1e-6


def test_8_state_s1_contribution():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S1)
    res = calc.calculate(st, ev)
    # state_comp = 1/5 = 0.2; contribution = 0.20 * 0.2 = 0.04; rai = 0.25 + 0.04 = 0.29
    assert abs(res.rai_score - 0.29) < 1e-6


def test_9_state_s2_contribution():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S2)
    res = calc.calculate(st, ev)
    # state_comp = 2/5 = 0.4; contribution = 0.20 * 0.4 = 0.08; rai = 0.25 + 0.08 = 0.33
    assert abs(res.rai_score - 0.33) < 1e-6


def test_10_state_s3_contribution():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S3)
    res = calc.calculate(st, ev)
    # state_comp = 3/5 = 0.6; contribution = 0.20 * 0.6 = 0.12; rai = 0.25 + 0.12 = 0.37
    assert abs(res.rai_score - 0.37) < 1e-6


def test_11_state_s4_contribution():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S4)
    res = calc.calculate(st, ev)
    # state_comp = 4/5 = 0.8; contribution = 0.20 * 0.8 = 0.16; rai = 0.25 + 0.16 = 0.41
    assert abs(res.rai_score - 0.41) < 1e-6


def test_12_state_s5_contribution():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL),
        water_level=make_feature(ParameterType.WATER_LEVEL),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE),
    )
    st = make_state(StateLevel.S5)
    res = calc.calculate(st, ev)
    # state_comp = 5/5 = 1.0; contribution = 0.20 * 1.0 = 0.20; rai = 0.25 + 0.20 = 0.45
    assert abs(res.rai_score - 0.45) < 1e-6


# 13. RAI always within [0, 1]
def test_13_rai_always_within_bounds():
    calc = RAICalculator()
    # Peak inputs
    ev_peak = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, trend=TrendDirection.RISING, anomaly_count=10),
        water_level=make_feature(ParameterType.WATER_LEVEL, trend=TrendDirection.RISING, anomaly_count=10),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, trend=TrendDirection.RISING, anomaly_count=10),
        anomaly_count=30,
        coverage_ratio=1.0,
    )
    st_peak = make_state(StateLevel.S5)
    res_peak = calc.calculate(st_peak, ev_peak)
    assert 0.0 <= res_peak.rai_score <= 1.0

    # Minimal inputs
    ev_min = make_evidence(coverage_ratio=0.0)
    st_min = make_state(StateLevel.S0, coverage=0.0)
    res_min = calc.calculate(st_min, ev_min)
    assert 0.0 <= res_min.rai_score <= 1.0


# 14. Deterministic calculation
def test_14_deterministic_calculation():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, trend=TrendDirection.RISING, anomaly_count=2),
        water_level=make_feature(ParameterType.WATER_LEVEL, trend=TrendDirection.STABLE, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, trend=TrendDirection.STABLE, anomaly_count=0),
        anomaly_count=3,
    )
    st = make_state(StateLevel.S2)
    res1 = calc.calculate(st, ev)
    res2 = calc.calculate(st, ev)
    assert res1.rai_score == res2.rai_score
    assert res1.confidence == res2.confidence
    assert res1.anomaly_ratio == res2.anomaly_ratio
    assert res1.reasons == res2.reasons


# 15. Same input => same analytical values
def test_15_same_input_produces_identical_analytical_values():
    calc = RAICalculator()
    ev = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, trend=TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, trend=TrendDirection.RISING, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, trend=TrendDirection.STABLE, anomaly_count=0),
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        anomaly_count=2,
    )
    st = make_state(StateLevel.S2, anomaly_count=2, anomalous_params=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL])
    res_a = calc.calculate(st, ev)
    res_b = calc.calculate(st, ev)

    assert res_a.site_id == res_b.site_id
    assert res_a.state == res_b.state
    assert res_a.evidence_coverage == res_b.evidence_coverage
    assert res_a.anomaly_ratio == res_b.anomaly_ratio
    assert res_a.rising_parameter_count == res_b.rising_parameter_count
    assert res_a.anomalous_parameter_count == res_b.anomalous_parameter_count
    assert res_a.rai_score == res_b.rai_score
    assert res_a.confidence == res_b.confidence


# 16. Confidence within [0, 1]
def test_16_confidence_within_bounds():
    calc = RAICalculator()
    for cov in [0.0, 0.33, 0.67, 1.0]:
        ev = make_evidence(
            rainfall=make_feature(ParameterType.RAINFALL) if cov > 0.0 else None,
            water_level=make_feature(ParameterType.WATER_LEVEL) if cov > 0.33 else None,
            soil_moisture=make_feature(ParameterType.SOIL_MOISTURE) if cov > 0.67 else None,
            coverage_ratio=cov,
        )
        st = make_state(StateLevel.S1, coverage=cov)
        res = calc.calculate(st, ev)
        assert 0.0 <= res.confidence <= 1.0


# 17. No probability field
def test_17_no_probability_field_in_rai_assessment():
    fields = RAIAssessment.model_fields.keys()
    assert "probability" not in fields
    assert "flood_probability" not in fields
    assert "disaster_probability" not in fields


# 18. No hazard_state field
def test_18_no_hazard_state_field_in_rai_assessment():
    fields = RAIAssessment.model_fields.keys()
    assert "hazard_state" not in fields
    # Should only use canonical state field
    assert "state" in fields


# 19. No alert_level field
def test_19_no_alert_level_field_in_rai_assessment():
    fields = RAIAssessment.model_fields.keys()
    assert "alert_level" not in fields
    assert "alert" not in fields
    assert "evacuation" not in fields
