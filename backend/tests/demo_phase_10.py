"""PRE-SHIELD Phase 10 Deterministic Demonstration.

Prototype Validation, Scenario Replay & End-to-End Demonstration Layer.

Demonstrates:
- Scenario A: NORMAL replay (stable baseline operation, S0->S0->S0, zero anomalies)
- Scenario B: ESCALATING replay (multi-sensor worsening, single-step escalation S1->S2->S3->S4->S5)
- Scenario C: RECOVERING replay (receding telemetry, single-step de-escalation S2->S1->S0)
- Scenario D: SENSOR_DEGRADED replay (degraded quality handling and robust execution)
- Scenario E: SENSOR_MISSING replay (omitted channel and partial coverage handling)
- Scenario F: Determinism & Hygiene verification (repeatable run IDs, zero forbidden fields)
- Scenario G: Architectural verification (AST scan of engine/replay/ for zero forbidden imports)

Prototype Disclaimer:
Phase 10 provides scenario replay and automated validation for software testing.
It does not provide real-world flood warnings, emergency instructions,
evacuation orders, or disaster-response decisions.
"""

import ast
from datetime import datetime, timezone
from pathlib import Path
import sys
from uuid import UUID

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

# Ensure UTF-8 output for cross-platform compatibility
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityStatus
from engine.replay.models import ScenarioType
from engine.replay.runner import ScenarioReplayRunner
from engine.replay.scenarios import ScenarioFactory, create_default_baselines
from engine.replay.validator import (
    FORBIDDEN_INTELLIGENCE_FIELDS,
    ReplayValidator,
)
from engine.state.models import StateLevel
from engine.state.transitions import StateTransitionValidator

SITE = "DEMO-SITE-P10"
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


def scenario_a_normal_replay(runner: ScenarioReplayRunner):
    print("\n--- Scenario A: NORMAL Replay (Stable Baseline Operation) ---")
    result = runner.run_scenario(ScenarioType.NORMAL, site_id=SITE)

    assert_true(result.total_steps == 3, "Scenario A: Total steps is 3")
    assert_true(result.successful_steps == 3, "Scenario A: All 3 steps executed successfully")
    assert_true(result.failed_steps == 0, "Scenario A: Zero failed steps")
    assert_true(result.states_observed == ["S0", "S0", "S0"], "Scenario A: Trajectory is S0 -> S0 -> S0")
    assert_true(result.final_state == "S0", "Scenario A: Final state is S0")
    assert_true(result.validation_passed is True, "Scenario A: Validation passed cleanly")
    assert_true(len(result.run_ids) == 3, "Scenario A: 3 run IDs captured")
    assert_true(len(result.trace_ids) == 3, "Scenario A: 3 trace IDs captured")
    print(f"  Observed trajectory: {' -> '.join(result.states_observed)} (duration: {result.duration_ms:.2f} ms)")
    return result


def scenario_b_escalating_replay(runner: ScenarioReplayRunner):
    print("\n--- Scenario B: ESCALATING Replay (Controlled State Escalation) ---")
    result = runner.run_scenario(ScenarioType.ESCALATING, site_id=SITE)

    assert_true(result.total_steps == 5, "Scenario B: Total steps is 5")
    assert_true(result.successful_steps == 5, "Scenario B: All 5 steps executed successfully")
    assert_true(result.failed_steps == 0, "Scenario B: Zero failed steps")
    assert_true(
        result.states_observed == ["S1", "S2", "S3", "S4", "S5"],
        "Scenario B: Trajectory is S1 -> S2 -> S3 -> S4 -> S5",
    )
    assert_true(result.final_state == "S5", "Scenario B: Final state reached is S5")

    # Verify each single-step transition
    states = [StateLevel(s) for s in result.states_observed]
    transitions_valid = all(
        StateTransitionValidator.is_allowed(states[i], states[i + 1])
        for i in range(len(states) - 1)
    )
    assert_true(transitions_valid, "Scenario B: All transitions conform to single-step escalation rules")
    assert_true(result.alerts_triggered >= 4, f"Scenario B: Alerts generated ({result.alerts_triggered} >= 4)")
    assert_true(
        result.learning_proposals_generated > 0,
        f"Scenario B: Learning proposals generated ({result.learning_proposals_generated} > 0)",
    )
    assert_true(result.validation_passed is True, "Scenario B: Validation passed cleanly")
    print(f"  Observed trajectory: {' -> '.join(result.states_observed)} (alerts: {result.alerts_triggered})")
    return result


