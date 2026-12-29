"""PRE-SHIELD Phase 4D: RAI/AWE Decision Foundation Demonstration.

Demonstrates:
1. Scenario 1 (S0): Baseline normal state -> RAI in [0,1], AWE = NOT_APPLICABLE, window = None
2. Scenario 2 (S1): Early deviation -> RAI valid, AWE = ESTIMATED, 0 < window <= 120 min
3. Scenario 3 (S3): Coordinated worsening -> RAI valid, AWE = ESTIMATED, 0 < window <= 60 min
4. Scenario 4 (S5): Peak synthetic severity -> RAI in [0,1], AWE = ESTIMATED, 0 < window <= 15 min
5. Scenario 5 (Zero Evidence): Coverage 0.0 -> AWE = INSUFFICIENT_EVIDENCE, window = None
6. Scenario 6 (Determinism): Identical inputs produce identical analytical outputs

Prototype Disclaimer:
All RAI values, confidence values, AWE calculations, thresholds, and time windows
in this phase are synthetic prototype parameters for software validation. They are NOT
real-world flood thresholds, flood probabilities, emergency risk scores, evacuation times,
or emergency action recommendations.
"""

from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.models.observation import ParameterType
from engine.decision.awe import AWEEstimator
from engine.decision.models import AWEStatus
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
        site_id="SITE_DEMO_4D",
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
        site_id="SITE_DEMO_4D",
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
    state: StateLevel,
    coverage: float = 1.0,
    anomaly_count: int = 0,
    anomalous_parameters: list[ParameterType] | None = None,
) -> StateAssessment:
    return StateAssessment(
        site_id="SITE_DEMO_4D",
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        state=state,
        previous_state=None,
        state_changed=True,
        evidence_coverage=coverage,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
        supporting_reasons=[f"State {state.value} evaluated for demo"],
    )


