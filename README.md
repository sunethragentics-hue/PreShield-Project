# PRE-SHIELD: Predictive Self-Learning Pre-Disaster State & Action-Window System

> **Development Phase**: Phase 10 — Prototype Validation, Scenario Replay & Web Demonstration Layer  
> **Hazard Focus**: Flood (Rainfall, River Water Level, Soil Moisture Saturation)  
> **Telemetry Ingestion**: Simulated / Virtual Data (Physical IoT Sensor integration scheduled for subsequent phases)  
> **Master Reference**: [Comprehensive Phase 1–10 Master Architecture Document](docs/pre_shield_master_architecture.md)

---

## 1. Overview

**PRE-SHIELD** is an early-warning and mitigation lead-time optimization platform designed to forecast pre-disaster state transitions before critical hazard thresholds are breached. By analyzing multi-sensor telemetry, evaluating cross-source evidence, and estimating confidence, PRE-SHIELD calculates precise, actionable intervention windows for emergency responders.

### Analytical Pipeline
```
Canonical Observation
        ↓
Quality Evaluation (engine/quality)
        ↓
    VALID Observation
        ↓
Historical Baseline (engine/baseline)
        ↓
Statistical Deviation (engine/anomaly)
        ↓
Temporal Features (engine/features/temporal)
        ↓
Multi-Sensor Evidence (engine/features/evidence)
        ↓
EvidenceSnapshot (rainfall, water_level, soil_moisture, coverage_ratio)
        ↓
Hazard State Classification S0–S5 (engine/state/classifier)
        ↓
Transition Graph Validation (engine/state/transitions)
        ↓
StateAssessment (engine/state/engine)
        ↓
Risk/Action Intelligence — RAI (engine/decision/rai)
        ↓
Action Window Estimation — AWE (engine/decision/awe)
        ↓
Decision Explanation & Traceability (engine/explanation)
        ↓
Alert & Notification Orchestration (engine/alerts)
        ↓
Adaptive Baseline Learning (engine/learning)
        ↓
Pipeline Result (engine/pipeline)
        ↓
Observability, Audit & Run Trace (engine/observability)
        ↓
Scenario Replay & Prototype Validation (engine/replay)
```

### Prototype Scope
- **Phase 1 (Complete)**: Engineering foundation, FastAPI application, configuration, structured logging, centralized errors, and testing harnesses.
- **Phase 2 (Complete)**: Canonical Observation persistence, PostgreSQL/SQLAlchemy data model (`observations`), repository layer, observation ingestion service, and REST endpoints for single and batch ingestion.
- **Phase 3A (Complete)**: Virtual Sensor Simulator foundation (`simulator/`), virtual rainfall, water level, and soil moisture sensors, observation telemetry adapter, simulation clock, and deterministic NORMAL non-flood scenario.
- **Phase 3B (Complete)**: End-to-end ingestion pipeline connecting the simulator to the backend REST API (`POST /api/v1/observations/batch`) and database persistence using HTTP telemetry transport with zero direct database coupling.
- **Phase 3C (Complete)**: Controlled Flood Scenario Engine providing 7 deterministic synthetic telemetry generators (`normal`, `early_anomaly`, `developing_flood`, `rapid_escalation`, `recovery`, `sensor_failure`, `conflicting_evidence`) via a central scenario registry.
- **Phase 4A.1 (Complete)**: Data Quality + Baseline Foundation:
  - Quality evaluation engine (`engine/quality/`) classifying telemetry into `VALID`, `DEGRADED`, and `INVALID` technical statuses without modifying canonical `Observation`.
  - Historical baseline engine (`engine/baseline/`) calculating parameter-specific descriptive statistical profiles strictly from `VALID` observations.
  - Dedicated baseline persistence table (`baseline_profiles`), repository, and API endpoint (`POST /api/v1/baselines/build`).
- **Phase 4A.2 (Complete)**: Baseline Deviation & Anomaly Detection Foundation:
  - Analytical anomaly detector (`engine/anomaly/`) evaluating mathematical deviation ($z = \frac{x - \mu}{\sigma}$) of valid observations against historical baseline profiles using a configurable synthetic prototype threshold ($|z| \ge 2.0$).
  - Handles zero standard deviation baseline conditions without division by zero.
  - Dedicated `AnomalyAssessment` analytical model maintaining pure contract decoupling.
  - Verification REST API endpoint (`POST /api/v1/anomalies/evaluate`).
