# Phase 9: Prototype Observability, Audit & Run Trace Foundation

> **Prototype Disclaimer**: Phase 9 is a software-only observability, audit, and execution tracing layer. It does **NOT** create new intelligence, predict flood hazards, calculate risk scores, generate evacuation commands, or dispatch emergency actions. It solely records what the pipeline produced and which topological stages completed, failed, or were bypassed.

---

## 1. Overview and Purpose

The PRE-SHIELD analytical pipeline coordinates multiple deterministic topological stages (Quality Evaluation, Baseline Matching, Anomaly Detection, Temporal Features, Evidence Aggregation, Hazard State Classification, RAI Calculation, AWE Estimation, Explanation Generation, Alert Routing, and Controlled Learning Proposals).

Prior to Phase 9, pipeline execution was observable only through the aggregated `PipelineResult` payload without granular lifecycle diagnostics, stage timing metrics, execution trajectories, or error isolation.

**Phase 9 introduces a pure software observability and audit foundation** that makes end-to-end execution inspectable:

```
Observation Input
       ↓
Quality Evaluation
       ↓
Baseline Matching (Skipped / Linked)
       ↓
Anomaly Detection
       ↓
Temporal Features
       ↓
Evidence Aggregation
       ↓
State Assessment
       ↓
RAI Calculation
       ↓
AWE Estimation
       ↓
Decision Explanation
       ↓
Alert Dispatch
       ↓
Learning Proposals
       ↓
Output Assembly
       ↓
PipelineRunTrace & AuditEvent Sequence
```

### Core Purpose:
1. **Lifecycle Tracking**: Assigns a deterministic `run_id` to every pipeline execution.
2. **Stage Introspection**: Captures start/completion timestamps, calculated durations in milliseconds, input/output record counts, and status indicators (`STARTED`, `COMPLETED`, `FAILED`, `SKIPPED`).
3. **Failure Isolation**: Contains stage-level exceptions into structured `FAILED` events with safe diagnostic error messages while preserving prior completed stage records.
4. **Data Hygiene**: Sanitizes audit metadata and diagnostic text to prevent credential, token, cookie, or connection string exposure.
5. **Inspectability**: Provides in-memory trace storage and read-only REST API endpoints (`GET /api/v1/observability/runs/{run_id}`, `GET /api/v1/observability/runs`).

---

## 2. Architectural Boundaries & Guarantees

Phase 9 strictly adheres to the core PRE-SHIELD architectural principles:

- **Zero New Intelligence**: Phase 9 does not invent flood thresholds, risk formulas, probability calculations, machine learning models, or emergency decisions.
- **Canonical Contract Immutability**: The canonical `Observation` model remains 100% byte-for-byte untouched.
- **Pure Decoupled Design**: Observability code consumes existing analytical outputs without duplicating formulas or internal algorithms.
- **Strict Immutability**: `AuditEvent` and `PipelineRunTrace` models are frozen Pydantic models with `extra="forbid"`.
- **Zero Database Persistence**: Traces are recorded strictly in-memory (`InMemoryTraceRepository`) with zero PostgreSQL/SQLAlchemy dependencies.
- **Zero External Network Calls**: Zero cloud telemetry, third-party logging sinks, HTTP calls, or socket connections.
- **Strict AST Isolation**: `engine/observability/` contains zero imports of `sqlalchemy`, `psycopg`, `psycopg2`, `fastapi`, `requests`, `httpx`, or `simulator`.

---

## 3. Data Models (`engine/observability/models.py`)

### 3.1 `AuditStatus`
Lifecycle execution status enum:
- `STARTED`: Stage or run has initiated execution.
- `COMPLETED`: Stage or run concluded successfully.
- `FAILED`: Stage or run encountered a fatal error.
- `SKIPPED`: Stage was intentionally bypassed with a documented reason.

### 3.2 `PipelineStage`
Deterministic topological pipeline stage identifiers:
1. `INPUT`: Input parameter validation (site ID, evaluation window bounds, previous state).
2. `QUALITY`: Canonical observation hygiene checks (`VALID`, `DEGRADED`, `INVALID`).
3. `BASELINE`: Historical baseline matching and profiling.
4. `ANOMALY`: Statistical deviation detection ($z$-scores) against matched baselines.
5. `FEATURES`: Temporal feature generation (trends, rate of change, anomaly ratios).
6. `EVIDENCE`: Multi-sensor cross-parameter evidence aggregation (`EvidenceSnapshot`).
7. `STATE`: Hazard state classification ($S0$–$S5$) and transition graph validation.
8. `RAI`: Synthetic prototype Risk/Action Intelligence score calculation.
9. `AWE`: Synthetic prototype Action Window duration estimation.
10. `EXPLANATION`: Traceable decision explanation generation.
11. `ALERT`: Operational alert rule evaluation and structured alert creation.
12. `LEARNING`: Controlled adaptive baseline update proposal generation.
13. `OUTPUT`: Processing summary compilation and final result assembly.

### 3.3 `AuditEvent`
Immutable stage audit record:
```python
class AuditEvent(BaseModel):
    event_id: UUID
    run_id: UUID
    stage: PipelineStage
    status: AuditStatus
    started_at: datetime
    completed_at: datetime | None = None
    duration_ms: float | None = None
    message: str | None = None
    input_count: int | None = None
    output_count: int | None = None
    error_type: str | None = None
    error_message: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = ConfigDict(frozen=True, extra="forbid")
```

