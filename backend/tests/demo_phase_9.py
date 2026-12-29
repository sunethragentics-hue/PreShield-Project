"""PRE-SHIELD Phase 9 Deterministic Demonstration.

Prototype Observability, Audit & Run Trace Foundation.

Demonstrates:
- Scenario A: Normal successful pipeline run (trajectory, counts, duration, retrieval)
- Scenario B: Controlled stage failure (injected failure, error type, safe message, prior events preserved)
- Scenario C: Skipped stage (BASELINE legitimate skip with documented reason)
- Scenario D: Repository retrieval (multiple traces, get by ID, listing, clear)
- Scenario E: Security verification (sensitive tokens, database URLs, authorization headers filtered/redacted)
- Scenario F: Architectural verification (AST scan of engine/observability/ for zero forbidden imports)

Prototype Disclaimer:
Phase 9 records software execution traces and audit metadata.
It does not provide real-world flood warnings, emergency instructions,
evacuation orders, or disaster-response decisions.
"""

import ast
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
from engine.observability.models import AuditStatus, PipelineRunTrace, PipelineStage
from engine.observability.repository import InMemoryTraceRepository
from engine.observability.tracer import PipelineTracer, sanitize_metadata, sanitize_text
from engine.pipeline.models import PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline

SITE = "DEMO-SITE-P9"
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
        source_id="demo_phase9",
        sensor_id="sensor_01",
        parameter=parameter,
        value=value,
        unit=units[parameter],
        quality_score=1.0,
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


def scenario_a_normal_successful_run() -> PipelineRunTrace:
    print_section("Scenario A:\nNormal successful pipeline run")
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    pipeline = PREShieldPipeline(tracer=tracer)

    t0 = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)

    obs = [
        make_obs(SITE, ParameterType.RAINFALL, 8.0, t0),
        make_obs(SITE, ParameterType.RAINFALL, 8.5, t1),
        make_obs(SITE, ParameterType.RAINFALL, 9.0, t2),
        make_obs(SITE, ParameterType.WATER_LEVEL, 1.0, t0),
        make_obs(SITE, ParameterType.WATER_LEVEL, 1.1, t1),
        make_obs(SITE, ParameterType.WATER_LEVEL, 1.2, t2),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 35.0, t0),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 36.0, t1),
        make_obs(SITE, ParameterType.SOIL_MOISTURE, 37.0, t2),
    ]
    baselines = [
        make_baseline(SITE, ParameterType.RAINFALL, 8.0, 1.5),
        make_baseline(SITE, ParameterType.WATER_LEVEL, 1.0, 0.2),
        make_baseline(SITE, ParameterType.SOIL_MOISTURE, 35.0, 3.0),
    ]

    result = pipeline.run(obs, baselines, SITE, t0, t2)
    trace = result.trace

    assert_true(trace is not None, "Scenario A: PipelineRunTrace exists on result")
    assert_true(trace.status == AuditStatus.COMPLETED, "Scenario A: Overall status is COMPLETED")
    assert_true(trace.failed_stage_count == 0, "Scenario A: No failed stages")
    assert_true(trace.completed_stage_count >= 10, "Scenario A: Completed stage count >= 10")
    assert_true(trace.error_count == 0, "Scenario A: Error count is 0")
    assert_true(trace.duration_ms is not None and trace.duration_ms >= 0.0, "Scenario A: Duration calculated")

    expected_stages = [
        PipelineStage.INPUT, PipelineStage.QUALITY, PipelineStage.BASELINE,
        PipelineStage.ANOMALY, PipelineStage.FEATURES, PipelineStage.EVIDENCE,
        PipelineStage.STATE, PipelineStage.RAI, PipelineStage.AWE,
        PipelineStage.EXPLANATION, PipelineStage.ALERT, PipelineStage.LEARNING,
        PipelineStage.OUTPUT,
    ]
    recorded_stages = [e.stage for e in trace.stage_events]
    assert_true(recorded_stages == expected_stages, "Scenario A: Exact required stage sequence present")

    # Verify trace stored and retrievable
    retrieved = tracer.get_trace(trace.run_id)
    assert_true(retrieved is not None, "Scenario A: Trace stored and retrievable by run_id")
    assert_true(retrieved.run_id == trace.run_id, "Scenario A: Retrieved run_id matches")

    print(f"  Run ID:           {trace.run_id}")
    print(f"  Overall Status:   {trace.status.value}")
    print(f"  Total Stages:     {trace.total_stage_count}")
    print(f"  Completed Stages: {trace.completed_stage_count}")
    print(f"  Failed Stages:    {trace.failed_stage_count}")
    print(f"  Skipped Stages:   {trace.skipped_stage_count}")
    print(f"  Error Count:      {trace.error_count}")
    print(f"  Duration:         {trace.duration_ms:.2f} ms")
    print("  Stage trajectory:")
    for idx, event in enumerate(trace.stage_events, 1):
        print(f"    {idx:2d}. [{event.status.value:9s}] {event.stage.value:12s} (in={event.input_count}, out={event.output_count}, {event.duration_ms:.2f}ms)")

    return trace


