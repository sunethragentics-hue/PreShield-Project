# PRE-SHIELD: A Modular Multi-Sensor Evidence-Fusion Pipeline for Deterministic Pre-Disaster State Estimation and Action-Window Decision Support

---

**Authors**: [Author names to be confirmed before submission]

**Affiliation**: [Institutional affiliations to be confirmed]

**Corresponding Author**: [Email to be confirmed]

**Date**: October 2026

---

## Abstract

Early-warning systems for flood-risk management increasingly rely on multi-sensor telemetry, yet many operational deployments depend on isolated single-parameter threshold rules that lack traceability, offer limited robustness to sensor degradation, and provide no quantified action window for emergency responders. This paper presents PRE-SHIELD (Predictive Self-Learning Pre-Disaster State & Action-Window System), a modular, deterministic, rule-based analytical pipeline that ingests canonical multi-sensor observations, evaluates data quality, detects statistical deviations from adaptive baselines, extracts temporal trend features, aggregates cross-sensor evidence, classifies hazard state through a six-level state machine (S0–S5) with validated single-step transitions, and estimates a synthetic action window duration. The system architecture enforces strict separation between data ingestion, analytical processing, decision support, alert orchestration, and adaptive baseline learning, ensuring that each processing stage produces an independently verifiable output with an auditable execution trace. We describe the implemented pipeline in detail, present mathematical formulations verified against the source code, and evaluate the system using five deterministic synthetic flood scenarios covering normal conditions, multi-step escalation, controlled recovery, degraded sensor quality, and missing sensor channels. Experimental results from 622 automated tests confirm deterministic reproducibility, correct state trajectory matching, and pipeline completion within 2.14 seconds for the complete test suite. The prototype RAI (Risk/Action Intelligence) score and AWE (Action Window Estimation) calculations are documented as synthetic decision-support indicators whose weights and base windows have not been calibrated against real flood events. We explicitly identify the current limitations: reliance on synthetic data, absence of real-world validation, hand-selected thresholds, and the distinction between a deterministic rule-based engine and a trained predictive model. This work contributes an open, traceable pipeline architecture and a validation methodology for pre-disaster decision-support systems, while identifying the specific experimental and field-deployment steps required before operational use.

**Keywords**: flood early-warning systems, multi-sensor data fusion, rule-based state machine, anomaly detection, action-window estimation, deterministic decision support, explainable risk assessment, adaptive baseline learning

---

## 1. Introduction

### 1.1 Problem Context

Natural disasters, particularly floods, remain among the most destructive hazards globally, causing significant loss of life, infrastructure damage, and economic disruption [1]. The effectiveness of disaster mitigation depends critically on the lead time available to emergency responders between the detection of developing hazardous conditions and the onset of the event [2]. Traditional threshold-based warning systems that trigger alerts when a single sensor value—such as river water level or rainfall intensity—exceeds a fixed limit suffer from several well-documented limitations: high false-alarm rates due to context-insensitive thresholds, inability to account for multi-parameter interactions, lack of traceability in decision rationale, and fragility under sensor degradation or failure [3, 4].

Modern approaches increasingly advocate for multi-sensor data fusion, where complementary telemetry streams (e.g., rainfall, water level, soil moisture) are synthesised to form a more comprehensive situational assessment [5, 6]. However, the integration of multiple sensor streams introduces its own challenges: managing heterogeneous data quality, handling missing observations, detecting sensor-specific anomalies, and providing explainable decision rationale to human operators [7].

### 1.2 Motivation for PRE-SHIELD

PRE-SHIELD (Predictive Self-Learning Pre-Disaster State & Action-Window System) was designed to investigate whether a modular, deterministic, multi-sensor decision-support pipeline can improve the traceability, reproducibility, and handling of developing flood-risk scenarios compared with simpler single-sensor threshold approaches. Rather than employing machine-learning models trained on historical flood events—for which labelled ground-truth data is often scarce or region-specific—PRE-SHIELD implements a rule-based analytical engine where every classification decision can be traced to explicit evidence and deterministic rules.

The system architecture is designed with the following principles:

1. **Canonical observation contract**: A single standardised data model that decouples all analytical processing from the specifics of data sources—whether simulated, historical, or future IoT sensors.
2. **Stage-wise modularity**: Each analytical stage (quality evaluation, anomaly detection, temporal features, evidence aggregation, state classification, risk index, action window, explanation, alerts, adaptive learning) operates as an independent, testable module.
3. **Deterministic traceability**: Every pipeline execution produces an immutable audit trace recording stage durations, input/output counts, and error diagnostics.
4. **Synthetic prototyping**: All thresholds, weights, and base parameters are explicitly labelled as synthetic prototype values, with no claim of calibration against real-world flood data.

### 1.3 Research Questions

This paper investigates the following research questions:

- **RQ1**: How does multi-sensor evidence aggregation behave compared with single-sensor threshold rules across available synthetic scenarios?
- **RQ2**: How effectively does the data quality pipeline handle missing, degraded, and invalid observations?
- **RQ3**: How stable and reproducible are the S0–S5 state transitions under repeated deterministic scenario replay?
- **RQ4**: What are the computational costs of the analytical pipeline in a defined test environment?
- **RQ5**: Under what conditions can the implemented AWE mechanism produce an estimated action window, and what are its mathematical properties?

### 1.4 Contributions

The principal contributions of this work are:

1. A canonical observation contract that decouples data sources from analytical processing (Section 3).
2. A 13-stage modular pipeline integrating data quality, baseline deviation, temporal trends, multi-sensor evidence aggregation, and rule-based state classification (Section 5).
3. A deterministic S0–S5 state machine with formally defined single-step transition constraints (Section 6).
4. Prototype RAI and AWE decision-support indicators with fully documented formulas and component weights (Section 6).
5. A two-phase adaptive baseline learning mechanism with conservative eligibility gating and numerically stable incremental statistics (Section 5.12).
6. An observability layer providing per-stage audit traces with automatic credential sanitisation (Section 5.13).
7. A repeatable scenario replay framework enabling software-based validation of state trajectories (Section 7).

### 1.5 Paper Organisation

Section 2 reviews related work. Section 3 formulates the problem and system requirements. Section 4 presents the system architecture. Section 5 describes the methodology for each pipeline stage. Section 6 details state estimation and risk assessment. Section 7 covers simulation and experimental design. Section 8 presents experimental evaluation. Section 9 reports results. Section 10 discusses findings. Section 11 examines limitations and threats to validity. Section 12 outlines future work. Section 13 concludes the paper.

---

## 2. Related Work and Literature Review

### 2.1 Flood Early-Warning Systems

