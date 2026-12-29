# PRE-SHIELD Implementation Evidence Inventory

> **Purpose**: This document provides a source-file-level evidence map for every significant implementation claim made in the PRE-SHIELD research manuscript. Each entry records: what the feature does, which files implement it, the algorithm or design rule used, inputs and outputs, how it is tested, what evidence demonstrates that it works, and what remains unverified.

---

## 1. Canonical Observation Model

| Aspect | Detail |
|---|---|
| **What it does** | Defines a standardised, source-agnostic data contract for all sensor telemetry entering the analytical pipeline. |
| **Source files** | `backend/app/models/observation.py` |
| **Algorithm / rule** | Pydantic `BaseModel` with `extra="forbid"`, field validators for finite values, timezone-aware timestamps, and non-empty `sensor_id`. |
| **Inputs** | Raw JSON payloads from simulators or IoT adapters. |
| **Outputs** | Validated `Observation` instances with UUID, timestamp, site_id, parameter, value, unit, quality_score, reliability_score, coordinates. |
| **Tests** | `backend/tests/test_observation.py` (schema validation); `backend/tests/test_ingestion_api.py` (single + batch API). |
| **Evidence** | 622 tests pass (verified 2026-10-14). Model is byte-for-byte unchanged across all 10 phases per README. |
| **Unverified** | No real IoT sensor payloads have been validated against this contract. |

---

## 2. Data Quality Evaluation Engine

| Aspect | Detail |
|---|---|
| **What it does** | Classifies each observation as VALID, DEGRADED, or INVALID based on structural and numerical hygiene rules. |
| **Source files** | `engine/quality/evaluator.py`, `engine/quality/models.py` |
| **Algorithm / rule** | Rule A: quality_score ∈ [0,1]; Rule B: reliability_score ∈ [0,1]; Rule C: value finite; Rule D: valid datetime; Rule E/F: supported parameter and unit match; Rule G: coordinate bounds; Degraded threshold: score < 0.80. |
| **Inputs** | Single `Observation` instance. |
| **Outputs** | `QualityAssessment` (frozen Pydantic model with `extra="forbid"`). |
| **Tests** | `backend/tests/test_quality_engine.py`. |
| **Evidence** | All quality tests pass. QualityEvaluator is a pure classmethod with zero database or network dependencies. |
| **Unverified** | Threshold 0.80 is a synthetic prototype value; not calibrated against real sensor degradation patterns. |

---

## 3. Historical Baseline Profiling

| Aspect | Detail |
|---|---|
| **What it does** | Computes per-parameter descriptive statistical profiles (mean, population σ, min, max, sample count) from VALID observations. |
| **Source files** | `engine/baseline/builder.py`, `engine/baseline/models.py`, `engine/baseline/service.py` |
| **Algorithm / rule** | Population standard deviation: σ = sqrt(Σ(xᵢ − μ)² / N). Only VALID observations included (quality gate applied). |
| **Inputs** | List of `Observation` instances for a (site_id, parameter) pair. |
| **Outputs** | `BaselineProfile` with profile_id, site_id, parameter, sample_count, mean, standard_deviation, minimum, maximum, start_time, end_time. |
| **Tests** | `backend/tests/test_baseline_engine.py` (15 tests covering count, mean, σ, min, max, time bounds, quality gate, determinism, API). |
| **Evidence** | All tests pass. Builder excludes INVALID and DEGRADED observations per quality gate. |
| **Unverified** | Population σ used instead of sample σ; appropriateness for small samples not formally evaluated. |

---

## 4. Statistical Anomaly Detection (Z-Score)

| Aspect | Detail |
|---|---|
| **What it does** | Evaluates mathematical deviation of an observation value from its historical baseline using z-score. |
| **Source files** | `engine/anomaly/detector.py`, `engine/anomaly/models.py` |
| **Algorithm / rule** | z = (x − μ) / σ. Default threshold: |z| ≥ 2.0 → ANOMALOUS. Zero σ handled: exact match → NORMAL, any deviation → ANOMALOUS (z=None). Quality gate precedes anomaly calculation. |
| **Inputs** | `Observation` + optional `BaselineProfile`. |
| **Outputs** | `AnomalyAssessment` with observation_id, site_id, parameter, status (NORMAL/ANOMALOUS/INSUFFICIENT_BASELINE/INSUFFICIENT_QUALITY), value, baseline_mean, baseline_σ, deviation, z_score, reasons. |
| **Tests** | `backend/tests/test_anomaly_engine.py`. |
| **Evidence** | All tests pass. Detector is pure computational with zero DB dependencies. |
| **Unverified** | z=2.0 threshold is synthetic; not calibrated to real flood event distributions. |

