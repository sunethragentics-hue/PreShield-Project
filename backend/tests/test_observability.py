"""Comprehensive test suite for Phase 9: Prototype Observability, Audit & Run Trace Foundation.

Covers all 45 required acceptance tests:
1. AuditStatus enum values.
2. PipelineStage enum values.
3. AuditEvent construction.
4. PipelineRunTrace construction.
5. Immutable AuditEvent.
6. Immutable PipelineRunTrace.
7. extra fields rejected (extra="forbid").
8. start_run creates UUID.
9. start_stage creates event.
10. complete_stage changes event to COMPLETED.
11. failed stage records error type.
12. failed stage records safe error message.
13. skipped stage records reason.
14. stage duration calculated.
15. completed stage count correct.
16. failed stage count correct.
17. skipped stage count correct.
18. total stage count correct.
19. error count correct.
20. completed pipeline produces COMPLETED trace.
21. failed pipeline produces FAILED trace.
22. stage order preserved.
23. duplicate stage events do not overwrite prior events.
24. run lookup returns correct trace.
25. missing run returns None.
26. list traces works.
27. clear repository works.
28. pipeline execution generates run_id.
29. pipeline result remains backward compatible.
30. trace contains required pipeline stages.
31. skipped BASELINE handled correctly if not executed.
32. observation count recorded where applicable.
33. output count recorded where applicable.
34. no Observation model modification.
35. no simulator-specific fields.
36. no new intelligence fields.
37. no secrets in metadata.
38. deterministic analytical metadata.
39. API GET run returns HTTP 200.
40. API GET unknown run returns HTTP 404.
41. API list endpoint returns HTTP 200.
42. API response conforms to PipelineRunTrace schema.
43. zero database writes.
44. zero external network calls.
45. AST isolation of engine/observability.
"""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4
import pytest
from pydantic import ValidationError

from backend.app.main import app
from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile
from engine.observability.models import (
    AuditEvent,
    AuditStatus,
    PipelineRunTrace,
    PipelineStage,
)
from engine.observability.repository import (
    InMemoryTraceRepository,
    default_trace_repository,
)
from engine.observability.tracer import (
    PipelineTracer,
    sanitize_metadata,
    sanitize_text,
)
from engine.pipeline.models import PipelineResult, PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline
from fastapi.testclient import TestClient

client = TestClient(app)


# Helpers
def _make_obs(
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
        source_id="test_observability",
        sensor_id="sensor_01",
        parameter=parameter,
        value=value,
        unit=units.get(parameter, "unit"),
    )