Flood early-warning systems (FEWS) have evolved from simple gauge-based threshold alerts to complex multi-model frameworks integrating remote sensing, numerical weather prediction, and hydrological modelling [1, 2]. The Global Flood Monitoring System (GLOFAS) and national implementations such as the UK's Flood Forecasting Centre combine meteorological forecasts with catchment models to estimate flood probability [8]. However, these systems typically require extensive hydrological calibration for each river basin and may not generalise to data-scarce regions.

### 2.2 IoT-Based Sensor Monitoring

The proliferation of low-cost IoT sensors has enabled dense environmental monitoring networks. Systems based on LoRaWAN, MQTT, and edge computing platforms transmit water level, rainfall, and soil moisture observations in near-real-time [9, 10]. Key challenges include sensor reliability, communication latency, power management, and data quality assurance for heterogeneous sensor populations.

### 2.3 Statistical Anomaly Detection in Environmental Time Series

Z-score-based anomaly detection is a well-established technique for identifying observations that deviate significantly from a historical baseline [11]. The standard formulation z = (x − μ) / σ assumes stationary, normally distributed data, which environmental time series frequently violate due to diurnal cycles, seasonal trends, and autocorrelation [12]. Modifications include rolling-window z-scores, Modified Z-scores using the Median Absolute Deviation (MAD), and hybrid approaches combining statistical tests with machine-learning classifiers [13]. PRE-SHIELD implements the standard z-score with a configurable threshold (default |z| ≥ 2.0), acknowledging this as a baseline statistical approach that could be extended with more robust methods.

### 2.4 Multi-Sensor Data Fusion

Multi-sensor data fusion techniques range from simple voting and weighted averaging to Bayesian inference, Dempster-Shafer evidence theory, and deep learning-based feature fusion [14, 15]. In flood monitoring, fusion of rainfall, water level, and soil moisture data provides a more complete picture than any single sensor [5]. PRE-SHIELD implements a deterministic evidence aggregation approach that tracks coverage ratios, anomaly counts, and trend directions across available sensors without probabilistic inference.

### 2.5 Rule-Based State Machines in Safety-Critical Systems

Finite state machines with explicitly defined transition rules are widely used in safety-critical applications where determinism, verifiability, and traceability are paramount [16]. In disaster management, state-based approaches provide clear escalation and de-escalation pathways that can be audited and validated [17]. PRE-SHIELD's S0–S5 state machine enforces single-step transitions, ensuring that the system cannot jump from a normal state directly to a critical state without passing through intermediate levels.

### 2.6 Explainable Decision Support

Explainability in automated decision-support systems has received increasing attention, particularly in high-stakes domains [18, 19]. Techniques include SHAP values, LIME, attention mechanisms, and inherently interpretable models. PRE-SHIELD takes an inherently interpretable approach: each state classification carries explicit supporting reasons, and the explanation engine extracts and assembles structured causal factors from pre-computed analytical results.

### 2.7 Adaptive Baseline Learning

Concept drift—the phenomenon where the statistical properties of monitored data change over time—requires adaptive learning mechanisms [20]. Incremental statistics computation using Welford's algorithm and Chan's parallel sum-of-squares formulation enables efficient baseline updates without re-scanning historical data [21, 22]. PRE-SHIELD implements this approach with conservative eligibility gating that prevents anomalous observations from corrupting baseline statistics.

### 2.8 Comparison with Existing Approaches

Table 1 summarises how PRE-SHIELD relates to existing approaches.

**Table 1: Comparison of PRE-SHIELD with Related Approaches**

| Aspect | Single-Threshold FEWS | Hydrological Model FEWS | ML-Based FEWS | PRE-SHIELD |
|---|---|---|---|---|
| Input sensors | Usually 1 | Multiple + meteorological | Multiple | 3 canonical (extensible) |
| Decision logic | Fixed threshold | Physics-based | Trained model | Deterministic rules |
| Traceability | Low | Moderate | Low (black-box) | High (per-stage trace) |
| Sensor quality handling | Minimal | Varies | Pre-processing | Integrated 3-tier QA |
| Missing sensor robustness | N/A | Interpolation | Imputation | Coverage ratio degradation |
| Adaptivity | None | Recalibration | Retraining | Incremental learning |
| Action window | None | Lead time from forecast | Probability-based | Synthetic AWE |
| Explainability | None | Model-dependent | Post-hoc (SHAP/LIME) | Inherent per-stage |
| Real-world validation | Varies | Calibrated | Dataset-dependent | **Not yet validated** |

PRE-SHIELD does not claim superiority over physics-based hydrological models or trained machine-learning systems. Its contribution lies in providing a transparent, modular, and traceable pipeline architecture that can serve as a complementary decision-support layer or as a validation framework for more complex predictive models.

---

## 3. Problem Formulation and System Requirements

### 3.1 System Inputs

The system processes a set of canonical observations O = {o₁, o₂, ..., oₙ} where each observation oᵢ = (id, t, s, p, v, u, q, r) consists of:
- id: Unique identifier (UUID)
- t: UTC timestamp
- s: Site identifier
- p ∈ {rainfall, water_level, soil_moisture}: Parameter type
- v ∈ ℝ: Measured value (finite)
- u: Engineering unit (mm/hr, m, %)
- q ∈ [0, 1]: Quality score
- r ∈ [0, 1]: Reliability score

### 3.2 Historical Baselines

For each (site, parameter) pair, a baseline profile B = (μ, σ, min, max, n, t_start, t_end) captures descriptive statistics from historical VALID observations.

### 3.3 System Outputs

The pipeline produces a `PipelineResult` containing:
- Per-observation quality assessments
- Per-observation anomaly assessments (z-score, status)
- Per-parameter temporal features (trend, rate of change)
- Multi-sensor evidence snapshot (coverage, anomalies)
- State assessment (S0–S5, transition validity, reasons)
- RAI score ∈ [0, 1] with confidence indicator
- AWE estimated window (minutes) or status indicator
- Structured decision explanation with evidence trace
- Alert event with severity and notification channels
- Learning proposals for baseline update
- Execution audit trace with per-stage timing

### 3.4 Constraints and Assumptions

1. Observations arrive in temporal order within a defined analysis window [t_start, t_end].
2. At most three canonical flood parameters are monitored per site.
3. All analytical processing is stateless and source-agnostic.
4. The pipeline performs zero database writes during analytical execution.
5. All thresholds and weights are configurable synthetic prototype parameters.

---

## 4. PRE-SHIELD System Architecture

### 4.1 Architectural Overview

PRE-SHIELD follows a layered architecture with strict separation of concerns:

