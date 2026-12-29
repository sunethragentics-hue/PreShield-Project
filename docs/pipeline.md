# Analytical Pipeline — Phase 8: End-to-End Integration

> **Phase**: 8 (extends Phase 5)
> **Status**: Complete & Verified
> **Module**: `engine.pipeline`
> **Scope**: End-to-end predictive analytical pipeline integration adding Alert and Learning stages to the existing Phase 5 orchestration flow.

---

## 1. Overview & Purpose

Phase 8 establishes the **End-to-End Predictive Analytical Pipeline Integration** for PRE-SHIELD. It extends the Phase 5 orchestration layer by integrating two additional analytical stages after the Decision Explanation stage:

1. **Alert Engine Integration** (`AlertService`): Translates evaluated state, evidence, RAI/AWE scores, and explanation into a structured `AlertEvent` with deterministic severity mapping and notification channel routing.
2. **Learning Engine Integration** (`LearningService`): Generates auditable `BaselineUpdateProposal` objects for eligible observations, one per canonical parameter with a matching baseline.

The resulting `PipelineResult` now includes `alert_event`, `learning_proposals`, `quality_assessments`, and `processing_summary` fields.

```
Canonical Observation (backend/app/models/observation.py)
        ↓
Quality Evaluation (engine/quality)
        ↓
    VALID Observations
        ↓
Baseline Matching (site_id, parameter) (engine/baseline)
        ↓
Anomaly Detection (engine/anomaly)
        ↓
Temporal Features (engine/features/temporal)
        ↓
Multi-Sensor Evidence (engine/features/evidence)
        ↓
EvidenceSnapshot (rainfall, water_level, soil_moisture, coverage_ratio)
        ↓
Hazard State Classification & Transitions S0–S5 (engine/state)
        ↓
StateAssessment (state, previous_state, state_changed, supporting_reasons)
        ↓
Risk/Action Intelligence — RAI (engine/decision/rai)
        ↓
Action Window Estimation — AWE (engine/decision/awe)
        ↓
Decision Explanation & Traceability (engine/explanation)
        ↓
Alert Event [Phase 8] (engine/alerts/service)
        ↓
Baseline Learning Proposals [Phase 8] (engine/learning/service)
        ↓
ProcessingSummary [Phase 8]
        ↓
PipelineResult (engine/pipeline/models.py)
```

### Critical Prototype Disclaimer

> [!IMPORTANT]
> **Phase 8 is an analytical integration layer that coordinates existing synthetic analytical components. It does NOT constitute real-world flood prediction, emergency warning, evacuation authorization, disaster-response decision-making, or public emergency broadcasting.**

> [!WARNING]
> **Phase 8 implements ZERO new anomaly algorithms, ZERO new risk scoring, ZERO new state-machine logic, ZERO machine learning or neural networks, ZERO real-world alert dispatch (SMS, WhatsApp, email), ZERO evacuation orders, ZERO emergency dispatching, and ZERO automated actuator control.**

---

## 2. Pipeline Architecture & Execution Order

The pipeline orchestrator (`PREShieldPipeline`) coordinates all stages through dependency injection:

1. **Input Validation**:
   - Validates non-empty `site_id`.
   - Validates evaluation window boundaries (`start_time <= end_time`).
   - Validates/normalizes `previous_state` (if provided).

2. **Quality Evaluation Gate** (`QualityEvaluator`):
   - Evaluates structural and data hygiene of **all** input observations.
   - Isolates `QualityStatus.VALID` observations from `DEGRADED` or `INVALID` ones.
   - Preserves `quality_assessments` list for all submitted observations.
   - Records total `observation_count` and `valid_observation_count`.

3. **Baseline Matching & Anomaly Detection** (`AnomalyDetector`):
   - Matches each observation to its corresponding historical baseline by `(site_id, parameter)`.
   - Missing baselines produce explicit `AnomalyStatus.INSUFFICIENT_BASELINE`.
   - Valid observations with baselines compute z-scores.