def _make_baseline(
    site_id: str,
    parameter: ParameterType,
    mean: float = 10.0,
    std: float = 1.0,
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


# 1. AuditStatus enum values
def test_01_audit_status_enum_values():
    assert AuditStatus.STARTED.value == "STARTED"
    assert AuditStatus.COMPLETED.value == "COMPLETED"
    assert AuditStatus.FAILED.value == "FAILED"
    assert AuditStatus.SKIPPED.value == "SKIPPED"
    assert len(AuditStatus) == 4


# 2. PipelineStage enum values
def test_02_pipeline_stage_enum_values():
    expected = [
        "INPUT", "QUALITY", "BASELINE", "ANOMALY", "FEATURES",
        "EVIDENCE", "STATE", "RAI", "AWE", "EXPLANATION",
        "ALERT", "LEARNING", "OUTPUT",
    ]
    for stage_name in expected:
        assert PipelineStage(stage_name).value == stage_name
    assert len(PipelineStage) == 13


# 3. AuditEvent construction
def test_03_audit_event_construction():
    run_id = uuid4()
    evt_id = uuid4()
    now = datetime.now(timezone.utc)
    event = AuditEvent(
        event_id=evt_id,
        run_id=run_id,
        stage=PipelineStage.INPUT,
        status=AuditStatus.COMPLETED,
        started_at=now,
        completed_at=now,
        duration_ms=1.5,
        message="Validated",
        input_count=3,
        output_count=3,
        error_type=None,
        error_message=None,
        metadata={"key": "val"},
        created_at=now,
    )
    assert event.event_id == evt_id
    assert event.run_id == run_id
    assert event.stage == PipelineStage.INPUT
    assert event.status == AuditStatus.COMPLETED
    assert event.duration_ms == 1.5
    assert event.metadata["key"] == "val"


# 4. PipelineRunTrace construction
def test_04_pipeline_run_trace_construction():
    run_id = uuid4()
    now = datetime.now(timezone.utc)
    trace = PipelineRunTrace(
        run_id=run_id,
        site_id="SITE_01",
        started_at=now,
        completed_at=now,
        status=AuditStatus.COMPLETED,
        stage_events=[],
        completed_stage_count=0,
        failed_stage_count=0,
        skipped_stage_count=0,
        total_stage_count=0,
        duration_ms=5.0,
        error_count=0,
        created_at=now,
    )
    assert trace.run_id == run_id
    assert trace.site_id == "SITE_01"
    assert trace.status == AuditStatus.COMPLETED
    assert trace.duration_ms == 5.0


# 5. Immutable AuditEvent
def test_05_immutable_audit_event():
    now = datetime.now(timezone.utc)
    event = AuditEvent(
        event_id=uuid4(),
        run_id=uuid4(),
        stage=PipelineStage.INPUT,
        status=AuditStatus.STARTED,
        started_at=now,
    )
    with pytest.raises(ValidationError):
        event.status = AuditStatus.COMPLETED  # Frozen model


# 6. Immutable PipelineRunTrace
def test_06_immutable_pipeline_run_trace():
    now = datetime.now(timezone.utc)
    trace = PipelineRunTrace(
        run_id=uuid4(),
        site_id="SITE_01",
        started_at=now,
        status=AuditStatus.STARTED,
    )
    with pytest.raises(ValidationError):
        trace.status = AuditStatus.COMPLETED  # Frozen model


# 7. Extra fields rejected
def test_07_extra_fields_rejected():
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        AuditEvent(
            event_id=uuid4(),
            run_id=uuid4(),
            stage=PipelineStage.INPUT,
            status=AuditStatus.STARTED,
            started_at=now,
            unauthorized_extra_field="rejected",
        )
    with pytest.raises(ValidationError):
        PipelineRunTrace(
            run_id=uuid4(),
            site_id="SITE_01",
            started_at=now,
            status=AuditStatus.STARTED,
            forbidden_extra="rejected",
        )


# 8. start_run creates UUID
def test_08_start_run_creates_uuid():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    assert isinstance(run_id, UUID)


# 9. start_stage creates event
def test_09_start_stage_creates_event():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    evt_id = tracer.start_stage(run_id, PipelineStage.INPUT, input_count=5, message="Starting input")
    assert isinstance(evt_id, UUID)


# 10. complete_stage changes event to COMPLETED
def test_10_complete_stage_changes_event_to_completed():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    evt_id = tracer.start_stage(run_id, PipelineStage.INPUT, input_count=5)
    event = tracer.complete_stage(run_id, evt_id, output_count=5, message="Completed input")
    assert event.status == AuditStatus.COMPLETED
    assert event.output_count == 5
    assert event.completed_at is not None
    assert event.duration_ms is not None


# 11. Failed stage records error type
def test_11_failed_stage_records_error_type():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    evt_id = tracer.start_stage(run_id, PipelineStage.STATE)
    event = tracer.fail_stage(run_id, evt_id, error_type="StateTransitionError", error_message="Invalid leap")
    assert event.status == AuditStatus.FAILED
    assert event.error_type == "StateTransitionError"


# 12. Failed stage records safe error message
def test_12_failed_stage_records_safe_error_message():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    evt_id = tracer.start_stage(run_id, PipelineStage.STATE)
    leak_msg = "Database connection to postgresql://admin:secret123@db.internal/hazard failed"
    event = tracer.fail_stage(run_id, evt_id, error_type="ConnectionError", error_message=leak_msg)
    assert event.error_message is not None
    assert "secret123" not in event.error_message
    assert "[REDACTED]" in event.error_message


# 13. Skipped stage records reason
def test_13_skipped_stage_records_reason():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    evt_id = tracer.start_stage(run_id, PipelineStage.BASELINE)
    event = tracer.skip_stage(run_id, evt_id, message="Baseline calculation bypassed during evaluation")
    assert event.status == AuditStatus.SKIPPED
    assert event.message == "Baseline calculation bypassed during evaluation"


# 14. Stage duration calculated
def test_14_stage_duration_calculated():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    evt_id = tracer.start_stage(run_id, PipelineStage.QUALITY)
    event = tracer.complete_stage(run_id, evt_id, output_count=1)
    assert event.duration_ms is not None
    assert event.duration_ms >= 0.0


# 15. Completed stage count correct
def test_15_completed_stage_count_correct():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    e1 = tracer.start_stage(run_id, PipelineStage.INPUT)
    tracer.complete_stage(run_id, e1)
    e2 = tracer.start_stage(run_id, PipelineStage.QUALITY)
    tracer.complete_stage(run_id, e2)
    trace = tracer.finish_run(run_id)
    assert trace.completed_stage_count == 2


# 16. Failed stage count correct
def test_16_failed_stage_count_correct():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    e1 = tracer.start_stage(run_id, PipelineStage.STATE)
    tracer.fail_stage(run_id, e1, "ValueError", "bad state")
    trace = tracer.finish_run(run_id)
    assert trace.failed_stage_count == 1


# 17. Skipped stage count correct
def test_17_skipped_stage_count_correct():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    e1 = tracer.start_stage(run_id, PipelineStage.BASELINE)
    tracer.skip_stage(run_id, e1, "not executed")
    trace = tracer.finish_run(run_id)
    assert trace.skipped_stage_count == 1


# 18. Total stage count correct
def test_18_total_stage_count_correct():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    e1 = tracer.start_stage(run_id, PipelineStage.INPUT)
    tracer.complete_stage(run_id, e1)
    e2 = tracer.start_stage(run_id, PipelineStage.BASELINE)
    tracer.skip_stage(run_id, e2, "skipped")
    e3 = tracer.start_stage(run_id, PipelineStage.STATE)
    tracer.fail_stage(run_id, e3, "Error", "failed")
    trace = tracer.finish_run(run_id)
    assert trace.total_stage_count == 3


# 19. Error count correct
def test_19_error_count_correct():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    e1 = tracer.start_stage(run_id, PipelineStage.STATE)
    tracer.fail_stage(run_id, e1, "StateError", "Transition rejected")
    trace = tracer.finish_run(run_id)
    assert trace.error_count == 1


# 20. Completed pipeline produces COMPLETED trace
def test_20_completed_pipeline_produces_completed_trace():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_P9", ParameterType.RAINFALL, 12.0, t0)]
    baselines = [_make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.5)]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)
    assert result.trace is not None
    assert result.trace.status == AuditStatus.COMPLETED


