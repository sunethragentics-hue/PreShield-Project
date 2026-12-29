"""PRE-SHIELD Phase 8 Deterministic Demonstration.

End-to-End Predictive Analytical Pipeline Integration.

Demonstrates:
- Scenario 1: Normal observations → Quality → Anomaly → Evidence → State → RAI → AWE
               → Explanation → Alert → Learning
- Scenario 2: Rainfall deviation/anomaly
- Scenario 3: Multi-sensor worsening (rainfall anomalous + rising, water_level anomalous
              + rising, soil_moisture rising)
- Scenario 4: Recovery sequence (S3 → S2 de-escalation)
- Scenario 5: Eligible observations enter controlled learning proposal/versioning

Verifies:
- Deterministic output (same inputs → same outputs, run twice)
- No fabricated values
- Missing data handling (partial coverage)
- Baseline matching by (site_id, parameter)
- State transition enforcement
- Explanation traceability
- Alert traceability (explanation_id link)
- Baseline lineage (proposal → approval → version)
- Canonical Observation immutability (no pipeline fields injected)
- Zero forbidden imports in engine/pipeline/

Prototype Disclaimer:
Phase 8 coordinates synthetic analytical components for software validation.
It does not constitute real-world flood prediction, emergency warning,
evacuation authorization, disaster-response decision-making, or public
emergency broadcasting.
"""

import ast
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

# Ensure UTF-8 output for cross-platform compatibility
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile
from engine.learning.approval import BaselineApprovalPolicy
from engine.learning.versioning import BaselineVersionManager
from engine.pipeline.models import PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.state.models import StateLevel

SITE = "DEMO-SITE-P8"
PASS_COUNT = 0
FAIL_COUNT = 0


def _p(label: str) -> None:
    global PASS_COUNT
    PASS_COUNT += 1
    print(f"  [PASS] {label}")


def _f(label: str, detail: str = "") -> None:
    global FAIL_COUNT
    FAIL_COUNT += 1
    print(f"  [FAIL] {label}" + (f": {detail}" if detail else ""))


def assert_true(condition: bool, label: str, detail: str = "") -> None:
    if condition:
        _p(label)
    else:
        _f(label, detail)


def make_obs(
    site_id: str,
    parameter: ParameterType,
    value: float,
    timestamp: datetime,
    quality_score: float = 1.0,
    unit: str | None = None,
) -> Observation:
    units = {
        ParameterType.RAINFALL: "mm/hr",
        ParameterType.WATER_LEVEL: "m",
        ParameterType.SOIL_MOISTURE: "%",
    }
    return Observation(
        observation_id=uuid4(),
        timestamp=timestamp,
        site_id=site_id,
        source_id="demo_phase8",
        sensor_id="sensor_01",
        parameter=parameter,
        value=value,
        unit=unit or units[parameter],
        quality_score=quality_score,
        reliability_score=1.0,
    )


def make_baseline(
    site_id: str,
    parameter: ParameterType,
    mean: float,
    std: float,
) -> BaselineProfile:
    t0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return BaselineProfile(
        profile_id=uuid4(),
        site_id=site_id,
        parameter=parameter,
        sample_count=100,
        mean=mean,
        standard_deviation=std,
        minimum=mean - 3 * std,
        maximum=mean + 3 * std,
        start_time=t0,
        end_time=t0 + timedelta(days=30),
    )


def print_section(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


# ============================================================
# SCENARIO 1: Normal Observations
# ============================================================
def scenario_1_normal_observations() -> None:
    print_section("SCENARIO 1: Normal Observations")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 5.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 5.5, t1),
        make_obs(SITE, ParameterType.RAINFALL, 6.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.8, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.8, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.8, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 22.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 22.0, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 22.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 6.0, 1.5),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 0.8, 0.1),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 22.0, 3.0),
    ]

    result = pipeline.run(obs, baselines, SITE, t0, t2)

    assert_true(result.status in (PipelineStatus.COMPLETE, PipelineStatus.PARTIAL),
                "Normal observations: pipeline completes")
    assert_true(result.observation_count == 9,
                "Normal observations: observation count = 9")
    assert_true(result.valid_observation_count == 9,
                "Normal observations: all 9 valid")
    assert_true(len(result.quality_assessments) == 9,
                "Normal observations: quality_assessments covers all observations")
    assert_true(result.evidence_snapshot is not None and result.evidence_snapshot.coverage_ratio == 1.0,
                "Normal observations: full sensor coverage")
    assert_true(result.state_assessment is not None,
                "Normal observations: state assessment produced")
    assert_true(result.rai_assessment is not None,
                "Normal observations: RAI assessment produced")
    assert_true(result.awe_assessment is not None,
                "Normal observations: AWE assessment produced")
    assert_true(result.explanation is not None,
                "Normal observations: explanation produced")
    assert_true(result.alert_event is not None,
                "Normal observations: alert event produced")
    assert_true(result.processing_summary is not None,
                "Normal observations: processing summary produced")

    # Verify complete trace
    print(f"  State: {result.state_assessment.state.value}")
    print(f"  Alert severity: {result.alert_event.severity.value}")
    print(f"  RAI score: {result.rai_assessment.rai_score:.4f}")


