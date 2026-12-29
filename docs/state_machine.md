# Hazard State Machine & Decision Foundation

> **Phase**: 4C  
> **Status**: Complete & Verified  
> **Module**: `engine.state`  
> **Scope**: Pure analytical hazard state classification (S0-S5), transition graph enforcement, and decision foundation.

---

## 1. Overview & Architectural Boundaries

Phase 4C builds the deterministic state transition and decision foundation for **PRE-SHIELD** (*Predictive Self-Learning Pre-Disaster State & Action-Window System*). It consumes the multi-sensor evidence layer (`EvidenceSnapshot`) and supporting anomaly assessments produced by Phase 4B to classify site conditions into deterministic prototype hazard states (S0 through S5).

```
Canonical Observation
        ↓
QualityEvaluator (engine.quality)
        ↓
    VALID Observation
        ↓
Historical Baseline (engine.baseline)
        ↓
AnomalyDetector (engine.anomaly)
        ↓
TemporalFeatureBuilder (engine.features.temporal)
        ↓
EvidenceAggregator (engine.features.evidence)
        ↓
EvidenceSnapshot (rainfall, water_level, soil_moisture, coverage_ratio)
        ↓
StateClassifier (engine.state.classifier)
        ↓
Candidate StateLevel (S0–S5) + Analytical Rationale
        ↓
StateTransitionValidator (engine.state.transitions)
        ↓
StateEngine (engine.state.engine)
        ↓
StateAssessment (immutable, explainable)
```

### Critical Prototype Disclaimers

> [!IMPORTANT]
> **All hazard state classifications (S0 through S5), thresholds, and rules in this phase are synthetic prototype state-machine models designed strictly for software verification and state graph validation. They are NOT real-world flood emergency classifications, civil defense alerts, or disaster declarations.**

> [!WARNING]
> **Phase 4C does NOT implement flood probability prediction, Risk-to-Action Index (RAI), Action-Window Estimation (AWE), public alert generation, SMS/WhatsApp/email dispatch, machine-learning model training, or automatic emergency actuation.**

---

## 2. Hazard State Definitions (S0 through S5)

The system defines six discrete, ordered hazard states:

| State | Level Name | Synthetic Prototype Description | Classification Criteria |
| :--- | :--- | :--- | :--- |
| **S0** | `Baseline / Normal` | Normal baseline state. Monitored channels exhibit normal, stable, or receding baseline behavior. | 0 anomalous parameters, stable or falling trends, all channels within normal baseline envelope. |
| **S1** | `Early Advisory` | Single-channel deviation evidence. Early divergence detected on one parameter. | 1 anomalous channel OR 1 rising trend OR anomaly ratio exceeding early threshold ($\ge 0.25$). |
| **S2** | `Multi-Sensor Confirmation` | Multi-sensor confirmation. Multiple channels exhibit coordinated worsening trends or anomalies. | At least 2 anomalous channels OR at least 2 rising channels OR moderate anomaly ratio ($\ge 0.50$). |
| **S3** | `Significant Escalation` | Coordinated multi-channel worsening across telemetry streams. | All 3 channels rising with $\ge 2$ anomalous channels, OR $\ge 2$ anomalous channels with elevated rates, OR high anomaly ratio ($\ge 0.75$). |
| **S4** | `High Severity` | Severe multi-sensor escalation across all channels with sustained worsening trends. | All 3 parameters anomalous OR $\ge 2$ anomalous with all 3 rising and strong rising rates on key parameters (water level $\ge 0.01$ m/min or rainfall $\ge 0.10$ mm/hr/min). |
| **S5** | `Extreme Severity` | Peak synthetic prototype state across all monitored channels. | Full parameter coverage ($1.0$), all 3 parameters anomalous, all 3 parameters rising, with strong rising rates. |

---

## 3. State Transition Graph & Enforcement

### Deterministic State Transition Rules

The state transition graph enforces single-step escalation and single-step de-escalation (recovery). Multi-step jumps are strictly blocked by `StateTransitionValidator` and raise `StateTransitionError`.

```
       ┌──────┐      ┌──────┐      ┌──────┐      ┌──────┐      ┌──────┐      ┌──────┐
       │      │ ───> │      │ ───> │      │ ───> │      │ ───> │      │ ───> │      │
       │  S0  │      │  S1  │      │  S2  │      │  S3  │      │  S4  │      │  S5  │
       │      │ <─── │      │ <─── │      │ <─── │      │ <─── │      │ <─── │      │
       └──────┘      └──────┘      └──────┘      └──────┘      └──────┘      └──────┘
        ↺ self        ↺ self        ↺ self        ↺ self        ↺ self        ↺ self
```

### Transition Matrix