# 21. Failed pipeline produces FAILED trace
def test_21_failed_pipeline_produces_failed_trace():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    # start_time > end_time causes input failure
    result = pipeline.run([], [], "SITE_P9", t0, t0 - timedelta(minutes=5))
    assert result.trace is not None
    assert result.trace.status == AuditStatus.FAILED
    assert result.trace.failed_stage_count >= 1


# 22. Stage order preserved
def test_22_stage_order_preserved():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    stages = [
        PipelineStage.INPUT,
        PipelineStage.QUALITY,
        PipelineStage.BASELINE,
        PipelineStage.ANOMALY,
        PipelineStage.OUTPUT,
    ]
    for s in stages:
        eid = tracer.start_stage(run_id, s)
        tracer.complete_stage(run_id, eid)
    trace = tracer.finish_run(run_id)
    recorded_stages = [e.stage for e in trace.stage_events]
    assert recorded_stages == stages


# 23. Duplicate stage events do not overwrite prior events
def test_23_duplicate_stage_events_do_not_overwrite():
    tracer = PipelineTracer(InMemoryTraceRepository())
    run_id = tracer.start_run("SITE_TEST")
    e1 = tracer.start_stage(run_id, PipelineStage.FEATURES, message="First pass")
    tracer.complete_stage(run_id, e1)
    e2 = tracer.start_stage(run_id, PipelineStage.FEATURES, message="Second pass")
    tracer.complete_stage(run_id, e2)
    trace = tracer.finish_run(run_id)
    assert len(trace.stage_events) == 2
    assert trace.stage_events[0].event_id != trace.stage_events[1].event_id