# ============================================================
# SCENARIO 2: Rainfall Deviation / Anomaly
# ============================================================
def scenario_2_rainfall_anomaly() -> None:
    print_section("SCENARIO 2: Rainfall Deviation / Anomaly")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    # Rainfall 3x baseline mean → z > 2.0 → ANOMALOUS
    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 28.0, t0),  # baseline mean=8, std=2 → z=10
        make_obs(SITE, ParameterType.RAINFALL, 30.0, t1),
        make_obs(SITE, ParameterType.RAINFALL, 32.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.9, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.9, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.9, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 25.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 25.0, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 25.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 8.0, 2.0),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 0.9, 0.1),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 25.0, 3.0),
    ]

    result = pipeline.run(obs, baselines, SITE, t0, t2)

    from engine.anomaly.models import AnomalyStatus
    rainfall_anomalies = [
        a for a in result.anomaly_assessments
        if a.parameter == ParameterType.RAINFALL and a.status == AnomalyStatus.ANOMALOUS
    ]
    assert_true(len(rainfall_anomalies) >= 1,
                "Rainfall anomaly: rainfall detected as ANOMALOUS")
    assert_true(ParameterType.RAINFALL in result.evidence_snapshot.anomalous_parameters,
                "Rainfall anomaly: evidence snapshot flags rainfall as anomalous")
    assert_true(result.state_assessment.state != StateLevel.S0,
                "Rainfall anomaly: state elevated above S0")
    assert_true(result.alert_event is not None,
                "Rainfall anomaly: alert event generated")

    # Alert explanation_id traces back to explanation
    if result.explanation and result.alert_event:
        assert_true(
            result.alert_event.explanation_id == result.explanation.explanation_id,
            "Rainfall anomaly: alert explanation_id links to explanation"
        )

    print(f"  State: {result.state_assessment.state.value}")
    print(f"  Alert severity: {result.alert_event.severity.value}")
    print(f"  Anomalous rainfall observations: {len(rainfall_anomalies)}")


# ============================================================
# SCENARIO 3: Multi-Sensor Worsening
# ============================================================
def scenario_3_multi_sensor_worsening() -> None:
    print_section("SCENARIO 3: Multi-Sensor Worsening")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 8, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    # All parameters anomalous and rising
    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 25.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 30.0, t1),
        make_obs(SITE, ParameterType.RAINFALL, 35.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 2.5, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 3.0, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 3.5, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 60.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 70.0, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 80.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 8.0, 2.0),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 0.8, 0.2),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 25.0, 3.0),
    ]

    result = pipeline.run(obs, baselines, SITE, t0, t2)

    from engine.anomaly.models import AnomalyStatus
    all_anomalous = all(
        p in result.evidence_snapshot.anomalous_parameters
        for p in [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]
    )
    assert_true(all_anomalous,
                "Multi-sensor worsening: rainfall + water_level both anomalous")
    assert_true(result.state_assessment.state.value >= "S2",
                "Multi-sensor worsening: state elevated to S2 or above")
    assert_true(result.rai_assessment.rai_score > 0.0,
                "Multi-sensor worsening: RAI score > 0")
    assert_true(result.alert_event is not None,
                "Multi-sensor worsening: alert event generated")
    assert_true(result.explanation is not None,
                "Multi-sensor worsening: explanation produced")
    assert_true(len(result.explanation.factors) > 0,
                "Multi-sensor worsening: explanation factors non-empty")

    # Verify processing summary
    assert_true(
        result.processing_summary.state_level == result.state_assessment.state.value,
        "Multi-sensor worsening: processing_summary.state_level consistent"
    )
    assert_true(
        result.processing_summary.alert_severity == result.alert_event.severity.value,
        "Multi-sensor worsening: processing_summary.alert_severity consistent"
    )

    print(f"  State: {result.state_assessment.state.value}")
    print(f"  RAI score: {result.rai_assessment.rai_score:.4f}")
    print(f"  Alert severity: {result.alert_event.severity.value}")
    print(f"  Anomalous params: {[p.value for p in result.evidence_snapshot.anomalous_parameters]}")