4. **Temporal Feature & Evidence Aggregation** (`EvidenceAggregator`):
   - Synthesizes temporal features across `rainfall`, `water_level`, `soil_moisture` via valid observations.
   - Evaluates directional trends, rates of change per minute, and coverage ratio.

5. **State Classification & Transition Validation** (`StateEngine`):
   - Deterministically evaluates candidate hazard state level (S0–S5).
   - Validates the transition against the single-step escalation/recovery state graph.
   - Disallowed jumps produce `PipelineStatus.FAILED` with structured error recording.

6. **Risk/Action Intelligence Score** (`RAICalculator`):
   - Calculates synthetic normalized RAI score [0.0, 1.0] and analytical confidence indicator.

7. **Action Window Estimation** (`AWEEstimator`):
   - Evaluates synthetic remaining lead-time window based on state level and RAI score.

8. **Decision Explanation & Traceability** (`DecisionExplanationBuilder`):
   - Assembles preserved state rationale, structured evidence factors, and observation UUID trace without recalculating metrics.

9. **Alert Orchestration [Phase 8]** (`AlertService`):
   - Translates `StateAssessment`, `EvidenceSnapshot`, `RAIAssessment`, `AWEAssessment`, and `DecisionExplanation` into a structured `AlertEvent`.
   - Performs ZERO new analytical calculations.
   - Deterministic severity mapping: S0–S1 → INFO, S2–S3 → WARNING, S4–S5 → CRITICAL.
   - Preserves `explanation_id` for cross-object traceability.
   - Alert errors are non-fatal (captured in `errors` list).

10. **Learning Proposal Generation [Phase 8]** (`LearningService`):
    - Generates one `BaselineUpdateProposal` per canonical parameter that has a matching baseline.
    - Only VALID + NORMAL anomaly observations enter eligibility evaluation.
    - Proposals are left in PROPOSED status; approval/versioning is handled externally.
    - Learning errors are non-fatal (captured in `errors` list).

11. **Processing Summary & Result Aggregation [Phase 8]**:
    - Assembles compact `ProcessingSummary` with status, state level, alert severity, and learning proposal count.
    - Emits immutable `PipelineResult` with `PipelineStatus.COMPLETE`, `PARTIAL`, `INSUFFICIENT_DATA`, or `FAILED`.

---

## 3. Data Models (`engine/pipeline/models.py`)

### `PipelineStatus` (str, Enum)
- `COMPLETE`: All observations valid, baselines matched, coverage complete, and all stages evaluated. (Phase 8 canonical status.)
- `SUCCESS`: Backward-compatible alias for `COMPLETE` (maps to the same enum value).
- `PARTIAL`: Evaluation completed, but with partial coverage, degraded/invalid observations, or missing baselines.
- `INSUFFICIENT_DATA`: Zero observations or zero valid observations available for the target window.
- `FAILED`: Fatal validation error or disallowed state transition error.

### `PipelineInput` (BaseModel)
Input bundle model for programmatic pipeline invocation. Configured with `frozen=True, extra="forbid"`.
- `site_id: str`
- `observations: list`
- `baselines: list`
- `start_time: datetime`
- `end_time: datetime`
- `previous_state: str | None`

### `ProcessingSummary` (BaseModel) — Phase 8
Compact human-readable summary of a pipeline execution run. Configured with `frozen=True, extra="forbid"`.
- `pipeline_id: UUID`
- `site_id: str`
- `status: PipelineStatus`
- `observation_count: int`
- `valid_observation_count: int`
- `state_level: str | None` — Evaluated state level (S0-S5)
- `alert_severity: str | None` — Alert severity if alert was generated
- `learning_proposal_count: int` — Number of proposals generated
- `error_count: int` — Number of error messages

### `PipelineResult` (BaseModel)
Configured with `ConfigDict(frozen=True, extra="forbid")`. Phase 8 additions marked:

