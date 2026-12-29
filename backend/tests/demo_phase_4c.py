"""PRE-SHIELD Phase 4C: State Transition & Decision Foundation Demonstration.

Demonstrates deterministic, single-step hazard state progression:
1. Escalation: S0 -> S1 -> S2 -> S3 -> S4 -> S5
2. Recovery:   S5 -> S4 -> S3 -> S2 -> S1 -> S0
3. Rejection:  Demonstrates that illegal jumps (e.g., S0 -> S2) are strictly blocked.

Prototype Disclaimer:
These classifications and states are synthetic prototype state-machine models for
software validation. They do NOT represent real-world flood alerts or emergency orders.
"""

from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.app.models.observation import ParameterType
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.engine import StateEngine
from engine.state.history import StateHistory
from engine.state.models import StateAssessment, StateLevel
from engine.state.transitions import StateTransitionError


def make_feat(
    param: ParameterType,
    trend: TrendDirection = TrendDirection.STABLE,
    rate_of_change: float = 0.0,
    anomaly_count: int = 0,
    sample_count: int = 5,
) -> TemporalFeature:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    return TemporalFeature(
        site_id="SITE_DEMO_4C",
        parameter=param,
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


def make_snap(
    rainfall: TemporalFeature | None = None,
    water_level: TemporalFeature | None = None,
    soil_moisture: TemporalFeature | None = None,
    anomalous_parameters: list[ParameterType] | None = None,
    anomaly_count: int = 0,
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

    return EvidenceSnapshot(
        site_id="SITE_DEMO_4C",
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


def get_step_snapshot(target: StateLevel) -> EvidenceSnapshot:
    """Construct synthetic telemetry evidence calibrated to evaluate to the given state."""
    if target == StateLevel.S0:
        return make_snap(
            rainfall=make_feat(ParameterType.RAINFALL, TrendDirection.STABLE),
            water_level=make_feat(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
            soil_moisture=make_feat(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
            anomaly_count=0,
            anomalous_parameters=[],
        )
    elif target == StateLevel.S1:
        return make_snap(
            rainfall=make_feat(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=1),
            water_level=make_feat(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
            soil_moisture=make_feat(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
            anomaly_count=1,
            anomalous_parameters=[ParameterType.RAINFALL],
        )
    elif target == StateLevel.S2:
        return make_snap(
            rainfall=make_feat(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.03, anomaly_count=1),
            water_level=make_feat(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.003, anomaly_count=1),
            soil_moisture=make_feat(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
            anomaly_count=2,
            anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        )
    elif target == StateLevel.S3:
        return make_snap(
            rainfall=make_feat(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.05, anomaly_count=1),
            water_level=make_feat(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.005, anomaly_count=1),
            soil_moisture=make_feat(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=0),
            anomaly_count=2,
            anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        )
    elif target == StateLevel.S4:
        return make_snap(
            rainfall=make_feat(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.12, anomaly_count=3),
            water_level=make_feat(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=3),
            soil_moisture=make_feat(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, rate_of_change=0.00, anomaly_count=2),
            anomaly_count=8,
            anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
        )
    elif target == StateLevel.S5:
        return make_snap(
            rainfall=make_feat(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.20, anomaly_count=4),
            water_level=make_feat(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.03, anomaly_count=4),
            soil_moisture=make_feat(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, rate_of_change=0.08, anomaly_count=4),
            anomaly_count=12,
            anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
        )
    raise ValueError(f"Unknown target state: {target}")


def run_demonstration() -> None:
    print("=" * 80)
    print("PRE-SHIELD Phase 4C: State Transition & Decision Foundation Demonstration")
    print("=" * 80)
    print("Prototype Disclaimer:")
    print("  These states are synthetic state-machine models for software validation.")
    print("  They do NOT represent real-world flood alerts or emergency orders.\n")

    engine = StateEngine()
    history = StateHistory()
    site_id = "SITE_DEMO_4C"

    # --- Phase A: Initial Baseline State Evaluation ---
    print("-" * 80)
    print("PHASE A: INITIAL STATE EVALUATION")
    print("-" * 80)
    snap0 = get_step_snapshot(StateLevel.S0)
    assessment0 = engine.evaluate(snap0, previous_state=None)
    history.append(assessment0)
    print(f"Step 0: Initial State -> {assessment0.state.value}")
    print(f"  Previous State:     {assessment0.previous_state}")
    print(f"  State Changed:      {assessment0.state_changed}")
    print(f"  Evidence Coverage:  {assessment0.evidence_coverage * 100:.1f}%")
    print(f"  Anomaly Count:      {assessment0.anomaly_count}")
    print(f"  Rationale:          {assessment0.supporting_reasons[0]}")
    assert assessment0.state == StateLevel.S0
    assert assessment0.previous_state is None
    assert assessment0.state_changed is True

    # --- Phase B: Controlled Escalation Sequence (S0 -> S1 -> S2 -> S3 -> S4 -> S5) ---
    print("\n" + "-" * 80)
    print("PHASE B: CONTROLLED ESCALATION SEQUENCE (S0 -> S1 -> S2 -> S3 -> S4 -> S5)")
    print("-" * 80)

    escalation_targets = [
        StateLevel.S1,
        StateLevel.S2,
        StateLevel.S3,
        StateLevel.S4,
        StateLevel.S5,
    ]

    for step_num, target in enumerate(escalation_targets, start=1):
        prev = history.latest(site_id).state
        snap = get_step_snapshot(target)
        assessment = engine.evaluate(snap, previous_state=prev)
        history.append(assessment)

        print(f"Step {step_num}: Escalation {prev.value} -> {assessment.state.value}")
        print(f"  Previous:           {assessment.previous_state.value}")
        print(f"  State Changed:      {assessment.state_changed}")
        print(f"  Evidence Coverage:  {assessment.evidence_coverage * 100:.1f}%")
        print(f"  Anomaly Count:      {assessment.anomaly_count}")
        print(f"  Anomalous Channels: {[p.value for p in assessment.anomalous_parameters]}")
        print(f"  Primary Rationale:  {assessment.supporting_reasons[0]}")
        print()

        assert assessment.state == target
        assert assessment.previous_state == prev
        assert assessment.state_changed is True

    # --- Phase C: Transition Graph Enforcement (Illegal Jump Rejection) ---
    print("-" * 80)
    print("PHASE C: TRANSITION GRAPH ENFORCEMENT (ILLEGAL JUMP BLOCKED)")
    print("-" * 80)
    print("Attempting disallowed multi-step jump from S5 to S2...")
    snap_illegal = get_step_snapshot(StateLevel.S2)
    current_state = history.latest(site_id).state
    try:
        engine.evaluate(snap_illegal, previous_state=current_state)
        print("ERROR: Transition unexpectedly succeeded!")
        sys.exit(1)
    except StateTransitionError as exc:
        print(f"SUCCESS: Illegal jump successfully rejected by StateTransitionValidator!")
        print(f"  Error Message: {exc}")

    # --- Phase D: Controlled De-escalation / Recovery Sequence (S5 -> S4 -> S3 -> S2 -> S1 -> S0) ---
    print("\n" + "-" * 80)
    print("PHASE D: CONTROLLED RECOVERY SEQUENCE (S5 -> S4 -> S3 -> S2 -> S1 -> S0)")
    print("-" * 80)

    recovery_targets = [
        StateLevel.S4,
        StateLevel.S3,
        StateLevel.S2,
        StateLevel.S1,
        StateLevel.S0,
    ]

    for step_num, target in enumerate(recovery_targets, start=6):
        prev = history.latest(site_id).state
        snap = get_step_snapshot(target)
        assessment = engine.evaluate(snap, previous_state=prev)
        history.append(assessment)

        print(f"Step {step_num}: Recovery {prev.value} -> {assessment.state.value}")
        print(f"  Previous:           {assessment.previous_state.value}")
        print(f"  State Changed:      {assessment.state_changed}")
        print(f"  Evidence Coverage:  {assessment.evidence_coverage * 100:.1f}%")
        print(f"  Anomaly Count:      {assessment.anomaly_count}")
        print(f"  Primary Rationale:  {assessment.supporting_reasons[0]}")
        print()

        assert assessment.state == target
        assert assessment.previous_state == prev
        assert assessment.state_changed is True

    # --- Phase E: State History Verification ---
    print("-" * 80)
    print("PHASE E: STATE HISTORY VERIFICATION")
    print("-" * 80)
    all_records = history.get(site_id)
    print(f"Total Assessments Recorded in StateHistory: {len(all_records)}")
    transition_path = " -> ".join(a.state.value for a in all_records)
    print(f"Complete State Trajectory: {transition_path}")

    expected_path = "S0 -> S1 -> S2 -> S3 -> S4 -> S5 -> S4 -> S3 -> S2 -> S1 -> S0"
    assert transition_path == expected_path
    print("Trajectory matches exact expected escalation and recovery cycle!")

    print("\n" + "=" * 80)
    print("PHASE 4C VERIFICATION COMPLETE: ALL ASSERTIONS PASSED")
    print("=" * 80)


if __name__ == "__main__":
    run_demonstration()