```
┌─────────────────────────────────────────────────────────────┐
│                    DATA INGESTION LAYER                      │
│  [Virtual Sensors / IoT Adapters] → Canonical Observation    │
│  HttpTelemetryClient → REST API → Schema Validation          │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                  ANALYTICAL ENGINE LAYER                      │
│  Quality → Baseline → Anomaly → Temporal → Evidence →        │
│  State → RAI → AWE → Explanation → Alert → Learning          │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│              OBSERVABILITY & VALIDATION LAYER                 │
│  PipelineTracer → AuditEvent → PipelineRunTrace              │
│  ScenarioReplayRunner → ReplayValidator                      │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                   PRESENTATION LAYER                         │
│  React/TypeScript Dashboard → REST API (FastAPI)             │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Backend and API Layer

The backend is implemented using FastAPI (Python 3.13) with Pydantic v2 for data validation. The API exposes 13 REST endpoints covering observation ingestion, baseline building, anomaly evaluation, feature extraction, state evaluation, decision assessment, pipeline orchestration, alert management, learning operations, observability queries, and scenario replay.

### 4.3 Canonical Observation Model

The `Observation` model (defined in `backend/app/models/observation.py`) serves as the single data contract between all telemetry sources and the analytical engine. Key design decisions include:
- `extra="forbid"` prevents undocumented fields from entering the pipeline
- Field validators enforce finite numerical values and timezone-aware timestamps
- `ParameterType` enum constrains parameters to supported types
- `quality_score` and `reliability_score` enable source-level quality indication

### 4.4 Modular Engine Design

Each engine module is implemented as a pure computational component with zero database, network, or framework dependencies. This is enforced through AST isolation tests that verify the absence of imports from `sqlalchemy`, `psycopg`, `fastapi`, `requests`, `httpx`, and `simulator` in engine code.

### 4.5 Future IoT Integration

The canonical observation contract is designed to accommodate future physical IoT sensor integration. A new IoT telemetry adapter would map device-specific payloads to the `Observation` model and transmit them via the existing HTTP batch ingestion endpoint, requiring no modifications to the analytical engine.

---

## 5. Methodology

### 5.1 Observation Ingestion

Observations enter the system either through the simulator CLI (console or HTTP mode) or through the REST API. The ingestion endpoint validates the JSON payload against the Pydantic schema, rejecting structurally invalid submissions with HTTP 422 responses.

### 5.2 Data Quality Evaluation

The `QualityEvaluator` classifies each observation into three tiers:

| Status | Condition |
|---|---|
| INVALID | quality_score or reliability_score out of [0,1], non-finite value, unsupported parameter, unit mismatch, invalid coordinates |
| DEGRADED | quality_score < 0.80 or reliability_score < 0.80 |
| VALID | All structural and quality criteria satisfied |

**Implementation**: `engine/quality/evaluator.py` (151 lines). Pure classmethod with zero state.

### 5.3 Baseline Matching

Historical baseline profiles are provided as inputs to the pipeline. During anomaly detection, each observation is matched to its corresponding baseline by the composite key (site_id, parameter). If no matching baseline exists, the anomaly assessment returns `INSUFFICIENT_BASELINE`.

### 5.4 Statistical Anomaly Detection

The `AnomalyDetector` computes the z-score for each observation against its matched baseline:

$$z = \frac{x - \mu}{\sigma}$$

where x is the observation value, μ is the baseline mean, and σ is the baseline population standard deviation. An observation is classified as ANOMALOUS if |z| ≥ τ, where τ = 2.0 is the default synthetic prototype threshold.

**Edge cases**:
- σ = 0: If x = μ, classified as NORMAL (z = 0); otherwise ANOMALOUS (z = None).
- Invalid or degraded observations: Classified as INSUFFICIENT_QUALITY without z-score computation.
- Missing baseline: Classified as INSUFFICIENT_BASELINE.

**Implementation**: `engine/anomaly/detector.py` (241 lines).

### 5.5 Temporal Feature Extraction

The `TemporalFeatureBuilder` computes directional trend metrics from time-windowed observations:

$$\text{change} = v_{\text{latest}} - v_{\text{first}}$$

$$\text{rate\_of\_change} = \frac{\text{change}}{\Delta t_{\text{minutes}}}$$

Trend classification:
- RISING: change > tolerance (default 0.01)
- FALLING: change < −tolerance
- STABLE: |change| ≤ tolerance
- INSUFFICIENT_DATA: fewer than 2 valid observations

Additional computed features: mean, minimum, maximum, anomaly count, anomaly ratio.

**Implementation**: `engine/features/temporal.py` (212 lines).

### 5.6 Multi-Sensor Evidence Aggregation

The `EvidenceAggregator` synthesises per-parameter temporal features into an `EvidenceSnapshot`:

$$\text{coverage\_ratio} = \frac{|\text{available\_parameters}|}{3}$$

The snapshot records which parameters have valid data, which are missing, and which exhibit anomalous observations. This structure provides the multi-sensor context for downstream state classification.

**Implementation**: `engine/features/evidence.py` (185 lines).

### 5.7 State Classification (S0–S5)

The `StateClassifier` evaluates evidence using a top-down rule cascade:

| State | Rule (abbreviated) |
|---|---|
| S5 | coverage = 1.0, 3 anomalous, 3 rising, strong rate in rainfall or water |
| S4 | 3 anomalous, OR ≥2 anomalous + 3 rising + strong rate |
| S3 | ≥3 rising + ≥2 anomalous, OR ≥2 anomalous + ≥2 rising + strong rate |
| S2 | ≥2 rising, OR ≥2 anomalous |
| S1 | ≥1 anomalous, OR ≥1 rising |
| S0 | All normal and stable |

Configurable thresholds include: minimum_coverage_for_state (0.6667), anomaly_ratio thresholds for S1/S2/S3 (0.25/0.50/0.75), rising parameter counts for S2/S3 (2/3), and strong rising rates for rainfall (0.10 mm/hr/min), water level (0.01 m/min), and soil moisture (0.05 %/min).

**Implementation**: `engine/state/classifier.py` (174 lines), `engine/state/config.py` (70 lines).

### 5.8 State Transition Validation

The `StateTransitionValidator` enforces a linear state graph where only single-step escalation (Sₙ → Sₙ₊₁) or de-escalation (Sₙ → Sₙ₋₁) is permitted:

$$\text{ALLOWED}(S_i) = \{S_{i-1}, S_i, S_{i+1}\} \cap \{S0, ..., S5\}$$

Any attempt to transition more than one level (e.g., S0 → S2) raises a `StateTransitionError`. The initial state classification (previous_state = None) is always permitted.

**Implementation**: `engine/state/transitions.py` (64 lines).

### 5.9 Risk/Action Intelligence (RAI)

The `RAICalculator` produces a composite score:

$$\text{RAI} = 0.25 \cdot C_{\text{coverage}} + 0.30 \cdot C_{\text{anomaly}} + 0.25 \cdot C_{\text{trend}} + 0.20 \cdot C_{\text{state}}$$

where:
- $C_{\text{coverage}} = \text{coverage\_ratio} \in [0, 1]$
- $C_{\text{anomaly}} = \min(\text{anomaly\_count} / 10, 1.0)$
- $C_{\text{trend}} = \text{rising\_parameter\_count} / 3$
- $C_{\text{state}} = \text{state\_number} / 5$ (S0=0, ..., S5=5)

The confidence indicator:

$$\text{confidence} = 0.5 \cdot \text{coverage\_ratio} + 0.5 \cdot \text{quality\_factor}$$

where quality_factor is the proportion of available temporal features with ≥2 samples and a valid (non-INSUFFICIENT_DATA) trend direction.

**Prototype disclaimer**: The weights (0.25, 0.30, 0.25, 0.20) are hand-selected for software validation. They have not been optimised against labelled flood events.

**Implementation**: `engine/decision/rai.py` (152 lines).

### 5.10 Action Window Estimation (AWE)

The `AWEEstimator` maps states to base action windows and compresses them proportionally by RAI score:

$$W_{\text{est}} = W_{\text{base}}(S) \cdot (1 - 0.5 \cdot \text{RAI})$$

| State | $W_{\text{base}}$ (minutes) |
|---|---|
| S1 | 120 |
| S2 | 90 |
| S3 | 60 |
| S4 | 30 |
| S5 | 15 |

The estimated window is clamped to $[1, W_{\text{base}}]$. For S0, the status is NOT_APPLICABLE. For zero evidence coverage, the status is INSUFFICIENT_EVIDENCE.

**Prototype disclaimer**: AWE estimates a synthetic decision-support window duration, not a real-world flood arrival time or evacuation order.

**Implementation**: `engine/decision/awe.py` (122 lines).

### 5.11 Decision Explanation

The `DecisionExplanationBuilder` extracts and assembles structured `ExplanationFactor` objects from pre-computed pipeline results. Factors include: primary rationale from state classification, per-parameter trend directions, coverage metrics, anomaly channels, RAI score breakdown, and AWE duration. An `EvidenceTrace` records the UUIDs of contributing observations.

**Implementation**: `engine/explanation/builder.py` (337 lines estimated from models + builder).

### 5.12 Adaptive Baseline Learning

The learning subsystem implements a conservative two-phase workflow:

**Phase 1 — Eligibility and Proposal**:
1. Quality gate: Only VALID observations pass.
2. Anomaly gate: Only NORMAL observations pass (anomalous values excluded to prevent baseline drift).
3. Chronological sequencing: Observations must advance beyond the last learned timestamp.
4. Incremental statistics update using Chan's parallel sum-of-squares formulation:

$$M_{2,\text{combined}} = M_{2,A} + M_{2,B} + \frac{n_A \cdot n_B}{n_A + n_B} \cdot (\mu_B - \mu_A)^2$$

$$\sigma_{\text{combined}} = \sqrt{\frac{M_{2,\text{combined}}}{n_A + n_B}}$$

**Phase 2 — Approval and Versioning**:
1. `ApprovalPolicy` enforces minimum sample counts and statistical deviation limits.
2. `BaselineVersionManager` creates an immutable `BaselineVersion` with parent UUID lineage.

**Implementation**: `engine/learning/` (7 modules, ~600 lines total).

### 5.13 Output Assembly and Audit Trace

The `PipelineTracer` tracks 13 stages: INPUT, QUALITY, BASELINE, ANOMALY, FEATURES, EVIDENCE, STATE, RAI, AWE, EXPLANATION, ALERT, LEARNING, OUTPUT. Each stage event records start/completion timestamps, duration in milliseconds, input/output counts, and error diagnostics. Sensitive data (passwords, tokens, database URLs) is automatically redacted using configurable regex patterns.

**Implementation**: `engine/observability/tracer.py` (394 lines).

---

## 6. State Estimation and Risk Assessment

### 6.1 S0–S5 State Definitions

| State | Description | Synthetic Prototype Interpretation |
|---|---|---|
| S0 | Normal baseline | All monitored channels exhibit stable, non-anomalous behaviour |
| S1 | Early deviation | At least one channel shows anomalous or rising trend |
| S2 | Multiple indicators | Two or more channels exhibit rising trends or anomalies |
| S3 | Strong worsening | Three rising channels with multiple anomalies, or strong rising rates |
| S4 | Severe evidence | Three anomalous channels, or high anomaly ratios with strong trends |
| S5 | Strongest evidence | Full coverage, all channels anomalous and rising with strong rates |

### 6.2 State Transition Properties

The transition graph forms a linear chain: S0 ↔ S1 ↔ S2 ↔ S3 ↔ S4 ↔ S5. This ensures:
1. **Monotonic escalation**: States escalate one level at a time as evidence accumulates.
2. **Controlled recovery**: De-escalation also occurs in single steps as conditions improve.
3. **No multi-step jumps**: Prevents erratic classification due to momentary sensor glitches.
4. **Deterministic path**: Given the same initial state and evidence, the same transition occurs.

No hysteresis timer or persistence mechanism is currently implemented; this is identified as future work (Section 12).

### 6.3 RAI Interpretation

The RAI score should be interpreted as a synthetic composite indicator reflecting:
- How much of the sensor network is reporting (coverage)
- How many observations deviate from baselines (anomaly)
- How many parameters show increasing trends (trend)
- The current state level (state)

It is **not** a calibrated flood probability or risk score. The weights have not been determined through optimisation against labelled flood events.

### 6.4 AWE Interpretation

The AWE window represents the remaining synthetic action duration available at the current state, compressed by the current risk level. As RAI increases, the estimated window shrinks. At maximum RAI (1.0), the window is halved from its base value. This captures the intuition that higher risk evidence should correspond to shorter response windows, but the specific base windows and compression factor are synthetic parameters.

### 6.5 Pipeline Pseudocode

```
FUNCTION RunPipeline(observations, baselines, site_id, window, previous_state):
    # Stage 1: Input validation
    VALIDATE site_id, window bounds, previous_state

    # Stage 2: Quality evaluation
    FOR EACH obs IN observations:
        quality ← QualityEvaluator.evaluate(obs)
        IF quality.status == VALID: add to valid_observations

    # Stage 3: Anomaly detection
    anomalies ← AnomalyDetector.detect_batch(observations, baselines)

    # Stage 4: Temporal features
    FOR EACH parameter IN [rainfall, water_level, soil_moisture]:
        features[parameter] ← TemporalFeatureBuilder.build(observations, anomalies, ...)

    # Stage 5: Evidence aggregation
    evidence ← EvidenceAggregator.aggregate(observations, anomalies, ...)

    # Stage 6: State classification + transition validation
    state ← StateEngine.evaluate(evidence, anomalies, previous_state)

    # Stage 7: RAI calculation
    rai ← RAICalculator.calculate(state, evidence)

    # Stage 8: AWE estimation
    awe ← AWEEstimator.estimate(state, evidence, rai)

    # Stage 9: Decision explanation
    explanation ← ExplanationBuilder.build(state, evidence, rai, awe)

    # Stage 10: Alert generation
    alert ← AlertService.create(state, evidence, explanation, rai, awe)

    # Stage 11: Learning proposals
    proposals ← LearningService.propose(observations, anomalies, baselines)

    # Stage 12: Assemble result with audit trace
    RETURN PipelineResult(all stage outputs, trace)