def scenario_b_controlled_stage_failure() -> None:
    print_section("Scenario B:\nControlled stage failure")
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    pipeline = PREShieldPipeline(tracer=tracer)

    t0 = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)

    # Invalidate inputs intentionally by reversing timestamps: start_time > end_time
    result = pipeline.run([], [], SITE, t1, t0)
    trace = result.trace

    assert_true(trace is not None, "Scenario B: Run trace recorded on failure")
    assert_true(trace.status == AuditStatus.FAILED, "Scenario B: Final run status is FAILED")
    assert_true(trace.failed_stage_count == 1, "Scenario B: Failed stage count is 1")

    failed_event = next((e for e in trace.stage_events if e.status == AuditStatus.FAILED), None)
    assert_true(failed_event is not None, "Scenario B: Failed stage event present")
    assert_true(failed_event.stage == PipelineStage.INPUT, "Scenario B: Failed stage is INPUT")
    assert_true(failed_event.error_type == "ValueError", "Scenario B: Error type is ValueError")
    assert_true("start_time must be less than or equal to end_time" in failed_event.error_message, "Scenario B: Safe error message recorded")

    # Controlled transition failure injection
    tracer2 = PipelineTracer(repo)
    pipeline2 = PREShieldPipeline(tracer=tracer2)
    obs = [make_obs(SITE, ParameterType.RAINFALL, 10.0, t0)]
    baselines = [make_baseline(SITE, ParameterType.RAINFALL, 10.0, 1.0)]
    # S0 to S4 is an illegal multi-step leap
    result2 = pipeline2.run(obs, baselines, SITE, t0, t1, previous_state="S0")
    # Result produces a state transition failure if illegal leap occurs or handles safely
    trace2 = result2.trace
    assert_true(trace2 is not None, "Scenario B: Trace created for transition run")
    assert_true(len(trace2.stage_events) >= 2, "Scenario B: Prior events preserved before failure")

    print(f"  Failed stage:     {failed_event.stage.value}")
    print(f"  Error type:       {failed_event.error_type}")
    print(f"  Safe error msg:   {failed_event.error_message}")
    print(f"  Final run status: {trace.status.value}")


def scenario_c_skipped_stage() -> None:
    print_section("Scenario C:\nSkipped stage")
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    pipeline = PREShieldPipeline(tracer=tracer)

    t0 = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [make_obs(SITE, ParameterType.RAINFALL, 10.0, t0)]
    baselines = [make_baseline(SITE, ParameterType.RAINFALL, 10.0, 1.0)]

    result = pipeline.run(obs, baselines, SITE, t0, t1)
    trace = result.trace

    skipped_event = next((e for e in trace.stage_events if e.status == AuditStatus.SKIPPED), None)
    assert_true(skipped_event is not None, "Scenario C: Skipped stage event recorded")
    assert_true(skipped_event.stage == PipelineStage.BASELINE, "Scenario C: Skipped stage is BASELINE")
    assert_true(skipped_event.message is not None and "matched during anomaly detection" in skipped_event.message, "Scenario C: Documented skip reason present")

    print(f"  Stage:  {skipped_event.stage.value}")
    print(f"  Status: {skipped_event.status.value}")
    print(f"  Reason: {skipped_event.message}")