| Field | Type | Phase |
|---|---|---|
| `pipeline_id` | UUID | 5 |
| `site_id` | str | 5 |
| `timestamp` | datetime | 5 |
| `status` | PipelineStatus | 5 |
| `observation_count` | int | 5 |
| `valid_observation_count` | int | 5 |
| `quality_assessments` | list[QualityAssessment] | **8** |
| `anomaly_assessments` | list[AnomalyAssessment] | 5 |
| `evidence_snapshot` | EvidenceSnapshot \| None | 5 |
| `state_assessment` | StateAssessment \| None | 5 |
| `rai_assessment` | RAIAssessment \| None | 5 |
| `awe_assessment` | AWEAssessment \| None | 5 |
| `explanation` | DecisionExplanation \| None | 5 |
| `alert_event` | AlertEvent \| None | **8** |
| `learning_proposals` | list[BaselineUpdateProposal] | **8** |
| `processing_summary` | ProcessingSummary \| None | **8** |
| `errors` | list[str] | 5 |
| `completed_at` | datetime | 5 |

---

## 4. REST Verification API

### Endpoint: `POST /api/v1/pipeline/run` (Phase 5, preserved)

Legacy endpoint. Accepts `PipelineRunRequest` and returns `PipelineResult` with all Phase 8 stages executed.

### Endpoint: `POST /api/v1/pipeline/evaluate` (Phase 8)

Phase 8 canonical evaluation endpoint.

#### Request Payload (`PipelineEvaluateRequest`)
All fields strictly validated with `extra="forbid"`. `observations` requires at least 1 item.

```json
{
  "site_id": "BASIN_NORTH_01",
  "start_time": "2026-01-01T12:00:00Z",
  "end_time": "2026-01-01T12:10:00Z",
  "previous_state": null,
  "observations": [
    {
      "observation_id": "11111111-0001-4000-8000-000000000001",
      "timestamp": "2026-01-01T12:00:00Z",
      "site_id": "BASIN_NORTH_01",
      "source_id": "sim_alpha",
      "parameter": "rainfall",
      "value": 10.0,
      "unit": "mm/hr",
      "quality_score": 1.0,
      "reliability_score": 1.0
    }
  ],
  "baselines": [
    {
      "profile_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
      "site_id": "BASIN_NORTH_01",
      "parameter": "rainfall",
      "sample_count": 100,
      "mean": 8.0,
      "standard_deviation": 1.5,
      "minimum": 2.0,
      "maximum": 14.0,
      "start_time": "2025-12-25T12:00:00Z",
      "end_time": "2026-01-01T12:00:00Z"
    }
  ]
}
```

#### Response Payload (`HTTP 200 OK`)
Returns complete `PipelineResult` with all Phase 8 analytical stages populated, including `alert_event`, `learning_proposals`, `quality_assessments`, and `processing_summary`. Invalid schema or unrecognized fields trigger `HTTP 422 Unprocessable Entity`.

---

## 5. Module Structure

```
engine/pipeline/
├── __init__.py         # Package init, exports PREShieldPipeline, PipelineResult, PipelineStatus,
│                       # PipelineInput, ProcessingSummary
├── models.py           # PipelineStatus, PipelineInput, ProcessingSummary, PipelineResult
├── orchestrator.py     # PREShieldPipeline (all 11 pipeline stages)
└── result.py           # Re-export module for stable engine.pipeline.result import path
```

---

## 6. Architectural Isolation & Guarantees

1. **Source Agnosticism**: The pipeline accepts canonical `Observation` objects. Completely unaware of telemetry source (simulator, physical IoT sensor, or external API).
2. **Zero Database Persistence**: `PipelineResult` computed purely in-memory. Zero database writes or schema migrations.
3. **Zero External Network Calls**: Pure computational execution. Zero socket connections or outbound requests.
4. **Canonical Contract Immutability**: `backend/app/models/observation.py` is byte-for-byte unchanged.
5. **Static AST Isolation**: Verified via `test_57_ast_isolation_pipeline_dir` that `engine/pipeline/` contains zero imports of:
   - `sqlalchemy`
   - `psycopg`, `psycopg2`
   - `fastapi`
   - `requests`, `httpx`
   - `simulator`
