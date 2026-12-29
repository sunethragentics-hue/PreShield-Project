# Baseline Deviation & Anomaly Detection Foundation

> **Phase**: 4A.2  
> **Status**: Complete & Verified  
> **Module**: `engine.anomaly`  
> **Scope**: Pure analytical baseline deviation and statistical anomaly detection.

---

## 1. Overview & Architectural Boundaries

Phase 4A.2 introduces the statistical anomaly detection layer for **PRE-SHIELD** (*Predictive Self-Learning Pre-Disaster State & Action-Window System*).

```
Canonical Observation
        ↓
QualityEvaluator (engine.quality)
        ↓
   VALID Observation
        ↓
Historical BaselineProfile (engine.baseline)
        ↓
AnomalyDetector (engine.anomaly)
        ↓
AnomalyAssessment (NORMAL, ANOMALOUS, INSUFFICIENT_BASELINE, INSUFFICIENT_QUALITY)
```

### Critical Prototype Disclaimers

> [!IMPORTANT]
> **Phase 4A.2 detects statistical deviation from a historical baseline. It does not determine flood risk, disaster state, prediction probability, or recommended action.**

> [!WARNING]
> **The z-score threshold used in this prototype is synthetic and is NOT a real-world flood threshold.**

---

## 2. Inputs & Outputs

### Inputs
1. **Observation** (`backend.app.models.observation.Observation`):
   Canonical observation record containing `observation_id`, `site_id`, `parameter`, `value`, `unit`, `quality_score`, `reliability_score`, and UTC `timestamp`.
2. **BaselineProfile** (`engine.baseline.models.BaselineProfile`):
   Descriptive statistical profile containing `site_id`, `parameter`, `sample_count`, `mean`, `standard_deviation`, `minimum`, `maximum`, and temporal window bounds.

### Output
- **AnomalyAssessment** (`engine.anomaly.models.AnomalyAssessment`):
  Immutable analytical result containing:
  - `observation_id`: UUID
  - `site_id`: str
  - `parameter`: ParameterType
  - `status`: `AnomalyStatus` (`NORMAL`, `ANOMALOUS`, `INSUFFICIENT_BASELINE`, `INSUFFICIENT_QUALITY`)
  - `value`: float
  - `baseline_mean`: float | None
  - `baseline_standard_deviation`: float | None
  - `deviation`: float | None
  - `z_score`: float | None
  - `evaluated_at`: datetime (UTC)
  - `reasons`: list[str]

---

## 3. Mathematical & Statistical Definitions

### 1. Deviation
Arithmetic difference between the observed value and the historical baseline mean:
$$\text{deviation} = \text{observation.value} - \text{baseline.mean}$$

### 2. Standardized Score (z-score)
When historical population standard deviation $\sigma > 0$:
$$z = \frac{\text{deviation}}{\sigma} = \frac{\text{observation.value} - \mu}{\sigma}$$

### 3. Synthetic Anomaly Threshold
The detector compares the absolute z-score against a configurable synthetic prototype parameter (default: $\tau_z = 2.0$):
$$\text{Status} = \begin{cases} \text{ANOMALOUS} & \text{if } |z| \ge \tau_z \\ \text{NORMAL} & \text{if } |z| < \tau_z \end{cases}$$

---

## 4. Zero-Standard-Deviation Handling

When a baseline profile has zero variance ($\sigma = 0.0$):
1. If $\text{observation.value} == \text{baseline.mean}$:
   - Status: `NORMAL`
   - $z = 0.0$
   - Reason: `"Baseline standard deviation is zero; observation exactly equals baseline mean."`
2. If $\text{observation.value} \ne \text{baseline.mean}$:
   - Status: `ANOMALOUS`
   - $z = \text{None}$ (division by zero avoided)
   - Reason: `"Baseline standard deviation is zero; observation deviates from zero-variance baseline mean."`

---

## 5. Quality Integration Gate