---

## 5. Temporal Feature Extraction

| Aspect | Detail |
|---|---|
| **What it does** | Computes trend direction (RISING/FALLING/STABLE/INSUFFICIENT_DATA), rate of change per minute, anomaly ratio, and descriptive statistics from time-windowed observations. |
| **Source files** | `engine/features/temporal.py`, `engine/features/models.py` |
| **Algorithm / rule** | change = latest_value − first_value. RISING if change > tolerance (0.01), FALLING if < −tolerance, STABLE otherwise. rate_of_change = change / elapsed_minutes. Quality gate: only VALID observations included. |
| **Inputs** | List of `Observation`, optional list of `AnomalyAssessment`, site_id, parameter, start_time, end_time. |
| **Outputs** | `TemporalFeature` with sample_count, latest_value, first_value, mean, min, max, absolute_change, rate_of_change, trend_direction, anomaly_count, anomaly_ratio. |
| **Tests** | `backend/tests/test_temporal_features.py` (20 tests). |
| **Evidence** | All 20 tests pass. Covers rising, falling, stable, insufficient data, invalid/degraded exclusion, time window filtering, determinism. |
| **Unverified** | Trend detection is first-vs-last linear comparison; not a regression or smoothed trend. |

---

## 6. Multi-Sensor Evidence Aggregation

| Aspect | Detail |
|---|---|
| **What it does** | Synthesises temporal features across rainfall, water_level, and soil_moisture into an integrated EvidenceSnapshot with coverage ratio, anomaly counts, and anomalous/missing parameter lists. |
| **Source files** | `engine/features/evidence.py` |
| **Algorithm / rule** | coverage_ratio = len(available_parameters) / 3. Parameters with sample_count = 0 classified as missing. Anomalous parameters identified by anomaly_count > 0. |
| **Inputs** | List of `Observation`, optional `AnomalyAssessment`, site_id, timestamp, optional start_time. |
| **Outputs** | `EvidenceSnapshot` (frozen, extra="forbid") with per-parameter TemporalFeature, available/missing parameters, coverage_ratio, anomaly_count, anomalous_parameters. |
| **Tests** | `backend/tests/test_evidence_aggregation.py` (15 tests). |
| **Evidence** | All tests pass. No risk_score, hazard_state, or alert_level fields exist on EvidenceSnapshot (verified by AST inspection tests). |
| **Unverified** | Evidence aggregation uses equal implicit weighting; no uncertainty propagation across parameters. |

---

## 7. S0–S5 State Classification

| Aspect | Detail |
|---|---|
| **What it does** | Deterministically classifies multi-sensor evidence into hazard states S0 through S5 using rule-based cascade evaluation. |
| **Source files** | `engine/state/classifier.py`, `engine/state/config.py`, `engine/state/models.py` |
| **Algorithm / rule** | Top-down evaluation from S5 to S0. S5: coverage=1.0, 3 anomalous, 3 rising, strong rates. S4: 3 anomalous OR ≥2 anomalous with 3 rising and strong rates. S3: ≥3 rising with ≥2 anomalous, or ≥2 anomalous with ≥2 rising and strong rates. S2: ≥2 rising OR ≥2 anomalous. S1: ≥1 anomalous OR ≥1 rising. S0: everything else. Configurable thresholds via `StateConfig`. |
| **Inputs** | `EvidenceSnapshot`, optional `AnomalyAssessment` list. |
| **Outputs** | Tuple of (StateLevel, list[str] supporting reasons). |
| **Tests** | `backend/tests/test_state_classifier.py` (35 tests), `backend/tests/test_state_engine.py` (15 tests). |
| **Evidence** | All tests pass. No alert_level, action_window, or RAI/AWE fields in StateAssessment. |
| **Unverified** | Rule thresholds are synthetic prototype values. |