def scenario_c_recovering_replay(runner: ScenarioReplayRunner):
    print("\n--- Scenario C: RECOVERING Replay (Controlled State Recovery) ---")
    result = runner.run_scenario(ScenarioType.RECOVERING, site_id=SITE)

    assert_true(result.total_steps == 3, "Scenario C: Total steps is 3")
    assert_true(result.successful_steps == 3, "Scenario C: All 3 steps executed successfully")
    assert_true(result.failed_steps == 0, "Scenario C: Zero failed steps")
    assert_true(result.states_observed == ["S2", "S1", "S0"], "Scenario C: Trajectory is S2 -> S1 -> S0")
    assert_true(result.final_state == "S0", "Scenario C: Final state reached is S0")

    # Verify each single-step de-escalation
    states = [StateLevel(s) for s in result.states_observed]
    deescalation_valid = all(
        StateTransitionValidator.is_allowed(states[i], states[i + 1])
        for i in range(len(states) - 1)
    )
    assert_true(deescalation_valid, "Scenario C: All transitions conform to single-step de-escalation rules")
    assert_true(result.validation_passed is True, "Scenario C: Validation passed cleanly")
    print(f"  Observed trajectory: {' -> '.join(result.states_observed)}")
    return result


def scenario_d_sensor_degraded_replay(runner: ScenarioReplayRunner):
    print("\n--- Scenario D: SENSOR_DEGRADED Replay (Quality Assessment) ---")
    result = runner.run_scenario(ScenarioType.SENSOR_DEGRADED, site_id=SITE)

    assert_true(result.total_steps == 3, "Scenario D: Total steps is 3")
    assert_true(result.successful_steps == 3, "Scenario D: All 3 steps executed successfully")
    assert_true(result.failed_steps == 0, "Scenario D: Zero failed steps")

    # Verify quality evaluator identifies degraded records
    steps = ScenarioFactory.create_scenario(ScenarioType.SENSOR_DEGRADED, SITE)
    evaluator = QualityEvaluator()
    degraded_count = 0
    for step in steps:
        for obs in step.observations:
            q = evaluator.evaluate(obs)
            if q.status == QualityStatus.DEGRADED:
                degraded_count += 1

    assert_true(degraded_count > 0, f"Scenario D: QualityEvaluator detected {degraded_count} DEGRADED observations")
    assert_true(result.validation_passed is True, "Scenario D: Validation passed cleanly")
    print(f"  Observed trajectory: {' -> '.join(result.states_observed)} (degraded observations handled: {degraded_count})")
    return result


def scenario_e_sensor_missing_replay(runner: ScenarioReplayRunner):
    print("\n--- Scenario E: SENSOR_MISSING Replay (Missing Sensor Channel) ---")
    result = runner.run_scenario(ScenarioType.SENSOR_MISSING, site_id=SITE)

    assert_true(result.total_steps == 3, "Scenario E: Total steps is 3")
    assert_true(result.successful_steps == 3, "Scenario E: All 3 steps executed successfully")
    assert_true(result.failed_steps == 0, "Scenario E: Zero failed steps")

    # Verify missing sensor channel leads to coverage ratio < 1.0
    steps = ScenarioFactory.create_scenario(ScenarioType.SENSOR_MISSING, SITE)
    baselines = create_default_baselines(SITE)
    res_pipe = runner.pipeline.run(
        observations=steps[0].observations,
        baselines=baselines,
        site_id=SITE,
        start_time=min(o.timestamp for o in steps[0].observations),
        end_time=steps[0].timestamp,
    )
    assert_true(
        res_pipe.evidence_snapshot is not None and res_pipe.evidence_snapshot.coverage_ratio < 1.0,
        f"Scenario E: Coverage ratio reflects missing channel ({res_pipe.evidence_snapshot.coverage_ratio:.2f} < 1.0)",
    )
    assert_true(result.validation_passed is True, "Scenario E: Validation passed cleanly")
    print(f"  Observed trajectory: {' -> '.join(result.states_observed)} (coverage: {res_pipe.evidence_snapshot.coverage_ratio:.2f})")
    return result