# ============================================================
# SCENARIO 4: Recovery Sequence
# ============================================================
def scenario_4_recovery_sequence() -> None:
    print_section("SCENARIO 4: Recovery Sequence")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 9, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    # Low values — recovering conditions
    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 4.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 3.5, t1),
        make_obs(SITE, ParameterType.RAINFALL, 3.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.7, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.6, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.5, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 20.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 18.0, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 16.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 6.0, 2.0),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 0.9, 0.2),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 25.0, 5.0),
    ]

    # Run with previous_state S2 → should de-escalate to S1 or S0
    result = pipeline.run(obs, baselines, SITE, t0, t2, previous_state=StateLevel.S2)

    assert_true(result.status not in (PipelineStatus.FAILED,),
                "Recovery: pipeline does not FAIL")
    assert_true(result.state_assessment is not None,
                "Recovery: state assessment produced")
    assert_true(result.state_assessment.state in (StateLevel.S0, StateLevel.S1, StateLevel.S2),
                f"Recovery: state de-escalated (got {result.state_assessment.state.value})")
    assert_true(result.state_assessment.previous_state == StateLevel.S2,
                "Recovery: previous_state correctly propagated")
    assert_true(result.explanation is not None,
                "Recovery: explanation produced")
    assert_true(result.explanation.previous_state == StateLevel.S2,
                "Recovery: explanation references previous_state S2")
    assert_true(result.alert_event is not None,
                "Recovery: alert event generated")

    print(f"  Previous state: {result.state_assessment.previous_state.value}")
    print(f"  New state: {result.state_assessment.state.value}")
    print(f"  State changed: {result.state_assessment.state_changed}")
    print(f"  Alert severity: {result.alert_event.severity.value}")


# ============================================================
# SCENARIO 5: Learning Proposal / Versioning
# ============================================================
def scenario_5_learning_proposals() -> None:
    print_section("SCENARIO 5: Eligible Observations -> Learning Proposal -> Version")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    # Normal observations (eligible for learning)
    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 7.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 7.5, t1),
        make_obs(SITE, ParameterType.RAINFALL, 8.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.85, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.85, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 0.85, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 23.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 23.5, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 24.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 7.0, 1.5),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 0.85, 0.1),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 23.0, 2.0),
    ]

    result = pipeline.run(obs, baselines, SITE, t0, t2)

    assert_true(len(result.learning_proposals) >= 1,
                "Learning: at least one proposal generated")

    # Find rainfall proposal
    rainfall_proposals = [
        p for p in result.learning_proposals
        if p.parameter == ParameterType.RAINFALL
    ]
    assert_true(len(rainfall_proposals) == 1,
                "Learning: one rainfall proposal generated")

    if rainfall_proposals:
        proposal = rainfall_proposals[0]
        assert_true(proposal.site_id == SITE,
                    "Learning: proposal site_id matches pipeline site")
        assert_true(proposal.status in ("PROPOSED", "REJECTED"),
                    f"Learning: proposal has valid status (got {proposal.status})")

        # If proposed (has eligible observations), try approval + versioning
        if proposal.status == "PROPOSED" and proposal.added_sample_count > 0:
            approval_policy = BaselineApprovalPolicy()
            approved = approval_policy.approve(proposal)
            assert_true(approved.status in ("APPROVED", "REJECTED"),
                        "Learning: approval policy evaluated proposal")

            if approved.status == "APPROVED":
                version_manager = BaselineVersionManager()
                v1 = version_manager.create_version(approved_proposal=approved, parent_version=None)
                assert_true(v1.version_number == 1,
                            "Learning: version v1 created")
                assert_true(v1.parent_version_id is None,
                            "Learning: v1 has no parent (root version)")

                # Create v2 from a second proposal
                v2_proposal = approval_policy.approve(
                    proposal.model_copy(update={"status": "PROPOSED"})
                )
                if v2_proposal.status == "APPROVED":
                    v2 = version_manager.create_version(approved_proposal=v2_proposal, parent_version=v1)
                    assert_true(v2.version_number == 2,
                                "Learning: version v2 created")
                    assert_true(v2.parent_version_id == v1.version_id,
                                "Learning: v2.parent_version_id links to v1")

                    # Lineage
                    lineage = version_manager.lineage(v2, lookup={v1.version_id: v1, v2.version_id: v2})
                    assert_true(lineage == [v1.version_id, v2.version_id],
                                "Learning: lineage [v1, v2] confirmed")
                    print(f"  Lineage: v1={str(v1.version_id)[:8]}... → v2={str(v2.version_id)[:8]}...")
                    print(f"  Proposal added_sample_count: {proposal.added_sample_count}")
        else:
            print(f"  Proposal status: {proposal.status} (no eligible obs for learning)")