- **Phase 4B (Complete)**: Temporal Feature & Multi-Sensor Evidence Foundation:
  - Temporal feature extraction engine (`engine/features/temporal.py`) calculating trend directions (`RISING`, `FALLING`, `STABLE`, `INSUFFICIENT_DATA`), rate of change per minute, and anomaly ratios from valid observations.
  - Multi-sensor evidence aggregator (`engine/features/evidence.py`) synthesizing multi-channel snapshots (`rainfall`, `water_level`, `soil_moisture`), parameter coverage ratios, and descriptive conflicting evidence.
  - Verification REST API endpoint (`POST /api/v1/features/temporal`).
- **Phase 4C (Complete)**: State Transition & Decision Foundation:
  - Hazard state levels (`S0`–`S5`) and immutable `StateAssessment` data model.
  - Deterministic state transition graph enforcing single-step escalation and de-escalation, disallowing multi-step jumps with `StateTransitionError`.
  - Rule-based `StateClassifier` evaluating multi-sensor `EvidenceSnapshot` and `AnomalyAssessment` streams into explainable state assignments with supporting reasons.
  - Pure in-memory `StateEngine` coordinating classification and transition validation.
  - In-memory `StateHistory` tracker for multi-site lifecycle testing and demonstrations.
  - Verification REST API endpoint (`POST /api/v1/state/evaluate`).
- **Phase 4D (Complete)**: RAI/AWE Action-Window Decision Foundation:
  - Pure analytical Risk/Action Intelligence (`engine/decision/rai.py`): Synthetic prototype scoring combining coverage, anomaly counts, rising trends, and discrete state levels into a normalized $[0.0, 1.0]$ score and confidence indicator.
  - Pure analytical Action Window Estimation (`engine/decision/awe.py`): Synthetic prototype time-window estimation mapping discrete states $S1$–$S5$ to base windows ($120, 90, 60, 30, 15$ min) compressed proportionally by RAI score ($W_{\text{base}} \cdot (1 - 0.5 \cdot \text{RAI})$), returning `NOT_APPLICABLE` for $S0$ and `INSUFFICIENT_EVIDENCE` for zero coverage.
  - Verification REST API endpoint (`POST /api/v1/decision/evaluate`).
- **Phase 4E (Complete)**: Decision Explanation & Evidence Traceability Foundation:
  - Pure analytical explanation engine (`engine/explanation/builder.py`) extracting and assembling structured human- and machine-readable factors (`ExplanationFactor`) from already-computed pipeline results without recalculation.
  - Evidence traceability container (`EvidenceTrace`) preserving explicit canonical observation UUIDs and contributing parameter lists.
  - Preserves state machine primary rationale while organizing directional trends, coverage, anomaly channels, RAI scores, and AWE duration estimates.
  - Verification REST API endpoint (`POST /api/v1/explanation/build`).
- **Phase 5 (Complete)**: Analytical Pipeline Orchestration Foundation:
  - Pure analytical orchestration pipeline (`engine/pipeline/orchestrator.py`) executing all upstream stages in strict topological order from raw observations through Quality, Baselines, Anomalies, Features, Evidence, State, RAI, AWE, and Explanation without recalculating internal metrics.
  - Unified result aggregation model (`PipelineResult`) with execution status (`COMPLETE`, `PARTIAL`, `INSUFFICIENT_DATA`, `FAILED`). `SUCCESS` is a backward-compatible alias for `COMPLETE`.
  - Source-agnostic execution with zero database persistence and zero external network calls.
  - Verification REST API endpoint (`POST /api/v1/pipeline/run`).
- **Phase 6 (Complete)**: Alert & Notification Orchestration Foundation:
  - Operational alert builder (`engine/alerts/builder.py`) translating upstream state evaluations ($S0$–$S5$) to deterministic prototype severities ($INFO$, $WARNING$, $CRITICAL$) and structured messages without modifying canonical contracts.
  - Deterministic notification routing policy (`engine/alerts/policy.py`) selecting logical channels (`CONSOLE`, `EMAIL`, `SMS`) in fixed sequence.
  - Operator alert deduplication suppression engine (`engine/alerts/suppression.py`) suppressing duplicate alerts within 15 minutes for identical site, state, and severity conditions.
  - Pure local & in-memory notification delivery orchestrator (`engine/alerts/dispatcher.py`) with zero external notification providers (no Twilio, SendGrid, AWS SNS) and zero network socket connections.
  - High-level orchestration service (`engine/alerts/service.py`) and verification REST API endpoints (`POST /api/v1/alerts/create`, `POST /api/v1/alerts/dispatch`).
  - *Disclaimer: All Phase 6 alert severities, routing rules, and suppression intervals are synthetic prototype parameters. They are not real-world flood warning levels, emergency instructions, evacuation orders, or disaster-response policies.*
