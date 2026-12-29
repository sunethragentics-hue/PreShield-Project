# Phase 10: Prototype Validation, Scenario Replay & End-to-End Demonstration Layer

> **Prototype Disclaimer**: Phase 10 is a software-only demonstration, replay, and validation framework. It does **NOT** constitute real-world flood forecasting, emergency decision-making, evacuation authorization, or public alerting. All scenarios operate on controlled synthetic telemetry for software state machine and pipeline validation.

---

## 1. Overview and Purpose

PRE-SHIELD combines multiple deterministic analytical engines (Quality, Baseline, Anomaly, Temporal Features, Multi-Sensor Evidence, State Classification, RAI, AWE, Decision Explanation, Alert Routing, Continuous Learning Proposals, and Observability Tracing).

**Phase 10 introduces the Scenario Replay and Demonstration Layer**, enabling multi-step synthetic telemetry sequences to be executed through the complete PRE-SHIELD pipeline in-memory with deterministic validation of state trajectories, alerting behaviors, and audit trails.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Phase 10 Replay Architecture                    │
│                                                                        │
│   ScenarioFactory                                                      │
│    ├── NORMAL (3 steps, S0->S0->S0)                                    │
│    ├── ESCALATING (5 steps, S1->S2->S3->S4->S5)                        │
│    ├── RECOVERING (3 steps, S2->S1->S0)                                │
│    ├── SENSOR_DEGRADED (3 steps, quality=0.50)                         │
│    └── SENSOR_MISSING (3 steps, omitted soil channel)                 │
│                          │                                             │
│                          ▼ ReplayStep Sequence                         │
│   ScenarioReplayRunner                                                 │
│    │                                                                   │
│    │   For each step:                                                  │
│    │   ┌───────────────────────────────────────────────────────────┐   │
│    │   │ PREShieldPipeline.run(                                    │   │
│    │   │   observations, baselines, window_start, window_end,       │   │
│    │   │   previous_state=current_state                            │   │
│    │   │ )                                                         │   │
│    │   │  ├── Phase 1: QualityEvaluator                            │   │
│    │   │  ├── Phase 2: AnomalyDetector                             │   │
│    │   │  ├── Phase 3: TemporalFeatureBuilder                      │   │
│    │   │  ├── Phase 4: EvidenceAggregator                          │   │
│    │   │  ├── Phase 4E: StateEngine & TransitionValidator          │   │
│    │   │  ├── Phase 5: RAICalculator & AWEEstimator                │   │
│    │   │  ├── Phase 5: DecisionExplanationBuilder                  │   │
│    │   │  ├── Phase 6: AlertService & Dispatch                     │   │
│    │   │  ├── Phase 7: Controlled Learning Engine                  │   │
│    │   │  └── Phase 9: PipelineTracer & Run Audit Trace            │   │
│    │   └───────────────────────────────────────────────────────────┘   │
│    │                                                                   │
│    ▼                                                                   │
│   ReplayValidator ──► Field Hygiene & State Trajectory Validation      │
│    │                                                                   │
│    ▼                                                                   │
│   ReplayResult (Immutable, Frozen Pydantic Model)                      │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Architectural Boundaries & Guarantees

Phase 10 strictly adheres to all architectural constraints:

- **Software-Only & In-Memory**: Zero database writes, zero external network requests, zero hardware/IoT/MQTT dependencies.
- **Zero New Intelligence**: Does not invent risk scores, flood probabilities, evacuation commands, or hazard thresholds.
- **Canonical Model Immutability**: `backend/app/models/observation.py` remains 100% byte-for-byte unchanged.
- **Strict AST Isolation**: `engine/replay/` imports only canonical models and pipeline orchestrators. Forbidden dependencies (`sqlalchemy`, `psycopg`, `requests`, `httpx`, `fastapi`, `simulator`) are prohibited.
- **100% Determinism**: Same scenario input produces identical run IDs, trace correlations, state trajectories, and validation outcomes.

---

## 3. Supported Scenarios

| Scenario Type | Steps | Expected Trajectory | Description |
| :--- | :---: | :--- | :--- |
| `NORMAL` | 3 | `S0 -> S0 -> S0` | Stable baseline telemetry near historical means with zero anomalies. |
| `ESCALATING` | 5 | `S1 -> S2 -> S3 -> S4 -> S5` | Multi-sensor worsening validating single-step escalation rules. |
| `RECOVERING` | 3 | `S2 -> S1 -> S0` | Receding telemetry validating single-step de-escalation rules. |
| `SENSOR_DEGRADED` | 3 | `S0 -> S0 -> S0` | Telemetry with `quality_score=0.50` verifying robust partial quality handling. |
| `SENSOR_MISSING` | 3 | `S0 -> S0 -> S0` | Omitted `soil_moisture` verifying coverage ratio handling ($2/3 = 0.67$). |