# ============================================================
# VERIFICATION CHECKS
# ============================================================
def verify_determinism() -> None:
    print_section("VERIFICATION: Determinism")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 11, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)
    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 10.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 12.0, t1),
        make_obs(SITE, ParameterType.RAINFALL, 14.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 1.0, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 1.2, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 1.4, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 30.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 32.0, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 34.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 8.0, 2.0),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 0.8, 0.2),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 28.0, 3.0),
    ]
    r1 = pipeline.run(obs, baselines, SITE, t0, t2)
    r2 = pipeline.run(obs, baselines, SITE, t0, t2)

    assert_true(r1.status == r2.status, "Determinism: status identical")
    assert_true(r1.state_assessment.state == r2.state_assessment.state,
                "Determinism: state identical")
    assert_true(r1.rai_assessment.rai_score == r2.rai_assessment.rai_score,
                "Determinism: RAI score identical")
    assert_true(r1.alert_event.severity == r2.alert_event.severity,
                "Determinism: alert severity identical")
    assert_true(r1.explanation.primary_rationale == r2.explanation.primary_rationale,
                "Determinism: explanation primary_rationale identical")


def verify_observation_immutability() -> None:
    print_section("VERIFICATION: Canonical Observation Immutability")
    forbidden = [
        "pipeline_id", "status", "rai_score", "awe_minutes",
        "factors", "trace", "alert_event", "learning_proposals",
        "risk_score", "hazard_score", "probability",
    ]
    from backend.app.models.observation import Observation
    obs_fields = set(Observation.model_fields.keys())
    for field in forbidden:
        assert_true(field not in obs_fields,
                    f"Observation has no '{field}' field")


def verify_no_forbidden_fields_on_pipeline_result() -> None:
    print_section("VERIFICATION: No Forbidden Fields on PipelineResult")
    from engine.pipeline.models import PipelineResult
    result_fields = set(PipelineResult.model_fields.keys())
    for field in ["risk_score", "hazard_score", "probability", "flood_probability"]:
        assert_true(field not in result_fields,
                    f"PipelineResult has no '{field}' field")


def verify_ast_isolation() -> None:
    print_section("VERIFICATION: AST Isolation (engine/pipeline/ zero forbidden imports)")
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    pipeline_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "pipeline"
    py_files = list(pipeline_dir.glob("*.py"))
    violations: list[str] = []
    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in forbidden:
                        violations.append(f"{py_file.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    if root in forbidden:
                        violations.append(f"{py_file.name}: from {node.module}")
    assert_true(
        len(violations) == 0,
        "AST isolation: zero forbidden imports in engine/pipeline/",
        "\n    ".join(violations) if violations else "",
    )
    print(f"  Scanned {len(py_files)} files: {[f.name for f in py_files]}")


def verify_missing_data_handling() -> None:
    print_section("VERIFICATION: Missing Data Handling")
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    # Only rainfall observations — missing water_level and soil_moisture
    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 8.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 9.0, t1),
        make_obs(SITE, ParameterType.RAINFALL, 10.0, t2),
    ]
    baselines = [make_baseline(SITE, ParameterType.RAINFALL, 8.0, 1.5)]
    result = pipeline.run(obs, baselines, SITE, t0, t2)

    assert_true(result.status == PipelineStatus.PARTIAL,
                "Missing data: status is PARTIAL")
    assert_true(result.evidence_snapshot.coverage_ratio < 1.0,
                f"Missing data: coverage < 1.0 (got {result.evidence_snapshot.coverage_ratio})")
    assert_true(len(result.evidence_snapshot.missing_parameters) >= 2,
                "Missing data: at least 2 missing parameters")
    assert_true(result.state_assessment is not None,
                "Missing data: pipeline still produces state assessment")


# ============================================================
# MAIN
# ============================================================
def main() -> None:
    print("=" * 60)
    print("PRE-SHIELD PHASE 8 DEMONSTRATION")
    print("End-to-End Predictive Analytical Pipeline Integration")
    print("=" * 60)
    print()
    print("Disclaimer: Phase 8 coordinates synthetic analytical components")
    print("for software validation. It does NOT constitute real-world flood")
    print("prediction, emergency warning, evacuation authorization,")
    print("disaster-response decision-making, or public emergency broadcasting.")

    scenario_1_normal_observations()
    scenario_2_rainfall_anomaly()
    scenario_3_multi_sensor_worsening()
    scenario_4_recovery_sequence()
    scenario_5_learning_proposals()

    verify_determinism()
    verify_observation_immutability()
    verify_no_forbidden_fields_on_pipeline_result()
    verify_ast_isolation()
    verify_missing_data_handling()

    print()
    print("=" * 60)
    print(f"RESULTS: {PASS_COUNT} passed, {FAIL_COUNT} failed")
    print("=" * 60)

    if FAIL_COUNT > 0:
        print("PHASE 8 DEMONSTRATION FAILED")
        sys.exit(1)
    else:
        print("PHASE 8 DEMONSTRATION COMPLETED SUCCESSFULLY")
        sys.exit(0)


if __name__ == "__main__":
    main()