---

## 8. State Transition Validation

| Aspect | Detail |
|---|---|
| **What it does** | Enforces single-step escalation and de-escalation between adjacent states. Multi-step jumps raise `StateTransitionError`. |
| **Source files** | `engine/state/transitions.py` |
| **Algorithm / rule** | Allowed transitions: S0↔S1, S1↔S2, S2↔S3, S3↔S4, S4↔S5. Initial state (None) can transition to any state. |
| **Inputs** | previous_state (StateLevel | None), new_state (StateLevel). |
| **Outputs** | Boolean or raises StateTransitionError. |
| **Tests** | `backend/tests/test_state_transitions.py` (15 tests). |
| **Evidence** | All tests pass. Deterministic validation confirmed. |
| **Unverified** | No hysteresis or persistence timer implemented. |

---

## 9. Risk/Action Intelligence (RAI) Calculator

| Aspect | Detail |
|---|---|
| **What it does** | Computes a synthetic composite score ∈ [0,1] from coverage, anomaly count, rising trend count, and state level. |
| **Source files** | `engine/decision/rai.py`, `engine/decision/models.py` |
| **Algorithm / rule** | RAI = 0.25 × coverage + 0.30 × min(anomaly_count/10, 1) + 0.25 × (rising_count/3) + 0.20 × (state_number/5). Confidence = 0.5 × coverage_ratio + 0.5 × quality_factor (proportion of features with ≥2 samples and valid trend). |
| **Inputs** | `StateAssessment`, `EvidenceSnapshot`. |
| **Outputs** | `RAIAssessment` (frozen, extra="forbid") with rai_score, confidence, component breakdowns, reasons. |
| **Tests** | `backend/tests/test_rai.py`. |
| **Evidence** | All tests pass. Score is deterministic and fully explainable. |
| **Unverified** | Weights (0.25, 0.30, 0.25, 0.20) are hand-selected prototype values; not optimised against labelled events. |

---

## 10. Action Window Estimation (AWE)

| Aspect | Detail |
|---|---|
| **What it does** | Estimates a synthetic action window in minutes based on state level and RAI score. |
| **Source files** | `engine/decision/awe.py`, `engine/decision/models.py` |
| **Algorithm / rule** | Base windows: S1=120, S2=90, S3=60, S4=30, S5=15 minutes. W_est = W_base × (1 − 0.5 × RAI). Clamped to [1, W_base]. S0 → NOT_APPLICABLE. Zero coverage → INSUFFICIENT_EVIDENCE. |
| **Inputs** | `StateAssessment`, `EvidenceSnapshot`, `RAIAssessment`. |
| **Outputs** | `AWEAssessment` (frozen, extra="forbid") with estimated_window_minutes, status (ESTIMATED/INSUFFICIENT_EVIDENCE/NOT_APPLICABLE), reasons. |
| **Tests** | `backend/tests/test_awe.py` (6 tests including clamping, determinism, no emergency fields). |
| **Evidence** | All tests pass. |
| **Unverified** | Base windows and compression factor 0.5 are synthetic. AWE does NOT estimate time to a real flood event. |

---

## 11. Decision Explanation Engine

| Aspect | Detail |
|---|---|
| **What it does** | Assembles structured, human-readable explanation factors from pre-computed pipeline results without recalculation. |
| **Source files** | `engine/explanation/builder.py`, `engine/explanation/models.py` |
| **Algorithm / rule** | Extracts primary_rationale from StateAssessment, rising/falling/stable parameters from EvidenceSnapshot, anomaly channels, RAI score, AWE status. Produces EvidenceTrace with observation UUIDs. |
| **Inputs** | `StateAssessment`, `EvidenceSnapshot`, `RAIAssessment`, `AWEAssessment`. |
| **Outputs** | `DecisionExplanation` with explanation_id, factors, evidence_trace, primary_rationale. |
| **Tests** | `backend/tests/test_explanation.py` (12+ tests). |
| **Evidence** | All tests pass. Builder performs zero recalculation. |
| **Unverified** | Explanation quality not evaluated by human users. |

---

## 12. Alert Orchestration