Anomaly detection does not duplicate data quality rules. It delegates technical hygiene evaluation directly to `QualityEvaluator`:
- **`VALID` observation**: Eligible for baseline deviation and anomaly analysis.
- **`DEGRADED` observation**: Telemetry quality or reliability score $< 0.80$. The detector emits status `INSUFFICIENT_QUALITY` and does NOT perform analytical anomaly classification.
- **`INVALID` observation**: Telemetry contains structural violations (unit mismatch, non-finite values, coordinate violations). The detector emits status `INSUFFICIENT_QUALITY`.

---

## 6. Baseline Validation Gate

Before evaluating mathematical deviation, the detector verifies baseline integrity:
1. Baseline profile must not be `None`.
2. `observation.site_id == baseline.site_id` (Site mismatch produces `INSUFFICIENT_BASELINE`).
3. `observation.parameter == baseline.parameter` (Parameter mismatch produces `INSUFFICIENT_BASELINE`).
4. `baseline.sample_count > 0`.
5. `baseline.mean`, `baseline.standard_deviation`, `baseline.minimum`, and `baseline.maximum` must be finite numbers.

If any baseline check fails, the detector emits `INSUFFICIENT_BASELINE` without fabricating values.

---

## 7. Batch Detection Behavior

`AnomalyDetector.detect_batch()` takes a list of observations and a list of baseline profiles:
- Indexes baseline profiles into a hash map keyed by `(site_id, parameter)`.
- Matches each observation to its corresponding baseline profile independently of array position or order.
- Returns an `AnomalyAssessment` for each observation in the exact order received.

---

## 8. Verification REST API

A minimal prototype verification endpoint is provided:
- **Endpoint**: `POST /api/v1/anomalies/evaluate`
- **Request Body**:
  ```json
  {
    "observation": {
      "observation_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
      "timestamp": "2026-01-01T12:00:00Z",
      "site_id": "SITE_ALPHA",
      "source_id": "source_01",
      "parameter": "rainfall",
      "value": 15.0,
      "unit": "mm/hr",
      "quality_score": 1.0,
      "reliability_score": 1.0
    },
    "baseline": {
      "profile_id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
      "site_id": "SITE_ALPHA",
      "parameter": "rainfall",
      "sample_count": 10,
      "mean": 10.0,
      "standard_deviation": 2.0,
      "minimum": 5.0,
      "maximum": 15.0,
      "start_time": "2026-01-01T00:00:00Z",
      "end_time": "2026-01-01T10:00:00Z"
    }
  }
  ```
- **Response (`HTTP 200 OK`)**:
  ```json
  {
    "observation_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "site_id": "SITE_ALPHA",
    "parameter": "rainfall",
    "status": "ANOMALOUS",
    "value": 15.0,
    "baseline_mean": 10.0,
    "baseline_standard_deviation": 2.0,
    "deviation": 5.0,
    "z_score": 2.5,
    "evaluated_at": "2026-09-17T17:05:00Z",
    "reasons": [
      "Absolute z-score 2.5000 meets or exceeds synthetic prototype threshold 2.0000 (deviation: +5.0000)."
    ]
  }
  ```

---

## 9. Architectural Isolation & Limitations

1. **Zero Database Coupling**: `AnomalyDetector` is a pure analytical class. It has zero imports of `SQLAlchemy`, PostgreSQL drivers, or ORM sessions.
2. **Zero Framework/Simulator Coupling**: Does not import `FastAPI`, `httpx`, or simulator modules.
3. **Canonical Contract Immutability**: `backend/app/models/observation.py` is never modified.
4. **Out of Scope for Phase 4A.2**:
   - Temporal trend velocity ($\Delta v / \Delta t$)
   - Cross-sensor evidence fusion
   - Hazard states (S0–S5)
   - Confidence scoring
   - Risk scoring / Action Window Engine (AWE)
   - Alerts and notifications