- **Phase 7 (Complete)**: Adaptive Baseline & Controlled Continuous Learning Foundation:
  - Multi-gate eligibility checker (`engine/learning/eligibility.py`) enforcing quality, anomaly, and sequencing guard-rails before any baseline update is considered.
  - Incremental statistics calculator (`engine/learning/incremental.py`) updating population mean and standard deviation via a numerically stable parallel sum-of-squares formulation — zero full-dataset re-scan required.
  - Two-phase update workflow: `BaselineUpdateProposal` (PROPOSED) generated by `ProposalBuilder` → validated and promoted to APPROVED by `ApprovalPolicy` enforcing minimum sample counts and deviation limits.
  - Immutable `BaselineVersion` lineage management (`engine/learning/versioning.py`) recording parent UUID, approval timestamp, and cumulative observation counts.
  - Learning orchestration service (`engine/learning/service.py`) coordinating the full eligibility → incremental-update → proposal → approval → versioning pipeline.
  - Persistent `baseline_versions` table with `BaselineVersionRepository` and REST API endpoints (`POST /api/v1/learning/propose`, `POST /api/v1/learning/approve`, `GET /api/v1/learning/versions`).
  - Strict AST isolation: `engine/learning/` contains zero imports of `sqlalchemy`, `psycopg`, `psycopg2`, `fastapi`, `requests`, `httpx`, or `simulator`.
- **Phase 8 (Complete)**: End-to-End Predictive Analytical Pipeline Integration:
  - Extends the Phase 5 orchestration pipeline with Alert and Learning stages executed after Decision Explanation.
  - `AlertService` integration in `PREShieldPipeline.run()`: translates evaluated `StateAssessment`, `EvidenceSnapshot`, `RAIAssessment`, `AWEAssessment`, and `DecisionExplanation` into a structured `AlertEvent` without any new analytical calculations.
  - `LearningService` integration: generates one auditable `BaselineUpdateProposal` per canonical parameter with a matching baseline, left in PROPOSED status for independent approval.
  - New `PipelineResult` fields: `quality_assessments`, `alert_event`, `learning_proposals`, `processing_summary`.
  - New `PipelineStatus.COMPLETE` canonical success status (`SUCCESS` is a backward-compatible alias).
  - New `PipelineInput` and `ProcessingSummary` model additions.
  - New `engine/pipeline/result.py` re-export module for stable import paths.
  - Phase 8 REST endpoint: `POST /api/v1/pipeline/evaluate` (strict `PipelineEvaluateRequest` schema, `extra=forbid`).
  - 30 new integration tests (tests 33–62) covering alert traceability, learning lineage, determinism, immutability, forbidden field checks, AST scans, API validation, failure isolation, recovery sequences, and end-to-end multi-sensor worsening scenario.
  - Deterministic programmatic demonstration (`backend/tests/demo_phase_8.py`) running 5 scenarios and 5 verification checks (66 assertions, zero external dependencies).
  - Strict AST isolation preserved: `engine/pipeline/` contains zero imports of `sqlalchemy`, `psycopg`, `psycopg2`, `fastapi`, `requests`, `httpx`, or `simulator`.
  - Canonical `Observation` model (`backend/app/models/observation.py`) is byte-for-byte unchanged.
- **Phase 9 (Complete)**: Prototype Observability, Audit & Run Trace Foundation:
  - Pure software-only observability and audit subsystem (`engine/observability/`).
  - Immutable frozen models: `AuditEvent`, `PipelineRunTrace`, `AuditStatus`, `PipelineStage` (`extra="forbid"`).
  - Lifecycle tracer (`PipelineTracer`) tracking 13 deterministic stages: `INPUT`, `QUALITY`, `BASELINE` (skipped/linked), `ANOMALY`, `FEATURES`, `EVIDENCE`, `STATE`, `RAI`, `AWE`, `EXPLANATION`, `ALERT`, `LEARNING`, `OUTPUT`.
  - Calculates stage durations in milliseconds, input/output counts, error diagnostics, and status indicators (`STARTED`, `COMPLETED`, `FAILED`, `SKIPPED`).
  - Failure isolation: captures exceptions into structured `FAILED` events without breaking or leaking secrets while preserving prior completed stage events.
  - Strict data hygiene: automatic sanitization/redaction of passwords, tokens, API keys, database connection strings, and authorization headers from metadata and logs.
  - Pure in-memory trace repository (`InMemoryTraceRepository`) with zero database writes and zero external network calls.
  - REST endpoints: `GET /api/v1/observability/runs/{run_id}` and `GET /api/v1/observability/runs`.
  - Strict AST isolation: `engine/observability/` contains zero imports of `sqlalchemy`, `psycopg`, `psycopg2`, `fastapi`, `requests`, `httpx`, or `simulator`.
  - Canonical `Observation` model (`backend/app/models/observation.py`) remains 100% byte-for-byte unchanged.
  - Backward-compatible `PipelineResult` adds optional `run_id` and `trace` fields.
  - 45 dedicated observability tests in `backend/tests/test_observability.py`.
  - Programmatic deterministic demonstration (`backend/tests/demo_phase_9.py`) with 33 assertions passing (exit code 0).