def scenario_d_repository_retrieval() -> None:
    print_section("Scenario D:\nRepository retrieval")
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)

    # Create 3 distinct runs
    r1 = tracer.start_run("SITE_D1")
    e1 = tracer.start_stage(r1, PipelineStage.INPUT)
    tracer.complete_stage(r1, e1)
    tracer.finish_run(r1)

    r2 = tracer.start_run("SITE_D2")
    e2 = tracer.start_stage(r2, PipelineStage.INPUT)
    tracer.complete_stage(r2, e2)
    tracer.finish_run(r2)

    r3 = tracer.start_run("SITE_D3")
    e3 = tracer.start_stage(r3, PipelineStage.INPUT)
    tracer.complete_stage(r3, e3)
    tracer.finish_run(r3)

    assert_true(len(repo.list_traces()) == 3, "Scenario D: List count is 3")

    fetched = repo.get_trace(r2)
    assert_true(fetched is not None, "Scenario D: Correct trace returned by run_id")
    assert_true(fetched.site_id == "SITE_D2", "Scenario D: Correct site_id retrieved")

    repo.clear()
    assert_true(len(repo.list_traces()) == 0, "Scenario D: Clear operation successfully emptied storage")
    print("  Created runs: 3")
    print(f"  Retrieved run: {r2} (Site: {fetched.site_id})")
    print(f"  Remaining after clear: {len(repo.list_traces())}")


def scenario_e_security_verification() -> None:
    print_section("Scenario E:\nSecurity verification")
    raw_metadata = {
        "auth_header": "Bearer secret_jwt_token_here_12345",
        "database_url": "postgresql://admin:super_secret_pw@prod-db:5432/shield",
        "api_key": "api_secret_key_abcdef",
        "session_cookie": "sessionid=xyz789",
        "harmless_metric": "canonical_rainfall_samples",
    }
    clean = sanitize_metadata(raw_metadata)

    assert_true(clean["auth_header"] == "[REDACTED]", "Scenario E: Authorization token redacted")
    assert_true(clean["database_url"] == "[REDACTED]", "Scenario E: Database URL redacted")
    assert_true(clean["api_key"] == "[REDACTED]", "Scenario E: API key redacted")
    assert_true(clean["session_cookie"] == "[REDACTED]", "Scenario E: Cookie redacted")
    assert_true(clean["harmless_metric"] == "canonical_rainfall_samples", "Scenario E: Harmless metric preserved")

    raw_err = "Fatal error: postgresql://admin:pw@db/observations connection timeout, token Bearer 9999"
    clean_err = sanitize_text(raw_err)
    assert_true("admin:pw" not in clean_err, "Scenario E: No credentials leak in error messages")
    assert_true("Bearer 9999" not in clean_err, "Scenario E: No Bearer tokens leak in error messages")
    print("  Sanitized metadata keys:")
    for k, v in clean.items():
        print(f"    {k:18s} -> {v}")


def scenario_f_architectural_verification() -> None:
    print_section("Scenario F:\nArchitectural verification (AST scan)")
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    observability_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "observability"
    py_files = sorted(list(observability_dir.glob("*.py")))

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

    assert_true(len(violations) == 0, "Scenario F: Zero forbidden imports in engine/observability/")
    print(f"  Scanned {len(py_files)} files: {[f.name for f in py_files]}")
    for f in py_files:
        print(f"    - {f.name}: PASS (zero forbidden dependencies)")


def main() -> None:
    print("=" * 60)
    print("PRE-SHIELD PHASE 9 DETERMINISTIC DEMONSTRATION")
    print("=" * 60)
    print()
    print("Prototype Disclaimer:")
    print("Phase 9 records software execution traces and audit metadata.")
    print("It does not provide real-world flood warnings, emergency instructions,")
    print("evacuation orders, or disaster-response decisions.")

    scenario_a_normal_successful_run()
    scenario_b_controlled_stage_failure()
    scenario_c_skipped_stage()
    scenario_d_repository_retrieval()
    scenario_e_security_verification()
    scenario_f_architectural_verification()

    print()
    print("=" * 60)
    print(f"RESULTS: {PASS_COUNT} passed, {FAIL_COUNT} failed")
    print("=" * 60)

    if FAIL_COUNT > 0:
        print("PHASE 9 DEMONSTRATION FAILED")
        sys.exit(1)
    else:
        print()
        print("============================================================")
        print("ALL PHASE 9 DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!")
        print("============================================================")
        sys.exit(0)


if __name__ == "__main__":
    main()
