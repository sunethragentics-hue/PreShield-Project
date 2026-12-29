# PRE-SHIELD Experimental Results and Benchmark Inventory

> **Document Type**: Empirical Verification & Benchmark Log  
> **System**: PRE-SHIELD (Predictive Self-Learning Pre-Disaster State & Action-Window System)  
> **Evaluation Date**: October 2026  
> **Status**: Completed & Verified  

---

## 1. Test Environment Specification

All experiments and automated test suites were executed on the following host environment:

| Specification Parameter | Value | Verification Method |
|---|---|---|
| **Operating System** | Microsoft Windows (x86_64) | `platform.platform()` |
| **Python Runtime** | Python 3.13.15 (64-bit, MSC v.1944) | `sys.version` |
| **Node.js Runtime** | Node.js v22.20.0 | `node -v` |
| **Git Working Tree** | Clean working tree, HEAD revision | `git rev-parse HEAD` |
| **Pytest Framework** | pytest 9.1.1 | `pytest --version` |
| **FastAPI** | 0.135.1 | `pip show fastapi` |
| **Pydantic** | 2.12.5 | `pip show pydantic` |
| **SQLAlchemy** | 2.0.48 | `pip show sqlalchemy` |
| **Uvicorn** | 0.41.0 | `pip show uvicorn` |
| **HTTPX** | 0.28.1 | `pip show httpx` |
| **Matplotlib** | 3.11.2 | `pip show matplotlib` |
| **Python-docx** | 1.2.0 | `pip show python-docx` |

---

## 2. Automated Test Suite Execution

### 2.1 Overall Suite Execution

The complete PRE-SHIELD automated test suite was executed via the project virtual environment:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

**Result Summary**:
- **Total Tests Collected**: 622
- **Passed**: 622 (100.0%)
- **Failed**: 0
- **Skipped**: 0
- **Warnings**: 1 (`StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated`)
- **Total Suite Execution Time**: **1.98 seconds**

### 2.2 Test Suite Breakdown by Functional Subsystem

| Test File | Test Count | Target Subsystem / Architectural Responsibility |
|---|---|---|
| `test_pipeline.py` | 62 | End-to-end analytical pipeline integration, inputs/outputs, error trapping |
| `test_replay.py` | 47 | Scenario runner, trajectory matching, forbidden intelligence field validator |
| `test_observability.py` | 45 | Execution traces, per-stage durations, credential sanitization, hashing |
| `test_multidisaster.py` | 34 | Multi-hazard domain support (Flood, Landslide, Earthquake models) |
| `test_explanation.py` | 28 | Causal factor graph assembly, human-readable rationale synthesis |
| `test_anomaly_engine.py` | 24 | Z-score statistical evaluation, cutoff thresholds, edge conditions |
| `test_state_classifier.py` | 20 | Multi-sensor rule matching for hazard states S0 through S5 |
| `test_observation.py` | 20 | Canonical observation contract, schema validation, serialization |
| `test_temporal_features.py` | 20 | Rate of change calculation, trend direction classification (RISING/FALLING/STABLE) |
| `test_rai.py` | 19 | RAI component weights, clamping to [0, 1], confidence scoring |
| `test_alert_builder.py` | 18 | Alert event generation, severity mapping (INFO, WARNING, CRITICAL) |
| `test_scenarios.py` | 17 | Deterministic scenario generation, coordinate-based UUID5 stability |
| `test_evidence_aggregation.py` | 15 | Cross-sensor evidence matrix assembly, coverage ratios |
| `test_state_transitions.py` | 15 | Formal single-step transition invariant enforcement (Δ ≤ 1) |
| `test_state_engine.py` | 15 | State engine orchestration, transition boundary evaluation |
| `test_awe.py` | 13 | Action window formula, compression factor, status gating |
| `test_simulator.py` | 12 | Synthetic sensor observation generators |
| `test_quality_engine.py` | 12 | Quality evaluator (VALID, DEGRADED, INVALID classification) |
| `test_decision_api.py` | 12 | Decision evaluation REST endpoints (/api/v1/decision/evaluate) |
| `test_ingestion_api.py` | 12 | Observation ingestion REST endpoints (single & batch) |
| `test_learning_eligibility.py` | 12 | Conservative gating (VALID + |z| < 1.0) for baseline updates |
| `test_baseline_proposal.py` | 12 | Welford/Chan incremental proposal generation |
| `test_baseline_engine.py` | 11 | Historical baseline profile calculation, mean/std stability |
| `test_incremental_baseline.py` | 11 | Numerical stability of parallel sum of squares formulation |
| `test_simulator_http.py` | 11 | Simulated telemetry adapter HTTP transmission |
| `test_alert_models.py` | 10 | Alert schemas, frozen Pydantic contracts |
| `test_alert_dispatch.py` | 9 | Alert dispatch decoupling and channel isolation |
| `test_alert_suppression.py` | 8 | Cooldown window suppression, deduplication hash matching |
| `test_alert_isolation.py` | 8 | Clean decoupling between alerts and state computation |
| `test_baseline_versioning.py` | 8 | Semantic versioning of baseline profiles (v1 -> v2) |
| `test_learning_isolation.py` | 8 | Isolation between proposal generation and production baselines |
| `test_baseline_approval.py` | 7 | Two-phase human approval workflow |
| `test_dashboard.py` | 7 | Web dashboard API integration and response formatting |
| `test_alert_policy.py` | 7 | Policy evaluation for site-specific thresholds |
| `test_learning_api.py` | 6 | Learning proposal and approval REST endpoints |
| `test_learning_persistence.py` | 6 | Baseline profile serialization and retrieval |
| `test_state_api.py` | 6 | State evaluation REST endpoints |
| `test_repository.py` | 6 | In-memory and SQLite repository implementations |
| `test_alert_api.py` | 6 | Alert query and history REST endpoints |
| `test_api.py` | 3 | Core service health, ping, and root API routes |
| **Total** | **622** | **Full System Coverage Across All 13 Pipeline Stages** |