- **Phase 10 (Current)**: Prototype Validation, Scenario Replay & End-to-End Demonstration Layer:
  - Pure software scenario replay runner (`engine/replay/runner.py`) executing 5 controlled synthetic scenarios (`NORMAL`, `ESCALATING`, `RECOVERING`, `SENSOR_DEGRADED`, `SENSOR_MISSING`) through the full PRE-SHIELD pipeline (Phases 1–9) with zero database writes, external network calls, or hardware/MQTT dependencies.
  - Deterministic scenario generator (`engine/replay/scenarios.py`) producing repeatable telemetry sequences and default historical baselines.
  - Validation layer (`engine/replay/validator.py`) verifying state trajectories, execution completeness, and zero forbidden intelligence fields (`risk_score`, `flood_probability`, `emergency_order`).
  - REST API endpoints: `POST /api/v1/replay/run` and `GET /api/v1/replay/scenarios`.
  - Strict AST isolation: `engine/replay/` contains zero forbidden imports (`sqlalchemy`, `psycopg`, `requests`, `httpx`, `fastapi`, `simulator`).
  - Canonical `Observation` model (`backend/app/models/observation.py`) remains 100% byte-for-byte unchanged.
  - 42 dedicated acceptance tests in `backend/tests/test_replay.py`.
  - Programmatic deterministic demonstration (`backend/tests/demo_phase_10.py`) with 55 assertions passing (exit code 0).
- **Strict Decoupling**: Telemetry sources produce the exact same canonical `Observation` contract. Analytical modules consume canonical observations with zero awareness of source origin.
- **Out of Scope for Phase 10**: Real-world flood prediction, disaster probability, machine learning model training, external provider integration, real-world emergency dispatch, and operator dashboard.




---

## 2. Telemetry Pipeline & Architecture

```
[Virtual Sensor Network / Physical IoT Sensors]
                       ↓ RawReading
            [Source Telemetry Adapter]
                       ↓ Canonical Observations (3 per step)
        [HttpTelemetryClient (REST Client)]
                       ↓ HTTP POST /api/v1/observations/batch
      [Schema & Range Validation (422 if invalid)]
                       ↓
     [Observation Service (Deduplication Check)]
                       ↓
     [Observation Repository (Data Access Layer)]
                       ↓
         [PostgreSQL Database (observations)]
```

1. **Pluggable Ingestion**: Both simulators and future physical IoT sensors map to the canonical `Observation` contract before entering the ingestion pipeline.
2. **Canonical Contract**: Defined at [`backend/app/models/observation.py`](backend/app/models/observation.py), validating UUIDs, timezone-aware UTC timestamps, parameters (`rainfall`, `water_level`, `soil_moisture`), quality scores, reliability scores, and coordinates.
3. **Dedicated Ingestion Endpoints**:
   - `POST /api/v1/observations`: Single canonical observation ingestion.
   - `POST /api/v1/observations/batch`: Batch canonical observation ingestion (`{"observations": [...]}`).
4. **Step-by-Step Batching**: In API mode, observations are dispatched in synchronized batches of 3 observations per simulation clock interval (e.g. 3 steps = 3 HTTP requests = 9 total observations).

---

## 3. Project Structure