# 24. Run lookup returns correct trace
def test_24_run_lookup_returns_correct_trace():
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    run_id = tracer.start_run("SITE_LOOKUP")
    eid = tracer.start_stage(run_id, PipelineStage.INPUT)
    tracer.complete_stage(run_id, eid)
    trace = tracer.finish_run(run_id)

    fetched = tracer.get_trace(run_id)
    assert fetched is not None
    assert fetched.run_id == run_id
    assert fetched.site_id == "SITE_LOOKUP"


# 25. Missing run returns None
def test_25_missing_run_returns_none():
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    assert tracer.get_trace(uuid4()) is None


# 26. List traces works
def test_26_list_traces_works():
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    r1 = tracer.start_run("SITE_A")
    tracer.finish_run(r1)
    r2 = tracer.start_run("SITE_B")
    tracer.finish_run(r2)

    traces = repo.list_traces()
    assert len(traces) == 2
    ids = {t.run_id for t in traces}
    assert r1 in ids and r2 in ids


# 27. Clear repository works
def test_27_clear_repository_works():
    repo = InMemoryTraceRepository()
    tracer = PipelineTracer(repo)
    r1 = tracer.start_run("SITE_CLEAR")
    tracer.finish_run(r1)
    assert len(repo.list_traces()) == 1
    repo.clear()
    assert len(repo.list_traces()) == 0


# 28. Pipeline execution generates run_id
def test_28_pipeline_execution_generates_run_id():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_P9", ParameterType.RAINFALL, 10.0, t0)]
    baselines = [_make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.0)]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)
    assert result.run_id is not None
    assert isinstance(result.run_id, UUID)
    assert result.pipeline_id == result.run_id


# 29. Pipeline result remains backward compatible
def test_29_pipeline_result_remains_backward_compatible():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_P9", ParameterType.RAINFALL, 10.0, t0)]
    baselines = [_make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.0)]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)

    # All Phase 5/8 fields must remain present and valid
    assert hasattr(result, "pipeline_id")
    assert hasattr(result, "site_id")
    assert hasattr(result, "timestamp")
    assert hasattr(result, "status")
    assert hasattr(result, "observation_count")
    assert hasattr(result, "valid_observation_count")
    assert hasattr(result, "quality_assessments")
    assert hasattr(result, "anomaly_assessments")
    assert hasattr(result, "evidence_snapshot")
    assert hasattr(result, "state_assessment")
    assert hasattr(result, "rai_assessment")
    assert hasattr(result, "awe_assessment")
    assert hasattr(result, "explanation")
    assert hasattr(result, "alert_event")
    assert hasattr(result, "learning_proposals")
    assert hasattr(result, "processing_summary")
    assert hasattr(result, "errors")
    assert hasattr(result, "completed_at")