---

## 3. Deterministic Scenario Replay Experiments

All 5 canonical scenarios defined in `engine.replay.scenarios.ScenarioFactory` were executed against the full analytical pipeline orchestrator (`PREShieldPipeline`) and the scenario replay runner (`ScenarioReplayRunner`).

### 3.1 Scenario 1: NORMAL (Stable Baseline Conditions)
- **Objective**: Verify that normal telemetry within historical baseline limits produces S0, zero anomalies, zero alerts, and full baseline learning eligibility.
- **Total Steps**: 3 (5-minute simulation increments)
- **Observed State Trajectory**: `['S0', 'S0', 'S0']`
- **Replay Runner Total Duration**: **10.33 ms**
- **Trajectory Validation**: Passed (0 errors)

#### Step-by-Step Telemetry and Analytical Metrics:
| Step | Simulated Time | Total Obs | Valid Obs | Coverage | State | Anomalies | RAI Score | AWE Window | Alert Severity | Learning Proposals | Latency |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 0 | 00:05:00 UTC | 9 | 9 | 1.000 | **S0** | 0 | 0.2500 | *N/A* | INFO | 3 | 1.15 ms |
| 1 | 00:10:00 UTC | 9 | 9 | 1.000 | **S0** | 0 | 0.2500 | *N/A* | INFO | 3 | 0.94 ms |
| 2 | 00:15:00 UTC | 9 | 9 | 1.000 | **S0** | 0 | 0.2500 | *N/A* | INFO | 3 | 0.99 ms |

*Observation*: All telemetry observations satisfied $|z| < 2.0$. RAI score remained at the minimum non-escalated baseline level (0.2500). Action Window Estimation was gated as `NOT_APPLICABLE` because state S0 represents normal conditions requiring no pre-disaster intervention.

---

### 3.2 Scenario 2: ESCALATING (Multi-Sensor Developing Flood)
- **Objective**: Demonstrate multi-sensor worsening resulting in strictly single-step escalation ($S1 \rightarrow S2 \rightarrow S3 \rightarrow S4 \rightarrow S5$), progressive RAI elevation, AWE window compression, and alert severity escalation.
- **Total Steps**: 5 (5-minute simulation increments)
- **Observed State Trajectory**: `['S1', 'S2', 'S3', 'S4', 'S5']`
- **Replay Runner Total Duration**: **5.42 ms**
- **Trajectory Validation**: Passed (0 errors, 0 multi-step jumps)