```
pre-shield/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── endpoints/
│   │   │       │   ├── health.py          # GET /api/v1/health
│   │   │       │   ├── observations.py    # POST /api/v1/observations & /batch
│   │   │       │   ├── baselines.py       # POST /api/v1/baselines/build
│   │   │       │   ├── anomalies.py       # POST /api/v1/anomalies/evaluate
│   │   │       │   ├── features.py        # POST /api/v1/features/temporal
│   │   │       │   ├── state.py           # POST /api/v1/state/evaluate
│   │   │       │   ├── decision.py        # POST /api/v1/decision/evaluate
│   │   │       │   ├── explanation.py     # POST /api/v1/explanation/build
│   │   │       │   ├── pipeline.py        # POST /api/v1/pipeline/run
│   │   │       │   ├── alerts.py          # POST /api/v1/alerts/create & /dispatch
│   │   │       │   ├── learning.py        # POST /api/v1/learning/propose & /approve, GET /versions
│   │   │       │   ├── observability.py   # GET /api/v1/observability/runs & /runs/{run_id}
│   │   │       │   └── replay.py          # POST /api/v1/replay/run & GET /scenarios
│   │   │       └── router.py              # Master v1 router aggregator
│   │   ├── core/
│   │   │   ├── config.py                  # Pydantic Settings (.env configuration)
│   │   │   ├── logging.py                 # Structured JSON logging
│   │   │   └── errors.py                  # Centralized exception handling
│   │   ├── database/
│   │   │   ├── init_db.py                 # Explicit schema initialization utility
│   │   │   └── session.py                 # SQLAlchemy 2.0 Base & session dependency
│   │   ├── models/
│   │   │   ├── observation.py             # Canonical Observation Pydantic contract
│   │   │   ├── observation_db.py          # SQLAlchemy ORM model (observations table)
│   │   │   ├── baseline_profile_db.py     # SQLAlchemy ORM model (baseline_profiles table)
│   │   │   └── baseline_version_db.py     # SQLAlchemy ORM model (baseline_versions table)
│   │   ├── services/
│   │   │   ├── observation_repository.py  # Observation data access repository
│   │   │   ├── observation_service.py     # Ingestion orchestration & deduplication
│   │   │   ├── baseline_repository.py     # Baseline profile repository
│   │   │   └── baseline_version_repository.py  # Baseline version lineage repository
│   │   └── main.py                        # FastAPI application entrypoint
│   │
│   ├── tests/
│   │   ├── conftest.py                    # Test DB and client fixtures
│   │   ├── test_api.py                    # Root & health endpoint tests
│   │   ├── test_observation.py            # Observation schema validation tests
│   │   ├── test_repository.py             # Repository layer unit tests
│   │   ├── test_ingestion_api.py          # Single and batch ingestion API tests
│   │   ├── test_simulator.py              # Virtual sensor & scenario unit tests
│   │   ├── test_simulator_http.py         # HTTP client & end-to-end integration tests
│   │   ├── test_scenarios.py              # Controlled flood scenarios test suite
│   │   ├── test_quality_engine.py         # Quality evaluation unit & contract tests
│   │   ├── test_baseline_engine.py        # Baseline builder & persistence tests
│   │   ├── test_anomaly_engine.py         # Baseline deviation & anomaly unit/API tests
│   │   ├── test_temporal_features.py      # Temporal feature extraction & trend unit tests
│   │   ├── test_evidence_aggregation.py   # Multi-sensor evidence & coverage tests
│   │   ├── test_state_transitions.py      # State transition graph rules unit tests
│   │   ├── test_state_classifier.py       # S0-S5 hazard state classification tests
│   │   ├── test_state_engine.py           # StateEngine & history lifecycle tests
│   │   ├── test_state_api.py              # State evaluation REST API tests
│   │   ├── test_rai.py                    # Risk/Action Intelligence unit tests
│   │   ├── test_awe.py                    # Action Window Estimation unit tests
│   │   ├── test_decision_api.py           # Decision API & architectural isolation tests
│   │   ├── test_explanation.py            # Decision explanation & traceability tests
│   │   ├── test_pipeline.py               # End-to-end analytical pipeline tests
│   │   ├── test_alert_models.py           # Alert data models and schemas tests
│   │   ├── test_alert_builder.py          # State-to-severity mapping and alert building tests
│   │   ├── test_alert_policy.py           # Channel routing policy and dispatch decision tests
│   │   ├── test_alert_suppression.py      # 15-minute alert deduplication suppression tests
│   │   ├── test_alert_dispatch.py         # In-memory and console delivery dispatch tests
│   │   ├── test_alert_api.py              # Alert creation and dispatch REST API tests
│   │   ├── test_alert_isolation.py        # AST isolation check for engine/alerts/
│   │   ├── test_baseline_proposal.py      # Baseline update proposal generation tests
│   │   ├── test_baseline_approval.py      # Approval policy statistical constraint tests
│   │   ├── test_baseline_versioning.py    # Immutable version lineage management tests
│   │   ├── test_incremental_baseline.py   # Parallel sum-of-squares statistics tests
│   │   ├── test_learning_eligibility.py   # Multi-gate eligibility checker tests
│   │   ├── test_learning_api.py           # Learning REST API integration tests
│   │   ├── test_learning_persistence.py   # Baseline version DB persistence tests
│   │   ├── test_learning_isolation.py     # AST isolation check for engine/learning/
│   │   ├── test_observability.py          # Phase 9 observability, trace & audit tests
│   │   ├── demo_phase_4b.py               # Phase 4B temporal evidence demonstration
│   │   ├── demo_phase_4c.py               # Phase 4C state machine lifecycle demonstration
│   │   ├── demo_phase_4d.py               # Phase 4D RAI/AWE decision demonstration
│   │   ├── demo_phase_4e.py               # Phase 4E decision explanation demonstration
│   │   ├── demo_phase_5.py                # Phase 5 analytical pipeline demonstration
│   │   ├── demo_phase_6.py                # Phase 6 alert and notification demonstration
│   │   ├── demo_phase_7.py                # Phase 7 adaptive learning demonstration
│   │   ├── demo_phase_8.py                # Phase 8 end-to-end analytical pipeline demonstration
│   │   ├── demo_phase_9.py                # Phase 9 execution trace & audit demonstration
│   │   └── demo_phase_10.py               # Phase 10 scenario replay & validation demo
│   └── requirements.txt                   # Backend dependencies
│
├── simulator/                             # Telemetry simulation package
│   ├── config.py                          # Simulation clock & sensor settings
│   ├── sensors/
│   │   ├── base.py                        # VirtualSensor & RawReading abstraction
│   │   ├── rainfall.py                    # RainfallSensor (mm/hr)
│   │   ├── water_level.py                 # WaterLevelSensor (m)
│   │   └── soil_moisture.py               # SoilMoistureSensor (%)
│   ├── adapters/
│   │   ├── observation_adapter.py         # Adapts RawReading -> Observation
│   │   └── client.py                      # Console and HTTP telemetry clients
│   ├── scenarios/
│   │   ├── __init__.py                    # Scenario registry & get_scenario factory
│   │   ├── base.py                        # BaseScenario abstraction
│   │   ├── normal.py                      # NORMAL baseline scenario
│   │   ├── early_anomaly.py               # EARLY ANOMALY scenario
│   │   ├── developing_flood.py            # DEVELOPING FLOOD scenario
│   │   ├── rapid_escalation.py            # RAPID ESCALATION scenario
│   │   ├── recovery.py                    # RECOVERY scenario
│   │   ├── sensor_failure.py              # SENSOR FAILURE scenario
│   │   └── conflicting_evidence.py        # CONFLICTING EVIDENCE scenario
│   └── main.py                            # Simulator CLI executable
│
├── engine/                                # Core analytical engine modules
│   ├── quality/                           # Data hygiene and quality evaluation (Phase 4A.1)
│   │   ├── models.py                      # QualityStatus, QualityAssessment
│   │   └── evaluator.py                   # Pure QualityEvaluator
│   ├── baseline/                          # Historical baseline modeling (Phase 4A.1)
│   │   ├── models.py                      # BaselineProfile, InsufficientDataError
│   │   ├── builder.py                     # Pure BaselineBuilder (population std dev)
│   │   └── service.py                     # BaselineService orchestration
│   ├── anomaly/                           # Baseline deviation & anomaly detection (Phase 4A.2)
│   │   ├── models.py                      # AnomalyStatus, AnomalyAssessment
│   │   └── detector.py                    # Pure AnomalyDetector (z-score calculation)
│   ├── features/                          # Temporal feature & evidence engine (Phase 4B)
│   │   ├── models.py                      # TrendDirection, TemporalFeature
│   │   ├── temporal.py                    # Pure TemporalFeatureBuilder
│   │   └── evidence.py                    # Pure EvidenceSnapshot & EvidenceAggregator
│   ├── state/                             # Hazard state transitions S0-S5 (Phase 4C)
│   │   ├── models.py                      # StateLevel, StateAssessment
│   │   ├── transitions.py                 # StateTransitionValidator, StateTransitionError
│   │   ├── config.py                      # StateConfig prototype thresholds
│   │   ├── classifier.py                  # Pure StateClassifier (S0-S5 rules)
│   │   ├── engine.py                      # StateEngine orchestration
│   │   └── history.py                     # In-memory StateHistory tracker
│   ├── decision/                          # RAI & AWE action-window engine (Phase 4D)
│   │   ├── models.py                      # RAIAssessment, AWEAssessment, AWEStatus
│   │   ├── rai.py                         # Pure RAICalculator
│   │   └── awe.py                         # Pure AWEEstimator
│   ├── explanation/                       # Decision explanation & traceability engine (Phase 4E)
│   │   ├── models.py                      # DecisionExplanation, EvidenceTrace, ExplanationFactor
│   │   └── builder.py                     # Pure DecisionExplanationBuilder
│   ├── pipeline/                          # Pipeline orchestration foundation (Phase 5)
│   │   ├── models.py                      # PipelineStatus, PipelineResult
│   │   └── orchestrator.py                # Pure PREShieldPipeline orchestrator
│   ├── alerts/                            # Alert and notification orchestration foundation (Phase 6)
│   │   ├── models.py                      # AlertSeverity, AlertStatus, NotificationChannel, AlertEvent
│   │   ├── builder.py                     # Pure AlertBuilder (S0-S5 severity mapping)
│   │   ├── policy.py                      # Pure NotificationPolicy
│   │   ├── suppression.py                 # Pure AlertSuppression (15-min deduplication)
│   │   ├── dispatcher.py                  # Delivery dispatchers & NotificationOrchestrator
│   │   └── service.py                     # AlertService coordination
│   ├── learning/                          # Adaptive baseline continuous learning foundation (Phase 7)
│   │   ├── models.py                      # BaselineStatistics, BaselineUpdateProposal, BaselineVersion
│   │   ├── eligibility.py                 # Multi-gate EligibilityChecker (quality, anomaly, sequencing)
│   │   ├── incremental.py                 # Numerically stable IncrementalStatisticsCalculator
│   │   ├── proposal.py                    # ProposalBuilder & ProposalFilter
│   │   ├── approval.py                    # Deterministic ApprovalPolicy
│   │   ├── versioning.py                  # Immutable BaselineVersionManager & lineage
│   │   └── service.py                     # LearningService orchestration
│   ├── observability/                     # Pipeline observability, trace & audit foundation (Phase 9)
│   │   ├── models.py                      # AuditStatus, PipelineStage, AuditEvent, PipelineRunTrace
│   │   ├── repository.py                  # Pure InMemoryTraceRepository
│   │   └── tracer.py                      # Pure PipelineTracer & security sanitization
│   ├── replay/                            # Scenario replay & validation foundation (Phase 10)
│   │   ├── models.py                      # ScenarioType, ReplayStep, ReplayResult, ScenarioObservation
│   │   ├── scenarios.py                   # Pure ScenarioFactory & default baseline generation
│   │   ├── runner.py                      # Pure ScenarioReplayRunner pipeline orchestration
│   │   └── validator.py                   # Pure ReplayValidator & trajectory/field hygiene checks
│   ├── confidence/                        # Uncertainty quantification (Future)
│   ├── risk/                              # Vulnerability and impact scoring (Future)
│   └── action_window/                     # Action window optimization AWE (Future)
│
├── dashboard/                             # Placeholder for operator dashboard
│   └── README.md
│
├── data/                                  # Data artifacts & scenario configs
│   ├── sample/
│   │   ├── sample_observation.json        # Deterministic single sample observation
│   │   └── sample_observations.json       # Deterministic batch sample observations
│   ├── scenarios/
│   └── replay/
│
├── tests/                                 # Multi-tier test suite
│   ├── unit/
│   ├── component/
│   ├── integration/
│   └── scenario/
│   └── validation/
│
├── docs/                                  # Architecture & technical documentation
│   ├── api.md                             # REST API endpoint specification
│   ├── architecture.md                    # Core architecture & pipeline documentation
│   ├── simulator.md                       # Virtual sensor simulator & ingestion guide
│   ├── scenarios.md                       # Controlled flood scenario engine specification
│   ├── quality.md                         # Observation quality evaluation specification
│   ├── baseline.md                        # Historical baseline computation specification
│   ├── anomaly.md                         # Baseline deviation & anomaly detection specification
│   ├── features.md                        # Temporal features & multi-sensor evidence specification
│   ├── state_machine.md                   # Hazard state machine & decision foundation specification
│   ├── decision.md                        # RAI & AWE action-window foundation specification
│   ├── explanation.md                     # Decision explanation & traceability specification
│   ├── pipeline.md                        # Analytical pipeline orchestration specification
│   ├── alerts.md                          # Alert & notification orchestration specification
│   ├── learning.md                        # Adaptive baseline & continuous learning specification
│   └── replay.md                          # Scenario replay & prototype validation specification
│
├── infra/
│   ├── docker/
│   │   └── Dockerfile                     # Multi-stage Python 3.11+ container
│   └── deployment/                        # Orchestration manifests
│
├── .env.example                           # Environment configuration template
├── .gitignore                             # Git ignore rules
├── docker-compose.yml                     # Minimal Docker compose (Backend + PostgreSQL)
├── pytest.ini                             # Pytest configuration
└── README.md

---

## 4. Getting Started

### Prerequisites
- **Python**: 3.11 or higher (Tested with Python 3.13)
- **Git**

### 1. Clone & Set Up Virtual Environment
```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r backend/requirements.txt
```

### 3. Configure Environment
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```