### Scenario 1: NORMAL
- **Rainfall**: 8.0 mm/hr ($z = 0.0$)
- **Water Level**: 1.0 m ($z = 0.0$)
- **Soil Moisture**: 35.0% ($z = 0.0$)
- **Outcome**: State `S0`, 0 anomalies, all observations `QualityStatus.VALID`.

### Scenario 2: ESCALATING
- **Step 1 ($S1$)**: Single channel rising (Rainfall 8.0 $\to$ 8.3 mm/hr), early deviation.
- **Step 2 ($S2$)**: Two channels rising (Rainfall 8.3 $\to$ 8.8, Water Level 1.0 $\to$ 1.08 m).
- **Step 3 ($S3$)**: 3 channels rising with 2 anomalies (Rainfall 11.5 $\to$ 11.7, Water 1.45 $\to$ 1.47, Soil 35.0 $\to$ 35.2).
- **Step 4 ($S4$)**: 3 channels anomalous with 2 rising (Rainfall 14.0 $\to$ 16.0, Water 1.8 $\to$ 2.2, Soil 44.0 stable).
- **Step 5 ($S5$)**: All 3 anomalous, all 3 rising with elevated rates (Rainfall 20.0 $\to$ 26.0, Water 2.5 $\to$ 3.0, Soil 45.0 $\to$ 50.0).

### Scenario 3: RECOVERING
- **Step 1 ($S2$)**: Multiple rising indicators (Rainfall 8.2 $\to$ 8.7, Water 1.0 $\to$ 1.06).
- **Step 2 ($S1$)**: Rainfall normalized, water receding but still anomalous (Water 1.45 $\to$ 1.42 m).
- **Step 3 ($S0$)**: All telemetry returned to baseline means (Rain 8.0, Water 1.0, Soil 35.0).

### Scenario 4: SENSOR_DEGRADED
- Telemetry submitted with degraded quality (`quality_score=0.50`).
- QualityEvaluator flags records as `QualityStatus.DEGRADED`.
- Pipeline finishes cleanly with `PipelineStatus.PARTIAL` and complete audit trail.

### Scenario 5: SENSOR_MISSING
- Telemetry channel for `soil_moisture` is omitted.
- EvidenceAggregator records `coverage_ratio = 0.67` ($2/3$).
- Pipeline executes with partial observability without unhandled exceptions.

---

## 4. API Endpoints

### `POST /api/v1/replay/run`
Executes a scenario replay in-memory and returns structured validation results.

**Request Schema**:
```json
{
  "scenario_type": "ESCALATING",
  "site_id": "site-01",
  "start_time": "2026-01-01T00:00:00Z"
}
```

**Response Schema (`ReplayResult`)**:
```json
{
  "replay_id": "8f309990-281b-51fc-8c94-0cfce4e768e1",
  "scenario_type": "ESCALATING",
  "site_id": "site-01",
  "total_steps": 5,
  "successful_steps": 5,
  "failed_steps": 0,
  "states_observed": ["S1", "S2", "S3", "S4", "S5"],
  "final_state": "S5",
  "run_ids": [
    "b8f88214-9fa0-45eb-92c4-118836ff70ff",
    "4d5a9d68-d069-4ae5-bf15-998ca575cb27",
    "b3900b14-878f-4a0b-8d76-57434ce3cfa3",
    "a6501a35-feae-4f76-8fe7-080ca3dbdfad",
    "4993175c-f17e-4007-9ec9-923f7903ee55"
  ],
  "trace_ids": [
    "b8f88214-9fa0-45eb-92c4-118836ff70ff",
    "4d5a9d68-d069-4ae5-bf15-998ca575cb27",
    "b3900b14-878f-4a0b-8d76-57434ce3cfa3",
    "a6501a35-feae-4f76-8fe7-080ca3dbdfad",
    "4993175c-f17e-4007-9ec9-923f7903ee55"
  ],
  "alerts_triggered": 5,
  "alerts_generated": 5,
  "learning_proposals_generated": 15,
  "duration_ms": 2.45,
  "overall_status": "COMPLETED",
  "validation_passed": true,
  "validation_errors": [],
  "created_at": "2026-09-18T07:00:00Z"
}
```

### `GET /api/v1/replay/scenarios`
Returns descriptions and step counts of all available scenario templates.

---

## 5. Verification and Demonstration

### Run Acceptance Tests
```bash
pytest backend/tests/test_replay.py -v
```
*Validates 42 acceptance criteria across all scenarios, validators, and endpoints.*

### Run Deterministic Demonstration
```bash
python backend/tests/demo_phase_10.py
```
*Executes Scenarios A–G with 55 deterministic pass/fail assertions, field hygiene checks, AST verification, and a formatted summary table.*