6. **No New Analytical Logic**: Phase 8 adds zero new z-score algorithms, risk scoring, state-machine logic, ML models, or flood probability calculations.

---

## 7. Testing

### Phase 5 Tests (1-32) — `backend/tests/test_pipeline.py`

Tests 1–32 cover the core Phase 5 pipeline orchestration: quality, baselines, anomalies, features, evidence, state, RAI, AWE, explanation, schema, immutability, AST isolation, and API.

### Phase 8 Tests (33-62) — `backend/tests/test_pipeline.py`

| # | Test | Coverage Area |
|---|---|---|
| 33 | `test_33_complete_pipeline_with_alert_and_learning` | Alert + Learning + Summary in full run |
| 34 | `test_34_empty_input_insufficient_data` | Zero observations → INSUFFICIENT_DATA |
| 35 | `test_35_partial_pipeline_missing_baseline` | Missing baseline → PARTIAL |
| 36 | `test_36_missing_baseline_produces_insufficient_baseline` | INSUFFICIENT_BASELINE anomaly |
| 37 | `test_37_invalid_observation_excluded` | Invalid observation excluded from valid count |
| 38 | `test_38_degraded_observation_excluded` | Degraded observation excluded from valid count |
| 39 | `test_39_multiple_parameters_all_evaluated` | All 3 parameters in evidence snapshot |
| 40 | `test_40_arbitrary_observation_ordering` | Order-independent state result |
| 41 | `test_41_baseline_matching_by_site_and_parameter` | Correct mean matched per parameter |
| 42 | `test_42_evidence_generation_coverage` | Full coverage = 1.0 with 3 params |
| 43 | `test_43_state_integration` | StateAssessment in result |
| 44 | `test_44_rai_integration` | RAI [0.0, 1.0] in result |
| 45 | `test_45_awe_integration` | AWE status in result |
| 46 | `test_46_explanation_integration` | Explanation factors + rationale |
| 47 | `test_47_alert_integration` | AlertEvent severity + state + explanation_id |
| 48 | `test_48_learning_integration` | Learning proposals site_id match |
| 49 | `test_49_pipeline_status_classification` | COMPLETE, INSUFFICIENT_DATA, PARTIAL |
| 50 | `test_50_full_traceability` | Observation UUIDs in explanation trace |
| 51 | `test_51_determinism` | Same inputs → same outputs (2 runs) |
| 52 | `test_52_observation_immutability` | No pipeline fields on Observation |
| 53 | `test_53_no_risk_score_on_pipeline_result` | No risk_score field |
| 54 | `test_54_no_hazard_score_on_pipeline_result` | No hazard_score field |
| 55 | `test_55_no_probability_on_pipeline_result` | No probability/flood_probability |
| 56 | `test_56_no_new_ml_logic_in_orchestrator` | No sklearn/torch in orchestrator AST |
| 57 | `test_57_ast_isolation_pipeline_dir` | Zero forbidden imports in engine/pipeline/ |
| 58 | `test_58_api_evaluate_endpoint_returns_http_200` | POST /evaluate Phase 8 fields in JSON |
| 59 | `test_59_failure_isolation` | Invalid state string → FAILED, counts preserved |
| 60 | `test_60_recovery_sequence` | S2 → S1/S0 de-escalation |
| 61 | `test_61_learning_proposal_lineage` | Proposal site, status, UUIDs |
| 62 | `test_62_end_to_end_multi_sensor_worsening` | Multi-sensor anomaly → elevated state + CRITICAL alert |

### Phase 8 Demonstration

```powershell
.venv\Scripts\python backend/tests/demo_phase_8.py
```

Runs 5 scenarios (66 assertions) with zero external dependencies.