---

## 5. Running the Simulator CLI

### Mode 1: Console Mode (Prints Canonical JSON to Standard Output)
```powershell
# Normal baseline
.venv\Scripts\python.exe -m simulator.main --scenario normal --steps 5 --seed 42 --output console

# Early anomaly (gradual divergence)
.venv\Scripts\python.exe -m simulator.main --scenario early_anomaly --steps 5 --seed 42 --output console

# Developing flood (sustained worsening)
.venv\Scripts\python.exe -m simulator.main --scenario developing_flood --steps 5 --seed 42 --output console

# Rapid escalation (steep surge)
.venv\Scripts\python.exe -m simulator.main --scenario rapid_escalation --steps 5 --seed 42 --output console

# Recovery (worsening then recovery)
.venv\Scripts\python.exe -m simulator.main --scenario recovery --steps 10 --seed 42 --output console

# Sensor failure (degradation & dropout)
.venv\Scripts\python.exe -m simulator.main --scenario sensor_failure --steps 5 --seed 42 --output console

# Conflicting evidence (directional disagreement)
.venv\Scripts\python.exe -m simulator.main --scenario conflicting_evidence --steps 5 --seed 42 --output console
```

### Mode 2: API Mode (Transmits batches to backend REST API)
```powershell
.venv\Scripts\python.exe -m simulator.main --scenario developing_flood --steps 5 --seed 42 --output api --api-url http://127.0.0.1:8000
```
Output:
```text
Total observations generated: 15
Total observations accepted: 15
```