# 30. Trace contains required pipeline stages
def test_30_trace_contains_required_pipeline_stages():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_P9", ParameterType.RAINFALL, 10.0, t0)]
    baselines = [_make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.0)]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)
    assert result.trace is not None
    stage_names = {e.stage.value for e in result.trace.stage_events}

    required = [
        "INPUT", "QUALITY", "BASELINE", "ANOMALY", "FEATURES",
        "EVIDENCE", "STATE", "RAI", "AWE", "EXPLANATION",
        "ALERT", "LEARNING", "OUTPUT",
    ]
    for req in required:
        assert req in stage_names, f"Missing stage: {req}"


# 31. Skipped BASELINE handled correctly
def test_31_skipped_baseline_handled_correctly():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_P9", ParameterType.RAINFALL, 10.0, t0)]
    baselines = [_make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.0)]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)

    baseline_event = next(e for e in result.trace.stage_events if e.stage == PipelineStage.BASELINE)
    assert baseline_event.status == AuditStatus.SKIPPED
    assert baseline_event.message is not None
    assert "not directly executed in orchestration" in baseline_event.message


# 32. Observation count recorded where applicable
def test_32_observation_count_recorded_where_applicable():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [
        _make_obs("SITE_P9", ParameterType.RAINFALL, 10.0, t0),
        _make_obs("SITE_P9", ParameterType.WATER_LEVEL, 1.0, t0),
    ]
    baselines = [
        _make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.0),
        _make_baseline("SITE_P9", ParameterType.WATER_LEVEL, 1.0, 0.2),
    ]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)
    input_event = next(e for e in result.trace.stage_events if e.stage == PipelineStage.INPUT)
    assert input_event.input_count == 2
    quality_event = next(e for e in result.trace.stage_events if e.stage == PipelineStage.QUALITY)
    assert quality_event.input_count == 2


# 33. Output count recorded where applicable
def test_33_output_count_recorded_where_applicable():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [
        _make_obs("SITE_P9", ParameterType.RAINFALL, 10.0, t0),
        _make_obs("SITE_P9", ParameterType.WATER_LEVEL, 1.0, t0),
    ]
    baselines = [
        _make_baseline("SITE_P9", ParameterType.RAINFALL, 10.0, 1.0),
        _make_baseline("SITE_P9", ParameterType.WATER_LEVEL, 1.0, 0.2),
    ]
    result = pipeline.run(obs, baselines, "SITE_P9", t0, t1)
    quality_event = next(e for e in result.trace.stage_events if e.stage == PipelineStage.QUALITY)
    assert quality_event.output_count == 2
    anomaly_event = next(e for e in result.trace.stage_events if e.stage == PipelineStage.ANOMALY)
    assert anomaly_event.output_count == 2


# 34. No Observation model modification
def test_34_no_observation_model_modification():
    forbidden = [
        "trace", "run_id", "audit", "pipeline_id", "status",
        "risk_score", "probability", "factors",
    ]
    obs_fields = set(Observation.model_fields.keys())
    for f in forbidden:
        assert f not in obs_fields, f"Observation model should not have field '{f}'"


# 35. No simulator-specific fields in trace models
def test_35_no_simulator_specific_fields():
    trace_fields = set(PipelineRunTrace.model_fields.keys())
    event_fields = set(AuditEvent.model_fields.keys())
    for f in ["simulator", "virtual_clock", "tick", "noise", "scenario"]:
        assert f not in trace_fields
        assert f not in event_fields


# 36. No new intelligence fields in trace models
def test_36_no_new_intelligence_fields():
    trace_fields = set(PipelineRunTrace.model_fields.keys())
    event_fields = set(AuditEvent.model_fields.keys())
    forbidden = [
        "risk_score", "flood_probability", "emergency_order",
        "evacuation_command", "hazard_probability",
    ]
    for f in forbidden:
        assert f not in trace_fields
        assert f not in event_fields