| Aspect | Detail |
|---|---|
| **What it does** | Translates state assessments to alert events with severity mapping, notification routing, and 15-minute deduplication suppression. |
| **Source files** | `engine/alerts/builder.py`, `engine/alerts/policy.py`, `engine/alerts/suppression.py`, `engine/alerts/dispatcher.py`, `engine/alerts/service.py`, `engine/alerts/models.py` |
| **Algorithm / rule** | S0–S1 → INFO, S2–S3 → WARNING, S4–S5 → CRITICAL. Routing: INFO → [CONSOLE], WARNING → [CONSOLE, EMAIL], CRITICAL → [CONSOLE, EMAIL, SMS]. Suppression: 15-min cooldown for identical (site, state, severity). |
| **Inputs** | `StateAssessment`, `EvidenceSnapshot`, optional `DecisionExplanation`, `RAIAssessment`, `AWEAssessment`. |
| **Outputs** | `AlertEvent` with severity, message, channels, rationale. |
| **Tests** | `backend/tests/test_alert_*.py` (7 test files covering models, builder, policy, suppression, dispatch, API, isolation). |
| **Evidence** | All tests pass. Pure in-memory delivery with zero external providers. |
| **Unverified** | No real notification delivery (Twilio, SendGrid, SNS). |

---

## 13. Adaptive Baseline Learning

| Aspect | Detail |
|---|---|
| **What it does** | Conservative pipeline for updating baseline statistics using eligible (VALID, NORMAL) observations via incremental parallel sum-of-squares. |
| **Source files** | `engine/learning/eligibility.py`, `engine/learning/incremental.py`, `engine/learning/proposal.py`, `engine/learning/approval.py`, `engine/learning/versioning.py`, `engine/learning/service.py`, `engine/learning/models.py` |
| **Algorithm / rule** | Multi-gate eligibility: quality VALID, anomaly NORMAL, chronological ordering. Incremental statistics via Chan's parallel sum-of-squares: M₂_combined = M₂_A + M₂_B + δ² × (n_A × n_B / n_total). Two-phase workflow: PROPOSED → APPROVED. Minimum sample count and deviation limits enforced. |
| **Inputs** | `Observation`, `AnomalyAssessment`, existing `BaselineStatistics`. |
| **Outputs** | `BaselineUpdateProposal`, `BaselineVersion` with parent lineage. |
| **Tests** | `backend/tests/test_learning_*.py` (8 test files covering eligibility, incremental, proposal, approval, versioning, API, persistence, isolation). |
| **Evidence** | All tests pass. Strict AST isolation: zero imports of sqlalchemy, psycopg, fastapi, simulator. |
| **Unverified** | Incremental learning not tested with concept drift or long time horizons. |

---

## 14. Pipeline Orchestration

| Aspect | Detail |
|---|---|
| **What it does** | Coordinates all upstream stages in strict topological order: Quality → Baseline → Anomaly → Features → Evidence → State → RAI → AWE → Explanation → Alert → Learning → Output. |
| **Source files** | `engine/pipeline/orchestrator.py`, `engine/pipeline/models.py`, `engine/pipeline/result.py` |
| **Algorithm / rule** | Sequential stage execution with error isolation. PipelineStatus: COMPLETE, PARTIAL, INSUFFICIENT_DATA, FAILED. Each stage receives outputs from predecessors. |
| **Inputs** | List of `Observation`, list of `BaselineProfile`, site_id, start_time, end_time, optional previous_state. |
| **Outputs** | `PipelineResult` (832-line orchestrator) with all stage assessments, alert_event, learning_proposals, processing_summary, run_id, trace. |
| **Tests** | `backend/tests/test_pipeline.py`. |
| **Evidence** | All tests pass. Pure analytical orchestration with zero database writes or network calls. |
| **Unverified** | 832-line orchestrator complexity; no formal verification of stage ordering. |

---

## 15. Observability, Audit & Run Trace