---

## 6. Running the Backend Application

Start the development server with Uvicorn:
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive API documentation:
- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 7. Running Tests

Run the complete test suite via `pytest`:
```powershell
pytest -v
```

All **583** unit, integration, repository, simulator, scenario, quality, baseline, anomaly, temporal feature, multi-sensor evidence, state transition, state evaluation, RAI, AWE, decision API, decision explanation, analytical pipeline orchestration (including Phase 8 alert + learning integration), alert & notification orchestration, adaptive baseline learning, Phase 9 execution trace & audit observability, Phase 10 scenario replay & validation, and Web Dashboard integration tests execute in-memory with zero external service dependencies.

---

## 8. Web Demonstration Dashboard

A high-performance, dark-mode React + TypeScript + Vite web dashboard is located in `dashboard/`, providing interactive visualization of the complete PRE-SHIELD system.

> [!IMPORTANT]
> **PROTOTYPE DEMONSTRATION DISCLAIMER**: The web dashboard visualizes synthetic analytical state transitions, telemetry quality grades, and execution audit traces. It does NOT perform real-world flood prediction, emergency management authorization, or public disaster alerting.

### Starting the Dashboard

1. **Start the Backend API Server**:
   ```powershell
   .venv\Scripts\python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
   ```

2. **Start the Frontend Development Server**:
   ```powershell
   cd dashboard
   npm run dev
   ```
   Open [http://localhost:5173](http://localhost:5173) in your browser.

### Key Capabilities
- **System Overview**: Top-level status cards, $S0 \to S5$ state progression visualizer, multi-sensor telemetry cards, operational alerts, and 13-stage topological pipeline latency.
- **Sensor Telemetry & Curves**: Real-time physical parameter time-series (Rainfall, Water Level, Soil Moisture) plotted against baseline mean and $+2\sigma$ thresholds using responsive custom SVG curves.
- **Trends & Evidence (Phase 4B)**: First-derivative rate-of-change metrics, directional velocity classification (`RISING` / `FALLING` / `STABLE`), and cross-sensor evidence fusion.
- **State & Decisions (Phase 4C/4D)**: State transition diagnostics, explainable causal factors table, and composite RAI score breakdown.
- **Alerts & Action Windows (Phase 5/6)**: AWE proactive response window lead-time and synthetic alert notifications with multi-channel routing.
- **Adaptive Learning (Phase 7)**: Continuous baseline update proposals, mathematical quality/drift gates, and version lineage chaining.
- **Traces & Audit (Phase 8/9)**: 13-stage topological pipeline visualizer and immutable execution audit event logs.
- **Interactive Scenario Testbed (Phase 10)**: Dropdown controls to execute any of the 5 synthetic scenarios on-demand.

For in-depth architectural and design documentation, see [`docs/dashboard.md`](docs/dashboard.md).

---

## 9. Running Demonstrations

### Phase 4B: Temporal Feature & Multi-Sensor Evidence Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_4b.py
```

### Phase 4C: State Machine Escalation & Recovery Lifecycle Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_4c.py
```

### Phase 4D: RAI/AWE Action-Window Decision Foundation Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_4d.py
```

### Phase 4E: Decision Explanation & Evidence Traceability Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_4e.py
```

### Phase 5: Analytical Pipeline Orchestration Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_5.py
```

### Phase 6: Alert & Notification Orchestration Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_6.py
```

### Phase 7: Adaptive Baseline & Controlled Continuous Learning Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_7.py
```

### Phase 8: End-to-End Predictive Analytical Pipeline Integration Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_8.py
```

### Phase 9: Prototype Observability, Audit & Run Trace Foundation Demonstration
```powershell
.venv\Scripts\python backend/tests/demo_phase_9.py
```

### Phase 10: Prototype Validation, Scenario Replay & Demonstration Layer
```powershell
.venv\Scripts\python backend/tests/demo_phase_10.py
```

### Web Demonstration Dashboard Backend Integration Demo
```powershell
.venv\Scripts\python backend/tests/demo_dashboard.py
```