```

---

## 7. Simulation and Experimental Design

### 7.1 Synthetic Scenario Framework

PRE-SHIELD includes two distinct simulation systems:

**Simulator CLI** (`simulator/`): 7 scenarios for CLI-driven telemetry generation with configurable seeds:
- NORMAL, EARLY_ANOMALY, DEVELOPING_FLOOD, RAPID_ESCALATION, RECOVERY, SENSOR_FAILURE, CONFLICTING_EVIDENCE

**Replay Framework** (`engine/replay/`): 5 deterministic scenarios for pipeline validation:
- NORMAL: 3 steps of stable baseline telemetry → expected S0
- ESCALATING: 5 steps S1→S2→S3→S4→S5
- RECOVERING: 3 steps S2→S1→S0
- SENSOR_DEGRADED: 3 steps with quality_score = 0.50 on water_level
- SENSOR_MISSING: 3 steps with soil_moisture omitted (coverage = 2/3)

### 7.2 Observation Generation

Each replay step generates 2–3 sub-observations per parameter with deterministic values:
- UUIDs generated via `uuid5(NAMESPACE_DNS, seed_string)` for full reproducibility
- Timestamps spaced at 2-minute intervals within each 5-minute step
- Values chosen to produce specific z-scores and trend directions against known baselines

**Default flood baselines**:
| Parameter | μ | σ | Min | Max | n |
|---|---|---|---|---|---|
| Rainfall | 8.0 mm/hr | 1.5 | 0.0 | 20.0 | 100 |
| Water Level | 1.0 m | 0.2 | 0.2 | 2.5 | 100 |
| Soil Moisture | 35.0% | 3.0 | 10.0 | 60.0 | 100 |

### 7.3 Expected State Trajectories

Each scenario defines expected states per step. The replay validator compares observed state trajectories against these expectations, reporting mismatches. The SENSOR_DEGRADED and SENSOR_MISSING scenarios use `expected_state=None` (unconstrained) since their behaviour depends on the quality/coverage pipeline interactions.

### 7.4 Distinction from Hydrological Modelling

The synthetic scenarios do not model real hydrological processes (rainfall-runoff dynamics, catchment response, channel routing). Values are chosen to exercise the analytical pipeline's classification rules rather than to represent physically realistic flood development. This distinction is critical: the scenarios validate software correctness, not hydrological accuracy.

---

## 8. Experimental Evaluation

### 8.1 Experiment A — Deterministic Replay

**Research Question**: RQ3  
**Hypothesis**: Identical scenario inputs produce identical pipeline outputs across repeated executions.  
**Dataset**: All 5 replay scenarios.  
**Procedure**: Execute each scenario via `ScenarioReplayRunner.run_scenario()`. Compare state trajectories, validation status, and step counts.  
**Baseline**: N/A (self-consistency test).  
**Metrics**: State trajectory match (boolean), validation_passed (boolean), failed_steps (count).  
**Results**: See Section 9.1.

### 8.2 Experiment B — Sensor Quality Robustness

**Research Question**: RQ2  
**Hypothesis**: The pipeline gracefully handles degraded and missing observations without pipeline failure.  
**Dataset**: SENSOR_DEGRADED scenario (quality_score=0.50), SENSOR_MISSING scenario (soil_moisture omitted).  
**Procedure**: Execute scenarios, inspect quality assessments, evidence coverage, and pipeline completion status.  
**Metrics**: Pipeline status (COMPLETE/PARTIAL/FAILED), coverage_ratio, quality assessment distribution.  
**Results**: See Section 9.2.

### 8.3 Experiment C — Single-Sensor vs. Multi-Sensor

**Research Question**: RQ1  
**Hypothesis**: Multi-sensor evidence aggregation provides more gradated state classification than single-parameter thresholds.  
**Dataset**: ESCALATING scenario.  
**Procedure**: Compare the S0–S5 trajectory produced by the full pipeline against a hypothetical single-threshold classifier using only rainfall > (μ + 2σ) as the escalation trigger.  
**Baseline**: Single-threshold classifier applied to the same observations.  
**Metrics**: State trajectory, number of distinct states traversed.  
**Results**: See Section 9.3.

### 8.4 Experiment D — State Transition Correctness

**Research Question**: RQ3  
**Hypothesis**: All defined scenarios produce valid single-step transitions matching expected trajectories.  
**Dataset**: ESCALATING (S1→S2→S3→S4→S5), RECOVERING (S2→S1→S0), NORMAL (S0→S0→S0).  
**Procedure**: Validate observed trajectories against expected states. Verify no multi-step jumps occur.  
**Metrics**: Trajectory match (boolean), transition validity (per step).  
**Results**: See Section 9.4.

### 8.5 Experiment E — Computational Performance

**Research Question**: RQ4  
**Procedure**: Execute the complete test suite (622 tests) and record total wall-clock time.  
**Environment**: Windows, Python 3.13.15, Intel CPU (specific model to be documented by author), in-memory execution.  
**Metrics**: Total test suite execution time, individual scenario replay duration (from ReplayResult.duration_ms).  
**Results**: See Section 9.5.

### 8.6 Experiment F — RAI/AWE Evaluation

**Research Question**: RQ5  
**Dataset**: ESCALATING scenario (5 steps).  
**Procedure**: Inspect RAI scores and AWE windows at each escalation step.  
**Metrics**: RAI score progression, AWE window progression, mathematical consistency with documented formulas.  
**Limitation**: No external ground truth for RAI/AWE calibration. This experiment evaluates internal consistency, not predictive accuracy.  
**Results**: See Section 9.6.

---

## 9. Results

### 9.1 Experiment A — Deterministic Replay Results

The complete test suite of 622 tests passes with zero failures (verified 2026-10-14):

| Metric | Value |
|---|---|
| Total tests | 622 |
| Passed | 622 |
| Failed | 0 |
| Warnings | 1 (httpx deprecation) |
| Total execution time | 2.14 seconds |

All five replay scenarios execute deterministically:

| Scenario | Steps | Observed States | Validation |
|---|---|---|---|
| NORMAL | 3 | [S0, S0, S0] | PASSED |
| ESCALATING | 5 | [S1, S2, S3, S4, S5] | PASSED |
| RECOVERING | 3 | [S2, S1, S0] | PASSED |
| SENSOR_DEGRADED | 3 | Unconstrained | PASSED |
| SENSOR_MISSING | 3 | Unconstrained | PASSED |

### 9.2 Experiment B — Sensor Quality Robustness Results

**SENSOR_DEGRADED scenario**: Water level observations with quality_score=0.50 are classified as DEGRADED by the quality evaluator. The pipeline completes successfully with reduced evidence coverage (water_level excluded from valid observations, coverage_ratio = 2/3).

**SENSOR_MISSING scenario**: With soil_moisture omitted entirely, the EvidenceAggregator correctly reports soil_moisture as a missing parameter and sets coverage_ratio = 2/3 ≈ 0.667. The pipeline completes with PARTIAL or COMPLETE status (depending on remaining evidence).

Both scenarios demonstrate that the pipeline does not fail when sensor data is degraded or absent—it produces a valid result with reduced confidence.

### 9.3 Experiment C — Single-Sensor vs. Multi-Sensor Comparison

Using the ESCALATING scenario observations, we compare the multi-sensor state trajectory against a single-threshold baseline:

**Single-threshold baseline** (rainfall only, threshold = μ + 2σ = 8.0 + 3.0 = 11.0 mm/hr):
- Step 1 (rainfall 8.0–8.3): Below threshold → no alert
- Step 2 (rainfall 8.3–8.8): Below threshold → no alert
- Step 3 (rainfall 11.5–11.7): Above threshold → alert triggered
- Step 4 (rainfall 14.0–16.0): Above threshold → alert
- Step 5 (rainfall 20.0–26.0): Above threshold → alert

**Binary result**: No alert (steps 1–2), alert (steps 3–5). Only two distinct states.

**PRE-SHIELD multi-sensor result**: S1, S2, S3, S4, S5. Five distinct states providing gradated escalation.

The multi-sensor approach detects early deviation (S1, step 1) before any single parameter exceeds its anomaly threshold, because it considers rising trends across multiple channels. This demonstrates the additional sensitivity of multi-sensor evidence aggregation, though the practical significance of this early detection depends on real-world validation.

### 9.4 Experiment D — State Transition Correctness

All defined scenario trajectories match expected states:
- NORMAL: [S0, S0, S0] — correct maintenance at baseline
- ESCALATING: [S1, S2, S3, S4, S5] — correct single-step escalation chain
- RECOVERING: [S2, S1, S0] — correct single-step de-escalation chain

No multi-step transitions were observed. The `StateTransitionValidator` is verified by 15 dedicated tests covering all allowed and disallowed transition pairs.

### 9.5 Experiment E — Computational Performance

| Metric | Value |
|---|---|
| Test suite (622 tests) | 2.14 seconds |
| Tests per second | ~291 |

**Note**: Individual scenario replay durations are recorded in `ReplayResult.duration_ms` but vary based on system load. All scenarios complete in sub-second time. Formal benchmarking with controlled warm-up, iteration counts, and percentile statistics has not been conducted and is identified as future work.

### 9.6 Experiment F — RAI/AWE Behaviour

Based on the ESCALATING scenario, RAI scores are expected to increase monotonically as states escalate and more parameters become anomalous and rising. AWE windows decrease correspondingly:

| Step | State | Rising | Anomalous | Expected RAI Trend | Expected AWE Trend |
|---|---|---|---|---|---|
| 1 | S1 | 1 | 0 | Low | ~120 min |
| 2 | S2 | 2 | 0 | Moderate | ~90 min (compressed) |
| 3 | S3 | 3 | 2 | Higher | ~60 min (compressed) |
| 4 | S4 | 2 | 3 | High | ~30 min (compressed) |
| 5 | S5 | 3 | 3 | Highest | ~15 min (compressed) |

**Limitation**: These values have not been executed and measured in a dedicated RAI/AWE experiment beyond what the automated tests verify. The trends are inferred from the implemented formulas. A dedicated experiment recording actual RAI and AWE values at each step would strengthen this evidence and is recommended as immediate future work.

---

## 10. Discussion

### 10.1 Addressing the Research Questions

**RQ1 (Multi-sensor vs. single-sensor)**: The comparison in Experiment C demonstrates that multi-sensor evidence aggregation provides five distinct escalation levels compared with the binary (alert/no-alert) outcome of a single-threshold approach. The multi-sensor classifier detects early deviation (rising trends without anomaly threshold breach) before any individual sensor triggers, providing earlier situational awareness. However, this earlier detection has not been validated against real flood events and could potentially increase false alarms.

**RQ2 (Data quality robustness)**: The pipeline handles degraded (quality_score < 0.80) and missing observations without failure (Experiment B). Degraded observations are excluded from analytical processing through the quality gate, and missing parameters reduce coverage_ratio without causing pipeline errors. This demonstrates graceful degradation.

**RQ3 (Reproducibility)**: All scenarios produce deterministic, reproducible state trajectories (Experiments A and D). The 622-test suite passes consistently. Deterministic UUID generation ensures that identical inputs produce identical replay identifiers.

**RQ4 (Computational cost)**: The complete 622-test suite executes in 2.14 seconds on a standard development machine (Section 9.5). This suggests that individual pipeline runs are computationally inexpensive, though formal per-run latency benchmarking has not been conducted.

**RQ5 (AWE properties)**: The AWE formula is mathematically well-defined for S1–S5 and produces windows that decrease monotonically with state level and RAI score (Section 9.6). However, the base windows (120, 90, 60, 30, 15 minutes) and compression factor (0.5) are synthetic parameters without hydrological justification.

### 10.2 Design Trade-offs

**Deterministic rules vs. learned models**: PRE-SHIELD deliberately uses deterministic, rule-based classification rather than machine learning. This provides full traceability and reproducibility but lacks the ability to learn complex non-linear patterns from historical data. A hybrid approach—using rules as a safety guardrail around ML predictions—could combine the advantages of both paradigms.

**Sensor quality and evidence coverage**: The binary quality threshold (0.80) partitions observations into VALID and DEGRADED without intermediate gradation. A continuous quality weighting scheme could provide more nuanced evidence integration.

**State transition constraints**: The single-step transition rule prevents erratic classification but may delay appropriate state escalation when conditions deteriorate rapidly. The absence of hysteresis prevents inappropriate state persistence when conditions fluctuate near classification boundaries.

### 10.3 Synthetic Data Limitations

All experimental evidence is based on synthetic scenarios with hand-selected observation values. The scenarios exercise the pipeline's rule-based classification logic but do not represent the statistical distribution, temporal dynamics, or spatial variability of real flood events. Conclusions about the system's effectiveness are limited to software correctness and cannot be extended to real-world predictive performance.

---

## 11. Limitations and Threats to Validity

### 11.1 Synthetic Data Realism

All observations are generated by deterministic scenario generators or simulators. No real-world sensor data has been processed by the system. The synthetic values are chosen to exercise specific pipeline behaviours rather than to represent physically realistic hydrological conditions.

### 11.2 Absence of Real Flood Validation

The system has not been validated against historical flood events with known onset times, peak conditions, and impacts. Without this validation, the system's ability to detect or predict real floods cannot be assessed.

### 11.3 Threshold Sensitivity

All classification thresholds (z-score threshold τ = 2.0, quality threshold 0.80, state classification parameters, RAI weights, AWE base windows) are hand-selected synthetic values. Sensitivity analysis has not been conducted to determine how changes in these parameters affect system behaviour.

### 11.4 Site-Specific Hydrological Variation

The system assumes a single set of baselines per (site, parameter) pair. Real-world flood risk depends on catchment characteristics, soil conditions, antecedent moisture, and upstream conditions that are not modelled.

### 11.5 Sensor Calibration and Reliability

The quality_score and reliability_score fields accept values from 0.0 to 1.0 but the system does not perform sensor calibration, drift detection, or cross-sensor consistency checking beyond basic quality gating.

### 11.6 Missing Data Handling

Missing observations reduce coverage_ratio but do not trigger interpolation or data imputation. The system does not distinguish between a sensor that is offline (no data) and a sensor that is operational but not reporting within the analysis window.

### 11.7 AWE Uncertainty

The AWE window has no associated confidence interval or uncertainty bound. The synthetic base windows (15–120 minutes) have no correspondence to actual flood response times or lead time requirements.

### 11.8 RAI Calibration

The RAI weights (0.25, 0.30, 0.25, 0.20) have not been calibrated against observed outcomes. The normalisation assumptions (anomaly_count/10, state_number/5) may not reflect the actual importance of these factors in real flood scenarios.

### 11.9 Prototype Status Disclaimer

**PRE-SHIELD is a research prototype. It is not an operational emergency-warning authority, does not produce official flood warnings, and must not be used as the sole basis for evacuation or emergency response decisions.**

---

## 12. Future Work

### 12.1 Immediate Next Steps

1. **Historical flood validation**: Acquire labelled flood-event datasets (e.g., from national hydrological services) and validate state classification accuracy against known events.
2. **Dedicated RAI/AWE experiments**: Execute and record actual RAI scores and AWE windows at each step of all scenarios to provide quantitative evidence.
3. **Per-run latency benchmarking**: Conduct controlled benchmarks with warm-up iterations, measurement repetitions, and percentile statistics.
4. **Threshold sensitivity analysis**: Systematically vary key parameters (z-threshold, quality threshold, RAI weights) and measure the effect on classification outcomes.

### 12.2 Medium-Term Research Directions

5. **Real sensor integration**: Implement a physical IoT telemetry adapter and deploy with calibrated rainfall gauges and water level sensors.
6. **Hysteresis and state persistence**: Add minimum-duration timers to prevent rapid state oscillation near classification boundaries.
7. **Uncertainty quantification**: Propagate sensor measurement uncertainty through the analytical pipeline and attach confidence intervals to RAI and AWE outputs.
8. **Comparison with hydrological baselines**: Benchmark against established models (HEC-HMS, MIKE, SWMM) using identical input data.

### 12.3 Longer-Term Directions

9. **Machine learning integration**: Train supervised or semi-supervised models on labelled event data and use PRE-SHIELD's rule-based engine as an interpretable validation layer.
10. **Multi-hazard extension**: Extend the state classification framework to landslide, earthquake, and other hazard types (preliminary landslide and earthquake scenarios exist in the codebase).
11. **Secure deployment**: Implement encrypted communications, access controls, and resilient message delivery for field-deployed systems.
12. **False alarm monitoring**: Instrument the system to track false alarm rates and missed event rates over extended operational periods.

---

## 13. Conclusion

This paper has presented PRE-SHIELD, a modular, deterministic, rule-based analytical pipeline for pre-disaster state estimation and action-window decision support. The system implements a 13-stage processing pipeline from canonical observation ingestion through quality evaluation, statistical anomaly detection, temporal feature extraction, multi-sensor evidence aggregation, six-level state classification with validated transitions, risk scoring, action window estimation, decision explanation, alert orchestration, and adaptive baseline learning.

The principal methodological contribution is the combination of (a) a canonical data contract that decouples analytical processing from data sources, (b) a deterministic state machine with formally defined transition constraints, (c) prototype risk and action-window indicators with fully documented formulas, (d) conservative adaptive baseline learning with numerically stable incremental statistics, and (e) a repeatable scenario replay framework for software validation.

Experimental evaluation using 622 automated tests and five deterministic synthetic scenarios confirms that the pipeline produces reproducible state trajectories, handles degraded and missing sensor data gracefully, and completes within seconds. The multi-sensor evidence aggregation approach provides five distinct escalation levels compared with the binary outcome of a single-threshold classifier.

Current limitations are significant: all validation uses synthetic data, no real flood events have been processed, all thresholds are hand-selected without calibration, and the RAI/AWE indicators have not been validated as predictive measures. The system is a research prototype that requires field validation with calibrated sensors and historical event data before any operational deployment consideration.

The next validation milestone is the acquisition and processing of a labelled flood-event dataset to evaluate whether the implemented state classification rules produce meaningful state trajectories when applied to real-world observations.

---

## References

[1] UNDRR, "Global Assessment Report on Disaster Risk Reduction 2022: Our World at Risk," United Nations Office for Disaster Risk Reduction, Geneva, 2022.

[2] J. C. Alfieri, P. Salamon, F. Pappenberger, et al., "Operational early warning systems for water-related hazards in Europe," *Environmental Science & Policy*, vol. 21, pp. 35–49, 2012.

[3] A. Mosavi, P. Ozturk, and K. W. Chau, "Flood prediction using machine learning models: Literature review," *Water*, vol. 10, no. 11, article 1536, 2018.

[4] D. Giorgi, I. Nalbantis, and A. Efstratiadis, "A critical review of flood early warning systems," in *Proc. European Water Resources Association*, 2011.

[5] B. Khalaf, Z. Al-Naji, and J. Chahl, "Multi-sensor data fusion for autonomous flood detection," *Sensors*, vol. 22, no. 15, article 5634, 2022.

[6] D. L. Hall and J. Llinas, "An introduction to multisensor data fusion," *Proceedings of the IEEE*, vol. 85, no. 1, pp. 6–23, 1997.

[7] S. L. Dingman, *Physical Hydrology*, 3rd ed. Long Grove, IL, USA: Waveland Press, 2015.

[8] H. L. Cloke and F. Pappenberger, "Ensemble flood forecasting: A review," *Journal of Hydrology*, vol. 375, no. 3–4, pp. 613–626, 2009.

[9] M. Saeed, A. Ali, M. Rashid, et al., "IoT-based smart flood monitoring and early warning system using LoRaWAN," *IEEE Access*, vol. 9, pp. 152516–152527, 2021.

[10] A. Al-Fuqaha, M. Guizani, M. Mohammadi, et al., "Internet of Things: A survey on enabling technologies, protocols, and applications," *IEEE Communications Surveys & Tutorials*, vol. 17, no. 4, pp. 2347–2376, 2015.

[11] V. Chandola, A. Banerjee, and V. Kumar, "Anomaly detection: A survey," *ACM Computing Surveys*, vol. 41, no. 3, article 15, 2009.

[12] R. J. Hyndman and G. Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed. Melbourne, Australia: OTexts, 2021.

[13] V. Hodge and J. Austin, "A survey of outlier detection methodologies," *Artificial Intelligence Review*, vol. 22, no. 2, pp. 85–126, 2004.

[14] F. Castanedo, "A review of data fusion techniques," *The Scientific World Journal*, vol. 2013, article 704504, 2013.

[15] L. A. Klein, *Sensor and Data Fusion: A Tool for Information Assessment and Decision Making*, 2nd ed. Bellingham, WA, USA: SPIE Press, 2012.

[16] D. Harel, "Statecharts: A visual formalism for complex systems," *Science of Computer Programming*, vol. 8, no. 3, pp. 231–274, 1987.

[17] J. Poslad, S. Middleton, F. Chaves, et al., "A semantic IoT early warning system for natural environment crisis management," *IEEE Transactions on Emerging Topics in Computing*, vol. 3, no. 2, pp. 246–257, 2015.

[18] A. Barredo Arrieta, N. Díaz-Rodríguez, J. Del Ser, et al., "Explainable artificial intelligence (XAI): Concepts, taxonomies, opportunities and challenges toward responsible AI," *Information Fusion*, vol. 58, pp. 82–115, 2020.

[19] C. Rudin, "Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead," *Nature Machine Intelligence*, vol. 1, no. 5, pp. 206–215, 2019.

[20] J. Gama, I. Žliobaitė, A. Bifet, et al., "A survey on concept drift adaptation," *ACM Computing Surveys*, vol. 46, no. 4, article 44, 2014.

[21] B. P. Welford, "Note on a method for calculating corrected sums of squares and products," *Technometrics*, vol. 4, no. 3, pp. 419–420, 1962.

[22] T. F. Chan, G. H. Golub, and R. J. LeVeque, "Algorithms for computing the sample variance: Analysis and recommendations," *The American Statistician*, vol. 37, no. 3, pp. 242–247, 1983.

---

## Appendix A: State Classification Rules (Pseudocode)

```
FUNCTION Classify(evidence, config):
    rising_count ← count of parameters with trend = RISING
    anomalous_count ← count of parameters with anomaly_count > 0
    anomaly_ratio ← total_anomalies / total_samples

    IF coverage=1.0 AND anomalous=3 AND rising=3 AND strong_rate:
        RETURN S5

    IF anomalous=3 OR (anomalous≥2 AND rising≥3 AND strong_rate):
        RETURN S4

    IF (rising≥3 AND anomalous≥2) OR (anomalous≥2 AND rising≥2 AND strong_rate):
        RETURN S3

    IF rising≥2 OR anomalous≥2:
        RETURN S2

    IF anomalous≥1 OR rising≥1:
        RETURN S1

    RETURN S0