#### Step-by-Step Telemetry and Analytical Metrics:
| Step | Simulated Time | Total Obs | Valid Obs | Coverage | State | Anomalous Channels | Anomaly Count | RAI Score | AWE Window | Alert Severity | Latency |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 0 | 00:05:00 UTC | 7 | 7 | 1.000 | **S1** | None (1 rising) | 0 | 0.3733 | **97.60 min** | INFO | 1.20 ms |
| 1 | 00:10:00 UTC | 6 | 6 | 1.000 | **S2** | None (2 rising) | 0 | 0.4967 | **67.65 min** | WARNING | 0.98 ms |
| 2 | 00:15:00 UTC | 6 | 6 | 1.000 | **S3** | Rainfall, Water Level | 4 | 0.7400 | **37.80 min** | WARNING | 0.95 ms |
| 3 | 00:20:00 UTC | 6 | 6 | 1.000 | **S4** | Rain, Water, Soil | 6 | 0.7567 | **18.65 min** | CRITICAL | 0.82 ms |
| 4 | 00:25:00 UTC | 6 | 6 | 1.000 | **S5** | All 3 anomalous + strong rate | 6 | 0.8800 | **8.40 min** | CRITICAL | 1.14 ms |

*Analytical Findings*:
1. **Strictly Single-Step Escalation**: Transitions strictly followed $S0 \rightarrow S1 \rightarrow S2 \rightarrow S3 \rightarrow S4 \rightarrow S5$. No transition violated $\Delta \le 1$.
2. **RAI Dynamic Range**: The synthetic RAI score climbed monotonically from 0.3733 (Advisory) to 0.8800 (Critical), driven by the progressive increase in anomalous channel count and state index.
3. **AWE Monotonic Compression**: The estimated action window shortened monotonically from 97.60 minutes at S1 to 8.40 minutes at S5, reflecting the compounding effect of smaller base windows ($120 \rightarrow 15$ min) and higher RAI compression factors ($1 - 0.5 \cdot \text{RAI}$).

---

### 3.3 Scenario 3: RECOVERING (Controlled Post-Disaster De-escalation)
- **Objective**: Verify that receding telemetry values produce single-step de-escalation ($S2 \rightarrow S1 \rightarrow S0$) without state hysteresis deadlock.
- **Total Steps**: 3 (5-minute simulation increments)
- **Observed State Trajectory**: `['S2', 'S1', 'S0']`
- **Replay Runner Total Duration**: **5.93 ms**
- **Trajectory Validation**: Passed (0 errors)

#### Step-by-Step Telemetry and Analytical Metrics:
| Step | Simulated Time | Total Obs | Valid Obs | Coverage | State | Anomalous Channels | Anomaly Count | RAI Score | AWE Window | Alert Severity | Latency |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 0 | 00:05:00 UTC | 6 | 6 | 1.000 | **S2** | None (2 channels receding/rising) | 0 | 0.4967 | **67.65 min** | WARNING | 0.87 ms |
| 1 | 00:10:00 UTC | 6 | 6 | 1.000 | **S1** | Water Level only | 2 | 0.3500 | **99.00 min** | INFO | 0.81 ms |
| 2 | 00:15:00 UTC | 6 | 6 | 1.000 | **S0** | None | 0 | 0.2500 | *N/A* | INFO | 0.79 ms |

*Observation*: As parameters receded, the state de-escalated smoothly by exactly one level per evaluation cycle. When the system returned to S0, the AWE indicator cleanly transitioned to `NOT_APPLICABLE`.

---

### 3.4 Scenario 4: SENSOR_DEGRADED (Telemetry Quality Fault Injection)
- **Objective**: Verify the data quality evaluation stage by injecting out-of-range and high-rate telemetry into active sensor channels.
- **Total Steps**: 3
- **Observed State Trajectory**: `['S0', 'S0', 'S0']`
- **Replay Runner Total Duration**: **3.25 ms**
- **Trajectory Validation**: Passed (0 errors)

#### Step-by-Step Telemetry and Analytical Metrics:
| Step | Total Obs | Valid Obs | Degraded Obs | Coverage Ratio | Confidence | State | RAI Score | Trace Audit Diagnostic |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| 0 | 6 | 4 | 2 | 0.667 | 0.833 | **S0** | 0.1667 | *Evidence coverage (0.67) is below minimum threshold (0.67); assessment is constrained by partial observability.* |
| 1 | 6 | 4 | 2 | 0.667 | 0.833 | **S0** | 0.1667 | *Assessment constrained by partial observability.* |
| 2 | 6 | 4 | 2 | 0.667 | 0.833 | **S0** | 0.1667 | *Assessment constrained by partial observability.* |