### 3.4 `PipelineRunTrace`
Immutable aggregate execution trace for an entire pipeline run:
```python
class PipelineRunTrace(BaseModel):
    run_id: UUID
    site_id: str
    started_at: datetime
    completed_at: datetime | None = None
    status: AuditStatus
    stage_events: list[AuditEvent] = Field(default_factory=list)
    completed_stage_count: int = 0
    failed_stage_count: int = 0
    skipped_stage_count: int = 0
    total_stage_count: int = 0
    duration_ms: float | None = None
    error_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = ConfigDict(frozen=True, extra="forbid")
```

---

## 4. Execution Tracer (`engine/observability/tracer.py`)

`PipelineTracer` coordinates trace collection, timestamp calculations, sanitization, and repository storage:

- `start_run(site_id: str) -> UUID`: Generates a unique `run_id` and records run start time.
- `start_stage(run_id, stage, input_count=None, message=None) -> UUID`: Allocates a new `event_id` and marks stage as started.
- `complete_stage(run_id, event_id, output_count=None, message=None, metadata=None) -> AuditEvent`: Finalizes stage with `COMPLETED`, calculates duration in milliseconds, and cleans metadata.
- `fail_stage(run_id, event_id, error_type, error_message) -> AuditEvent`: Finalizes stage with `FAILED`, calculates duration, and sanitizes error message.
- `skip_stage(run_id, event_id, message) -> AuditEvent`: Records stage as `SKIPPED` with documented justification.
- `finish_run(run_id, status=COMPLETED) -> PipelineRunTrace`: Compiles aggregate counts (`completed_stage_count`, `failed_stage_count`, `skipped_stage_count`, `error_count`, `duration_ms`), forces status to `FAILED` if any stage failed, stores trace in repository, and returns frozen instance.
- `get_trace(run_id: UUID) -> PipelineRunTrace | None`: Looks up run trace from repository.

### Data Hygiene & Security Sanitization
Audit records never store credentials, authorization headers, passwords, database URLs, or secret keys:
- `sanitize_metadata(metadata)`: Automatically replaces sensitive keys (`password`, `token`, `secret`, `api_key`, `auth`, `db_url`, `cookie`, etc.) with `[REDACTED]` and regex-scrubs sensitive values.
- `sanitize_text(text)`: Scrubs database URLs (`postgresql://...`, `mysql://...`), Bearer tokens, and credential patterns from error messages and log notes.

---

## 5. In-Memory Trace Repository (`engine/observability/repository.py`)

`InMemoryTraceRepository` provides pure in-memory trace storage:
- `save_trace(trace: PipelineRunTrace) -> None`: Stores trace indexed by `run_id`.
- `get_trace(run_id: UUID) -> PipelineRunTrace | None`: Retrieves trace by `run_id`.
- `list_traces() -> list[PipelineRunTrace]`: Returns list of all stored traces.
- `clear() -> None`: Clears in-memory storage.

A module-level singleton `default_trace_repository` is shared across pipeline runs and the REST API router within the process.

---

## 6. REST API Endpoints

Mounted under `/api/v1/observability` in `backend/app/api/v1/router.py`:

### 1. `GET /api/v1/observability/runs/{run_id}`
- **Response**: `PipelineRunTrace` (HTTP 200)
- **Error**: HTTP 404 if `run_id` is unknown.
- **Behavior**: Stateless read directly from in-memory trace repository.

### 2. `GET /api/v1/observability/runs`
- **Response**: `list[PipelineRunTrace]` (HTTP 200)
- **Behavior**: Returns all execution traces currently in memory.

---

## 7. Pipeline Integration (`engine/pipeline/orchestrator.py`)

The pipeline orchestrator integrates observability with zero rewrites to existing analytical algorithms:
1. `PREShieldPipeline.__init__` accepts an optional `tracer: PipelineTracer | None = None`.
2. `PREShieldPipeline.run()` calls `self.tracer.start_run()` to generate `run_id = pipeline_id`.
3. Every topological stage is wrapped in `start_stage()` and `complete_stage()`/`fail_stage()`/`skip_stage()`.
4. `BASELINE` is explicitly recorded as `SKIPPED` with explanation: `"Baseline computation is not directly executed in orchestration; matched during anomaly detection."`
5. On failure (input validation or state transition violation), the failing stage is marked `FAILED`, prior completed events are preserved, the run is finalized as `FAILED`, and `PipelineResult` is returned with `run_id` and `trace`.
6. `PipelineResult` adds backward-compatible optional fields:
   - `run_id: UUID | None = None`
   - `trace: PipelineRunTrace | None = None`

---

## 8. Verification and Test Suite

All Phase 9 functionality is verified via:
1. **Unit and Integration Test Suite** (`backend/tests/test_observability.py`):
   - 45 tests verifying enums, immutability, extra forbid, lifecycle methods, summary counts, failure isolation, backward compatibility, metadata sanitization, REST endpoints, zero database writes, zero network calls, and AST isolation.
2. **Deterministic Demonstration** (`backend/tests/demo_phase_9.py`):
   - 6 scenarios demonstrating successful execution trajectory, controlled failure injection, skipped baseline handling, repository retrieval, security credential redaction, and AST scanning.
   - 33 programmatic assertions passing with exit code 0.
3. **Full Regression Suite**:
   - 534 tests passing with 0 failures across all phases 1 through 9.
