# PRE-SHIELD Data Quality Evaluation Engine

> [!IMPORTANT]
> **Data Quality Boundary**:
> This module performs strictly **technical data hygiene evaluation**. It does **NOT** evaluate hazard status, risk levels, or anomaly detection. An observation marked `VALID` means it satisfies structural and data-quality criteria; it does not indicate whether conditions are safe or hazardous.
>
> **Canonical Contract Protection**:
> Evaluation assessments are stored in a distinct `QualityAssessment` model ([engine/quality/models.py](file:///c:/Users/Tushar/Desktop/agentics%20project/engine/quality/models.py)). No quality-analysis attributes or flags are added to the canonical `Observation` model.

---

## 1. Quality Architecture

```
[Canonical Observation (Raw / Ingested)]
                   │
                   ▼
       [QualityEvaluator.evaluate]
       ├── Score Range Checks [0.0, 1.0]
       ├── Finite Value Validation
       ├── Parameter-Unit Correspondence
       ├── Coordinate Bounds Check
       └── Valid Score Threshold (>= 0.80)
                   │
                   ▼
          [QualityAssessment]
          ├── observation_id: UUID
          ├── status: VALID | DEGRADED | INVALID
          ├── reasons: list[str]
          └── evaluated_at: UTC timestamp
```

The evaluator is implemented in [engine/quality/evaluator.py](file:///c:/Users/Tushar/Desktop/agentics%20project/engine/quality/evaluator.py) as a pure computational module with zero database, framework, or simulator dependencies.

---

## 2. Quality Classifications

| Status | Interpretation | Action in Analytics |
| :--- | :--- | :--- |
| **`VALID`** | High-integrity telemetry: structurally valid, finite value, parameter-unit match, and both `quality_score >= 0.80` and `reliability_score >= 0.80`. | Included in baseline modeling, anomaly detection, and state calculations. |
| **`DEGRADED`** | Structurally compliant observation with low confidence (`quality_score < 0.80` or `reliability_score < 0.80`). | Excluded from baseline profile construction; may be flagged for maintenance. |
| **`INVALID`** | Non-finite values (NaN, Inf), unsupported parameter, parameter-unit mismatch, or coordinates out of bounds. | Rejected from analytical pipelines. |

---

## 3. Evaluated Quality Rules

1. **Quality Score Range**: $0.0 \le \text{quality\_score} \le 1.0$.
2. **Reliability Score Range**: $0.0 \le \text{reliability\_score} \le 1.0$.
3. **Finite Measurement Values**: `math.isfinite(value)` must be true (NaN, $+\infty$, $-\infty$ are strictly rejected).
4. **Valid Timestamps**: Must be a valid datetime instance.
5. **Supported Parameters & Units**:
   - `rainfall` $\rightarrow$ `mm/hr`
   - `water_level` $\rightarrow$ `m`
   - `soil_moisture` $\rightarrow$ `%`
6. **Geographic Coordinate Bounds**:
   - Latitude $\in [-90.0, 90.0]$
   - Longitude $\in [-180.0, 180.0]$
7. **Optional Sensor ID**: `sensor_id=None` is explicitly accepted to support virtual or aggregate basin stations.

---

## 4. Usage Example

```python
from engine.quality import QualityEvaluator, QualityStatus

assessment = QualityEvaluator.evaluate(observation)
if assessment.status == QualityStatus.VALID:
    print("Telemetry is valid for baseline modeling.")
elif assessment.status == QualityStatus.DEGRADED:
    print(f"Telemetry degraded: {assessment.reasons}")
else:
    print(f"Telemetry invalid: {assessment.reasons}")
```