*Observation*: Out of 6 raw observations, 2 were classified as `DEGRADED` (soil moisture failed plausibility range checks). The effective coverage ratio dropped to $2/3 = 0.667$. The state machine refused to trigger false escalations on degraded data, clamping RAI to 0.1667 and reducing confidence to 0.833.

---

### 3.5 Scenario 5: SENSOR_MISSING (Channel Omission Fault Injection)
- **Objective**: Verify pipeline behavior when an entire physical telemetry channel (soil moisture) is dropped from the transmission payload.
- **Total Steps**: 3
- **Observed State Trajectory**: `['S0', 'S0', 'S0']`
- **Replay Runner Total Duration**: **4.40 ms**
- **Trajectory Validation**: Passed (0 errors)

#### Step-by-Step Telemetry and Analytical Metrics:
| Step | Total Obs | Valid Obs | Coverage Ratio | Confidence | State | RAI Score | Pipeline Latency |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 0 | 4 | 4 | 0.667 (2/3 channels) | 0.833 | **S0** | 0.1667 | 0.78 ms |
| 1 | 4 | 4 | 0.667 (2/3 channels) | 0.833 | **S0** | 0.1667 | 0.97 ms |
| 2 | 4 | 4 | 0.667 (2/3 channels) | 0.833 | **S0** | 0.1667 | 1.86 ms |

*Observation*: The missing channel reduced evidence coverage to 0.667. The pipeline executed to completion without unhandled exceptions or data schema violations.

---

## 4. Latency and Throughput Benchmarks

Computational performance was evaluated over repeated executions of the 13-stage analytical pipeline:

| Execution Scope | Sample Size | Mean Latency | Median Latency | Min Latency | Max Latency |
|---|:---:|:---:|:---:|:---:|:---:|
| **Single Pipeline Run (per step)** | 17 steps | 1.05 ms | 0.98 ms | 0.78 ms | 1.93 ms |
| **Complete Replay Execution (Scenario)** | 5 scenarios | 5.86 ms | 5.42 ms | 3.25 ms | 10.33 ms |
| **Complete Test Suite (622 tests)** | 1 full run | 1,980 ms | — | — | — |

*Key Benchmark Insight*: Average execution latency for an end-to-end analytical evaluation across all 13 stages is approximately **1.05 milliseconds**, demonstrating that the pure-Python, zero-I/O analytical core is well within the requirements for sub-second edge or cloud event-driven processing.

---

## 5. Unexecuted Experiments and Missing Empirical Data

To maintain scientific rigor and academic integrity, the following experimental investigations are explicitly identified as **unexecuted** within the current software repository:

1. **Real-World Historical Flood Telemetry Validation**:
   - *Status*: **Unexecuted**.
   - *Reason*: The repository does not currently include historical gauge records from real flood events (e.g., USGS, Copernicus EMS, or national meteorological agencies).
   - *Required Action Before Submission*: Ingest at least 2 real-world labelled flood events and evaluate state escalation lead times against actual recorded flood hydrographs.

2. **Physical IoT Sensor Field Deployment and Wireless Telemetry**:
   - *Status*: **Unexecuted**.
   - *Reason*: Telemetry is evaluated using synthetic scenario generators and HTTP loopback clients. No physical LoRaWAN, NB-IoT, or MQTT field transceivers were deployed or evaluated under hardware-induced packet loss.
   - *Required Action*: Deploy prototype hardware sensor nodes at a river monitoring site to measure physical communication latency, packet loss rates, and battery life.

3. **Benchmarking Against Formal Hydrological Models**:
   - *Status*: **Unexecuted**.
   - *Reason*: No comparative simulation was run against physical hydrological simulators (e.g., HEC-HMS, MIKE 11, or EPA-SWMM).
   - *Required Action*: Benchmark PRE-SHIELD's S0–S5 state classifications against output hydrographs generated by a calibrated HEC-HMS catchment model.

4. **Multi-Year Concept Drift and Seasonal Baseline Shift**:
   - *Status*: **Unexecuted**.
   - *Reason*: Current baseline adaptation tests evaluate 1–10 incremental observations rather than continuous multi-seasonal data streams.
   - *Required Action*: Run multi-month continuous data simulations to verify that Welford/Chan updates maintain numerical stability and do not suffer from slow baseline creep during prolonged seasonal droughts or wet seasons.