| Aspect | Detail |
|---|---|
| **What it does** | Tracks 13 deterministic pipeline stages with timestamps, durations (ms), input/output counts, error diagnostics, and data hygiene (credential redaction). |
| **Source files** | `engine/observability/tracer.py`, `engine/observability/models.py`, `engine/observability/repository.py` |
| **Algorithm / rule** | Lifecycle: start_run → start_stage → complete_stage/fail_stage/skip_stage → finish_run. Automatic sanitization of passwords, tokens, API keys, DB URLs from metadata. In-memory repository with zero database writes. |
| **Inputs** | Pipeline run context (site_id, stage identifiers, diagnostics). |
| **Outputs** | `PipelineRunTrace` with list of `AuditEvent`, completed/failed/skipped counts, duration_ms. |
| **Tests** | `backend/tests/test_observability.py` (45 tests). |
| **Evidence** | All 45 tests pass. Credential sanitization regex patterns verified. |
| **Unverified** | In-memory only; no persistent storage. |

---

## 16. Scenario Replay & Validation

| Aspect | Detail |
|---|---|
| **What it does** | Executes deterministic synthetic scenarios (NORMAL, ESCALATING, RECOVERING, SENSOR_DEGRADED, SENSOR_MISSING) through the full pipeline with trajectory validation. |
| **Source files** | `engine/replay/runner.py`, `engine/replay/scenarios.py`, `engine/replay/validator.py`, `engine/replay/models.py` |
| **Algorithm / rule** | Deterministic UUID generation (uuid5). Expected state trajectories defined per scenario. Validator checks: no forbidden intelligence fields, trajectory match, step success counts. |
| **Inputs** | ScenarioType, site_id, optional start_time. |
| **Outputs** | `ReplayResult` with replay_id, states_observed, validation_passed, validation_errors, duration_ms. |
| **Tests** | `backend/tests/test_replay.py` (42 tests). |
| **Evidence** | All 42 tests pass. 5 flood + 4 multi-disaster scenarios. |
| **Unverified** | Scenarios are hand-crafted synthetic data; not derived from real events. |

---

## 17. Virtual Sensor Simulator

| Aspect | Detail |
|---|---|
| **What it does** | Generates synthetic telemetry for 7 flood scenarios (normal, early_anomaly, developing_flood, rapid_escalation, recovery, sensor_failure, conflicting_evidence) via CLI. |
| **Source files** | `simulator/main.py`, `simulator/config.py`, `simulator/sensors/` (base.py, rainfall.py, water_level.py, soil_moisture.py), `simulator/adapters/` (observation_adapter.py, client.py), `simulator/scenarios/` (7 scenario files). |
| **Algorithm / rule** | Per-scenario deterministic value generators with configurable seeds. ObservationAdapter maps RawReading → Canonical Observation. HttpTelemetryClient posts to backend API. |
| **Inputs** | CLI arguments: --scenario, --steps, --seed, --output (console/api). |
| **Outputs** | Canonical Observation JSON (console) or HTTP POST batches (api). |
| **Tests** | `backend/tests/test_simulator.py`, `backend/tests/test_simulator_http.py`, `backend/tests/test_scenarios.py`. |
| **Evidence** | All tests pass. Deterministic seed 42 verified. |
| **Unverified** | Simulator does not model real hydrological processes. |

---

## 18. Web Dashboard (React/TypeScript/Vite)

| Aspect | Detail |
|---|---|
| **What it does** | Interactive dark-mode dashboard visualising state transitions, sensor telemetry, trends, alerts, AWE action windows, learning proposals, and execution traces. |
| **Source files** | `dashboard/` directory (React + TypeScript + Vite). |
| **Tests** | `backend/tests/test_dashboard.py` (7 tests: CORS, pipeline/latest, observations, replay/scenarios, replay/run, observability/runs, canonical observation unmodified). |
| **Evidence** | All 7 dashboard integration tests pass. |
| **Unverified** | No end-to-end UI testing framework (Playwright/Cypress). |

---

## Summary Statistics

| Metric | Value |
|---|---|
| Total test count | 622 |
| Test result | 622 passed, 0 failed |
| Test execution time | ~2.14 seconds |
| Python version | 3.13.15 |
| FastAPI version | 0.141.1 |
| Pydantic version | 2.13.5 |
| SQLAlchemy version | 2.0.54 |
| Operating system | Windows |
| Git commit | No commits yet (initial development) |
| Engine modules | 21 sub-packages |
| Scenario types | 5 flood + 4 multi-disaster |
| Pipeline stages | 13 |
| State levels | S0–S5 (6 levels) |