| From \ To | S0 | S1 | S2 | S3 | S4 | S5 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **None** (Initial) | **Allowed** | **Allowed** | **Allowed** | **Allowed** | **Allowed** | **Allowed** |
| **S0** | **Allowed** | **Allowed** | Disallowed | Disallowed | Disallowed | Disallowed |
| **S1** | **Allowed** | **Allowed** | **Allowed** | Disallowed | Disallowed | Disallowed |
| **S2** | Disallowed | **Allowed** | **Allowed** | **Allowed** | Disallowed | Disallowed |
| **S3** | Disallowed | Disallowed | **Allowed** | **Allowed** | **Allowed** | Disallowed |
| **S4** | Disallowed | Disallowed | Disallowed | **Allowed** | **Allowed** | **Allowed** |
| **S5** | Disallowed | Disallowed | Disallowed | Disallowed | **Allowed** | **Allowed** |

### Key Properties
1. **Single-Step Progression**: State increases at most by $+1$ per evaluation cycle (e.g., $S1 \rightarrow S2$).
2. **Controlled Recovery**: State decreases at most by $-1$ per evaluation cycle (e.g., $S3 \rightarrow S2$).
3. **State Invariance (Self-Transition)**: Maintaining current state is always permitted (e.g., $S2 \rightarrow S2$).
4. **Initial Assessment**: When `previous_state` is `None`, any candidate state is accepted without transition rejection.
5. **Deterministic Rejection**: Any prohibited jump (e.g., $S0 \rightarrow S2$ or $S5 \rightarrow S2$) immediately halts evaluation with a detailed `StateTransitionError`.

---

## 4. Data Models

### `StateLevel` (`engine.state.models.StateLevel`)
```python
class StateLevel(str, Enum):
    S0 = "S0"
    S1 = "S1"
    S2 = "S2"
    S3 = "S3"
    S4 = "S4"
    S5 = "S5"
```

### `StateAssessment` (`engine.state.models.StateAssessment`)
Immutable Pydantic model (`frozen=True`, `extra="forbid"`):
- `site_id`: Monitoring site identifier.
- `timestamp`: UTC observation timestamp of the supporting evidence.
- `state`: Evaluated `StateLevel` (S0–S5).
- `previous_state`: Prior state level, or `None` if initial.
- `state_changed`: Boolean flag indicating whether state transitioned or was initialized.
- `evidence_coverage`: Fraction of canonical parameters available ($0.0$ to $1.0$).
- `anomaly_count`: Total anomalous valid observations across all channels.
- `anomalous_parameters`: List of anomalous `ParameterType`s in canonical order.
- `supporting_reasons`: Deterministic list of human-readable rationale strings.
- `evaluated_at`: UTC evaluation timestamp.

> [!NOTE]
> `StateAssessment` explicitly excludes `risk_score`, `probability`, `alert_level`, `action_window`, `rai`, and `awe` fields to preserve architectural separation.

---

## 5. Architectural Isolation

The `engine.state` package maintains strict computational purity:
- **Zero Database Persistence**: State evaluation is an in-memory, deterministic calculation. Assessments are NOT persisted to the database.
- **Zero Disallowed Imports**: Verified by AST inspection against `fastapi`, `sqlalchemy`, `psycopg`, `psycopg2`, `simulator`, `requests`, and `httpx`.
- **In-Memory History**: `StateHistory` is provided strictly as a test/demonstration harness.
- **Explainability**: Every state assessment includes deterministic `supporting_reasons` describing the exact channel signals, rates of change, and anomaly counts that triggered the decision.

---

## 6. REST API Endpoint

### `POST /api/v1/state/evaluate`

Evaluates a multi-sensor evidence snapshot, performs candidate classification, and validates state graph rules.

#### Request Payload
```json
{
  "evidence_snapshot": { ... },
  "anomaly_assessments": [],
  "previous_state": "S1"
}
```

#### Successful Response (HTTP 200)
```json
{
  "site_id": "SITE_001",
  "timestamp": "2026-01-01T12:00:00Z",
  "state": "S2",
  "previous_state": "S1",
  "state_changed": true,
  "evidence_coverage": 1.0,
  "anomaly_count": 2,
  "anomalous_parameters": ["rainfall", "water_level"],
  "supporting_reasons": [
    "Multiple supporting indicators: 2 channels rising, 2 anomalous channels (['rainfall', 'water_level'])."
  ],
  "evaluated_at": "2026-09-17T17:24:28.912680Z"
}
```

#### Disallowed Transition Response (HTTP 400)
```json
{
  "error": {
    "code": "INVALID_STATE_TRANSITION",
    "message": "Disallowed state transition from 'S0' to 'S2'. Allowed target states from 'S0': ['S0', 'S1']",
    "details": {}
  }
}
```