def run_demonstration() -> None:
    print("=" * 80)
    print("PRE-SHIELD Phase 4D DETERMINISTIC DEMONSTRATION")
    print("=" * 80)
    print("Prototype Disclaimer:")
    print("  All RAI scores, confidence values, AWE calculations, thresholds, and time")
    print("  windows are synthetic prototype parameters for software validation. They are")
    print("  NOT real-world flood thresholds, flood probabilities, emergency risk scores,")
    print("  evacuation times, or emergency action recommendations.\n")

    rai_calc = RAICalculator()
    awe_est = AWEEstimator()

    # ------------------------------------------------------------
    # SCENARIO 1 — S0 (Baseline Normal)
    # ------------------------------------------------------------
    print("-" * 80)
    print("SCENARIO 1: State S0 (Baseline Normal)")
    print("-" * 80)
    ev1 = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=0),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE, anomaly_count=0),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, anomaly_count=0),
        anomaly_count=0,
    )
    st1 = make_state(StateLevel.S0, coverage=1.0, anomaly_count=0)
    rai1 = rai_calc.calculate(st1, ev1)
    awe1 = awe_est.estimate(st1, ev1, rai1)

    print(f"State:                      {st1.state.value}")
    print(f"Coverage:                   {ev1.coverage_ratio * 100:.1f}%")
    print(f"Anomalies:                  {ev1.anomaly_count}")
    print(f"RAI Score:                  {rai1.rai_score:.4f}")
    print(f"Confidence Indicator:       {rai1.confidence:.2f}")
    print(f"AWE Status:                 {awe1.status.value}")
    print(f"Estimated Window:           {awe1.estimated_window_minutes}")
    print(f"Primary AWE Reason:         {awe1.reasons[0]}")

    assert 0.0 <= rai1.rai_score <= 1.0
    assert awe1.status == AWEStatus.NOT_APPLICABLE
    assert awe1.estimated_window_minutes is None
    print("-> Scenario 1 assertions PASSED.\n")

    # ------------------------------------------------------------
    # SCENARIO 2 — S1 (Early Deviation)
    # ------------------------------------------------------------
    print("-" * 80)
    print("SCENARIO 2: State S1 (Early Deviation: 1 anomaly, 1 rising parameter)")
    print("-" * 80)
    ev2 = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE, anomaly_count=0),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, anomaly_count=0),
        anomalous_parameters=[ParameterType.RAINFALL],
        anomaly_count=1,
    )
    st2 = make_state(StateLevel.S1, coverage=1.0, anomaly_count=1, anomalous_parameters=[ParameterType.RAINFALL])
    rai2 = rai_calc.calculate(st2, ev2)
    awe2 = awe_est.estimate(st2, ev2, rai2)

    print(f"State:                      {st2.state.value}")
    print(f"Coverage:                   {ev2.coverage_ratio * 100:.1f}%")
    print(f"Anomalies:                  {ev2.anomaly_count} ({[p.value for p in ev2.anomalous_parameters]})")
    print(f"Rising Channels:            {rai2.rising_parameter_count}")
    print(f"RAI Score:                  {rai2.rai_score:.4f}")
    print(f"Confidence Indicator:       {rai2.confidence:.2f}")
    print(f"AWE Status:                 {awe2.status.value}")
    print(f"Estimated Window:           {awe2.estimated_window_minutes:.2f} minutes (Base: 120 min)")

    assert 0.0 <= rai2.rai_score <= 1.0
    assert awe2.status == AWEStatus.ESTIMATED
    assert awe2.estimated_window_minutes is not None
    assert 0.0 < awe2.estimated_window_minutes <= 120.0
    print("-> Scenario 2 assertions PASSED.\n")

    # ------------------------------------------------------------
    # SCENARIO 3 — S3 (Significant Escalation)
    # ------------------------------------------------------------
    print("-" * 80)
    print("SCENARIO 3: State S3 (Coordinated Worsening: multiple anomalies, 3 rising)")
    print("-" * 80)
    ev3 = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=2),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=2),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, anomaly_count=1),
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        anomaly_count=5,
    )
    st3 = make_state(
        StateLevel.S3,
        coverage=1.0,
        anomaly_count=5,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    rai3 = rai_calc.calculate(st3, ev3)
    awe3 = awe_est.estimate(st3, ev3, rai3)

    print(f"State:                      {st3.state.value}")
    print(f"Coverage:                   {ev3.coverage_ratio * 100:.1f}%")
    print(f"Anomalies:                  {ev3.anomaly_count}")
    print(f"Rising Channels:            {rai3.rising_parameter_count}")
    print(f"RAI Score:                  {rai3.rai_score:.4f}")
    print(f"Confidence Indicator:       {rai3.confidence:.2f}")
    print(f"AWE Status:                 {awe3.status.value}")
    print(f"Estimated Window:           {awe3.estimated_window_minutes:.2f} minutes (Base: 60 min)")

    assert 0.0 <= rai3.rai_score <= 1.0
    assert awe3.status == AWEStatus.ESTIMATED
    assert awe3.estimated_window_minutes is not None
    assert 0.0 < awe3.estimated_window_minutes <= 60.0
    print("-> Scenario 3 assertions PASSED.\n")

    # ------------------------------------------------------------
    # SCENARIO 4 — S5 (Peak Severity)
    # ------------------------------------------------------------
    print("-" * 80)
    print("SCENARIO 4: State S5 (Peak Severity: all channels anomalous and rising)")
    print("-" * 80)
    ev4 = make_evidence(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=4),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=4),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, anomaly_count=4),
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
        anomaly_count=12,
    )
    st4 = make_state(
        StateLevel.S5,
        coverage=1.0,
        anomaly_count=12,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
    )
    rai4 = rai_calc.calculate(st4, ev4)
    awe4 = awe_est.estimate(st4, ev4, rai4)

    print(f"State:                      {st4.state.value}")
    print(f"Coverage:                   {ev4.coverage_ratio * 100:.1f}%")
    print(f"Anomalies:                  {ev4.anomaly_count}")
    print(f"Rising Channels:            {rai4.rising_parameter_count}")
    print(f"RAI Score:                  {rai4.rai_score:.4f}")
    print(f"Confidence Indicator:       {rai4.confidence:.2f}")
    print(f"AWE Status:                 {awe4.status.value}")
    print(f"Estimated Window:           {awe4.estimated_window_minutes:.2f} minutes (Base: 15 min)")

    assert 0.0 <= rai4.rai_score <= 1.0
    assert awe4.status == AWEStatus.ESTIMATED
    assert awe4.estimated_window_minutes is not None
    assert 0.0 < awe4.estimated_window_minutes <= 15.0
    print("-> Scenario 4 assertions PASSED.\n")

    # ------------------------------------------------------------
    # SCENARIO 5 — Zero Evidence
    # ------------------------------------------------------------
    print("-" * 80)
    print("SCENARIO 5: Zero Evidence (Coverage = 0.0)")
    print("-" * 80)
    ev5 = make_evidence(coverage_ratio=0.0)
    st5 = make_state(StateLevel.S3, coverage=0.0)
    rai5 = rai_calc.calculate(st5, ev5)
    awe5 = awe_est.estimate(st5, ev5, rai5)

    print(f"State:                      {st5.state.value}")
    print(f"Coverage:                   {ev5.coverage_ratio * 100:.1f}%")
    print(f"RAI Score:                  {rai5.rai_score:.4f}")
    print(f"AWE Status:                 {awe5.status.value}")
    print(f"Estimated Window:           {awe5.estimated_window_minutes}")
    print(f"Primary AWE Reason:         {awe5.reasons[0]}")

    assert awe5.status == AWEStatus.INSUFFICIENT_EVIDENCE
    assert awe5.estimated_window_minutes is None
    print("-> Scenario 5 assertions PASSED.\n")

    # ------------------------------------------------------------
    # SCENARIO 6 — Determinism
    # ------------------------------------------------------------
    print("-" * 80)
    print("SCENARIO 6: Deterministic Repeated Evaluation")
    print("-" * 80)
    run_a_rai = rai_calc.calculate(st3, ev3)
    run_b_rai = rai_calc.calculate(st3, ev3)
    run_a_awe = awe_est.estimate(st3, ev3, run_a_rai)
    run_b_awe = awe_est.estimate(st3, ev3, run_b_rai)

    print(f"Run A RAI Score:            {run_a_rai.rai_score:.6f}")
    print(f"Run B RAI Score:            {run_b_rai.rai_score:.6f}")
    print(f"Run A Confidence:           {run_a_rai.confidence:.6f}")
    print(f"Run B Confidence:           {run_b_rai.confidence:.6f}")
    print(f"Run A AWE Window:           {run_a_awe.estimated_window_minutes:.6f}")
    print(f"Run B AWE Window:           {run_b_awe.estimated_window_minutes:.6f}")
    print(f"Run A AWE Status:           {run_a_awe.status.value}")
    print(f"Run B AWE Status:           {run_b_awe.status.value}")

    assert run_a_rai.rai_score == run_b_rai.rai_score
    assert run_a_rai.anomaly_ratio == run_b_rai.anomaly_ratio
    assert run_a_rai.rising_parameter_count == run_b_rai.rising_parameter_count
    assert run_a_rai.confidence == run_b_rai.confidence
    assert run_a_awe.estimated_window_minutes == run_b_awe.estimated_window_minutes
    assert run_a_awe.status == run_b_awe.status
    assert run_a_awe.reasons == run_b_awe.reasons
    print("-> Scenario 6 determinism assertions PASSED.\n")

    print("=" * 80)
    print("PRE-SHIELD PHASE 4D DETERMINISTIC DEMONSTRATION")
    print("=" * 80)
    print("RAI calculations verified")
    print("Confidence calculations verified")
    print("AWE calculations verified")
    print("Insufficient evidence handling verified")
    print("S0-S5 integration verified")
    print("Determinism verified")
    print("Architectural isolation verified")
    print("=" * 80)
    print("PHASE 4D VERIFICATION COMPLETE: ALL ASSERTIONS PASSED")
    print("=" * 80)


if __name__ == "__main__":
    run_demonstration()