# 37. No secrets in metadata
def test_37_no_secrets_in_metadata():
    raw_meta = {
        "api_key": "secret-key-12345",
        "auth_token": "Bearer eyJhbGciOi...",
        "db_url": "postgresql://usr:pwd@host/db",
        "password": "supersecretpassword",
        "safe_param": "regular_value",
    }
    cleaned = sanitize_metadata(raw_meta)
    assert cleaned["api_key"] == "[REDACTED]"
    assert cleaned["auth_token"] == "[REDACTED]"
    assert cleaned["db_url"] == "[REDACTED]"
    assert cleaned["password"] == "[REDACTED]"
    assert cleaned["safe_param"] == "regular_value"


# 38. Deterministic analytical metadata
def test_38_deterministic_analytical_metadata():
    tracer = PipelineTracer(InMemoryTraceRepository())
    meta = {"site_id": "SITE_01", "batch_size": "10"}
    c1 = sanitize_metadata(meta)
    c2 = sanitize_metadata(meta)
    assert c1 == c2


# 39. API GET run returns HTTP 200
def test_39_api_get_run_returns_http_200():
    default_trace_repository.clear()
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_API", ParameterType.RAINFALL, 10.0, t0)]
    baselines = [_make_baseline("SITE_API", ParameterType.RAINFALL, 10.0, 1.0)]
    result = pipeline.run(obs, baselines, "SITE_API", t0, t1)

    response = client.get(f"/api/v1/observability/runs/{result.run_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == str(result.run_id)
    assert data["site_id"] == "SITE_API"
    assert data["status"] == "COMPLETED"


# 40. API GET unknown run returns HTTP 404
def test_40_api_get_unknown_run_returns_http_404():
    unknown_id = uuid4()
    response = client.get(f"/api/v1/observability/runs/{unknown_id}")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# 41. API list endpoint returns HTTP 200
def test_41_api_list_endpoint_returns_http_200():
    response = client.get("/api/v1/observability/runs")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# 42. API response conforms to PipelineRunTrace schema
def test_42_api_response_conforms_to_schema():
    pipeline = PREShieldPipeline()
    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    obs = [_make_obs("SITE_SCHEMA", ParameterType.RAINFALL, 10.0, t0)]
    baselines = [_make_baseline("SITE_SCHEMA", ParameterType.RAINFALL, 10.0, 1.0)]
    result = pipeline.run(obs, baselines, "SITE_SCHEMA", t0, t1)

    response = client.get(f"/api/v1/observability/runs/{result.run_id}")
    assert response.status_code == 200
    trace = PipelineRunTrace.model_validate(response.json())
    assert trace.run_id == result.run_id


# 43. Zero database writes
def test_43_zero_database_writes():
    with patch("backend.app.database.session.SessionLocal", side_effect=AssertionError("DB write attempted!")):
        tracer = PipelineTracer(InMemoryTraceRepository())
        run_id = tracer.start_run("SITE_NO_DB")
        eid = tracer.start_stage(run_id, PipelineStage.INPUT)
        tracer.complete_stage(run_id, eid)
        trace = tracer.finish_run(run_id)
        assert trace is not None


# 44. Zero external network calls
def test_44_zero_external_network_calls():
    with patch("socket.socket", side_effect=AssertionError("Network call attempted!")):
        tracer = PipelineTracer(InMemoryTraceRepository())
        run_id = tracer.start_run("SITE_NO_NET")
        eid = tracer.start_stage(run_id, PipelineStage.INPUT)
        tracer.complete_stage(run_id, eid)
        trace = tracer.finish_run(run_id)
        assert trace is not None


# 45. AST isolation of engine/observability
def test_45_ast_isolation_of_engine_observability():
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    observability_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "observability"
    py_files = list(observability_dir.glob("*.py"))
    assert len(py_files) >= 4

    violations = []
    for f in py_files:
        tree = ast.parse(f.read_text(encoding="utf-8"), filename=str(f))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in forbidden:
                        violations.append(f"{f.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    if root in forbidden:
                        violations.append(f"{f.name}: from {node.module}")

    assert len(violations) == 0, f"AST isolation violations found: {violations}"