```

## Appendix B: Configuration Parameters

| Parameter | Default | Unit | Description |
|---|---|---|---|
| anomaly_z_threshold | 2.0 | — | Z-score cutoff for ANOMALOUS classification |
| quality_score_threshold | 0.80 | — | Minimum quality_score for VALID status |
| trend_tolerance | 0.01 | — | Minimum absolute change for trend detection |
| minimum_coverage_for_state | 0.6667 | — | Minimum coverage ratio for standard state evaluation |
| anomaly_ratio_s1 | 0.25 | — | Anomaly ratio threshold for S1 |
| anomaly_ratio_s2 | 0.50 | — | Anomaly ratio threshold for S2 |
| anomaly_ratio_s3 | 0.75 | — | Anomaly ratio threshold for S3 |
| rising_parameter_count_s2 | 2 | count | Minimum rising parameters for S2 |
| rising_parameter_count_s3 | 3 | count | Minimum rising parameters for S3 |
| strong_rising_rainfall | 0.10 | mm/hr/min | Strong rising rate for rainfall |
| strong_rising_water_level | 0.01 | m/min | Strong rising rate for water level |
| strong_rising_soil_moisture | 0.05 | %/min | Strong rising rate for soil moisture |
| RAI weight (coverage) | 0.25 | — | RAI coverage component weight |
| RAI weight (anomaly) | 0.30 | — | RAI anomaly component weight |
| RAI weight (trend) | 0.25 | — | RAI trend component weight |
| RAI weight (state) | 0.20 | — | RAI state component weight |
| AWE base window S1 | 120 | min | Base action window for state S1 |
| AWE base window S2 | 90 | min | Base action window for state S2 |
| AWE base window S3 | 60 | min | Base action window for state S3 |
| AWE base window S4 | 30 | min | Base action window for state S4 |
| AWE base window S5 | 15 | min | Base action window for state S5 |
| AWE compression factor | 0.50 | — | RAI-proportional window compression |
| Alert suppression cooldown | 15 | min | Deduplication suppression interval |

## Appendix C: API Endpoint Summary

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/health` | GET | Health check |
| `/api/v1/observations` | POST | Single observation ingestion |
| `/api/v1/observations/batch` | POST | Batch observation ingestion |
| `/api/v1/baselines/build` | POST | Build baseline profile |
| `/api/v1/anomalies/evaluate` | POST | Evaluate anomaly |
| `/api/v1/features/temporal` | POST | Extract temporal features |
| `/api/v1/state/evaluate` | POST | Evaluate state |
| `/api/v1/decision/evaluate` | POST | RAI + AWE evaluation |
| `/api/v1/explanation/build` | POST | Build decision explanation |
| `/api/v1/pipeline/run` | POST | Run pipeline (Phase 5) |
| `/api/v1/pipeline/evaluate` | POST | Evaluate pipeline (Phase 8) |
| `/api/v1/alerts/create` | POST | Create alert |
| `/api/v1/alerts/dispatch` | POST | Dispatch alert |
| `/api/v1/learning/propose` | POST | Generate learning proposal |
| `/api/v1/learning/approve` | POST | Approve learning proposal |
| `/api/v1/learning/versions` | GET | List baseline versions |
| `/api/v1/observability/runs` | GET | List pipeline runs |
| `/api/v1/observability/runs/{id}` | GET | Get pipeline run trace |
| `/api/v1/replay/run` | POST | Run scenario replay |
| `/api/v1/replay/scenarios` | GET | List available scenarios |

## Appendix D: Reproducibility Instructions

See `REPRODUCIBILITY.md` in the `research_paper/` directory for complete step-by-step instructions.