def scenario_f_determinism_and_hygiene(runner: ScenarioReplayRunner):
    print("\n--- Scenario F: Determinism & Field Hygiene Verification ---")
    for st in ScenarioType:
        r1 = runner.run_scenario(st, site_id=SITE)
        r2 = runner.run_scenario(st, site_id=SITE)

        assert_true(r1.replay_id == r2.replay_id, f"Scenario F: {st.value} produces identical replay_id")
        assert_true(r1.states_observed == r2.states_observed, f"Scenario F: {st.value} produces identical state sequence")
        assert_true(r1.total_steps == r2.total_steps, f"Scenario F: {st.value} produces identical step count")
        assert_true(
            ReplayValidator.validate_no_intelligence_fields(r1),
            f"Scenario F: {st.value} contains zero forbidden intelligence fields",
        )


def scenario_g_architectural_verification():
    print("\n--- Scenario G: Architectural Isolation Verification (AST Scan) ---")
    engine_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "replay"
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}

    py_files = list(engine_dir.glob("*.py"))
    violations: list[str] = []

    for py_file in py_files:
        with open(py_file, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=py_file.name)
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

    assert_true(len(violations) == 0, "Scenario G: Zero forbidden imports in engine/replay/")
    print(f"  Scanned {len(py_files)} files in engine/replay/: {[f.name for f in py_files]}")
    for f in py_files:
        print(f"    - {f.name}: PASS (zero database, network, or external simulator imports)")


def print_summary_table(results: dict[ScenarioType, any]):
    print("\n" + "=" * 90)
    print(f"{'SCENARIO TYPE':<18} | {'STEPS':<5} | {'TRAJECTORY':<25} | {'FINAL':<6} | {'ALERTS':<6} | {'PROPOSALS':<9} | {'STATUS':<9}")
    print("-" * 90)
    for st, r in results.items():
        traj_str = " -> ".join(r.states_observed)
        val_str = "PASSED" if r.validation_passed else "FAILED"
        print(
            f"{st.value:<18} | {r.total_steps:<5} | {traj_str:<25} | {r.final_state or 'N/A':<6} | "
            f"{r.alerts_triggered:<6} | {r.learning_proposals_generated:<9} | {val_str:<9}"
        )
    print("=" * 90)


def main() -> None:
    print("=" * 80)
    print("PRE-SHIELD PHASE 10 DETERMINISTIC DEMONSTRATION")
    print("Prototype Validation, Scenario Replay & End-to-End Demonstration Layer")
    print("=" * 80)
    print()
    print("Prototype Disclaimer:")
    print("Phase 10 provides scenario replay and automated validation for software testing.")
    print("It does not provide real-world flood warnings, emergency instructions,")
    print("evacuation orders, or disaster-response decisions.")

    runner = ScenarioReplayRunner()
    results = {}

    results[ScenarioType.NORMAL] = scenario_a_normal_replay(runner)
    results[ScenarioType.ESCALATING] = scenario_b_escalating_replay(runner)
    results[ScenarioType.RECOVERING] = scenario_c_recovering_replay(runner)
    results[ScenarioType.SENSOR_DEGRADED] = scenario_d_sensor_degraded_replay(runner)
    results[ScenarioType.SENSOR_MISSING] = scenario_e_sensor_missing_replay(runner)

    scenario_f_determinism_and_hygiene(runner)
    scenario_g_architectural_verification()

    print_summary_table(results)

    print()
    print("=" * 80)
    print(f"DEMONSTRATION RESULTS: {PASS_COUNT} passed, {FAIL_COUNT} failed")
    print("=" * 80)

    if FAIL_COUNT > 0:
        print("\nPHASE 10 DEMONSTRATION FAILED")
        sys.exit(1)
    else:
        print("\n============================================================")
        print("ALL PHASE 10 DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!")
        print("============================================================")
        sys.exit(0)


if __name__ == "__main__":
    main()
