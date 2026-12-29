# Risk/Action Intelligence (RAI) & Action Window Estimation (AWE) Foundation

> **Phase**: 4D  
> **Status**: Complete & Verified  
> **Module**: `engine.decision`  
> **Scope**: Pure analytical Risk/Action Intelligence (RAI) calculation and Action Window Estimation (AWE).

---

## 1. Overview & Architectural Boundaries

Phase 4D builds the **RAI (Risk/Action Intelligence)** and **AWE (Action Window Estimation)** analytical foundation on top of the completed Phase 4C state machine and Phase 4B multi-sensor evidence pipeline.

```
Observation
    ↓
QualityEvaluator (engine.quality)
    ↓
Historical Baseline (engine.baseline)
    ↓
AnomalyDetector (engine.anomaly)
    ↓
TemporalFeatureBuilder (engine.features.temporal)
    ↓
EvidenceAggregator (engine.features.evidence)
    ↓
EvidenceSnapshot (rainfall, water_level, soil_moisture, coverage)
    ↓
StateMachine / StateAssessment (engine.state)
    ↓
RAICalculator (engine.decision.rai)
    ↓
RAIAssessment
    ↓
AWEEstimator (engine.decision.awe)
    ↓
AWEAssessment
```

### Critical Prototype Disclaimer

> [!IMPORTANT]
> **All RAI values, confidence values, AWE calculations, thresholds and time windows are synthetic prototype parameters for software validation. They are NOT real-world flood thresholds, flood probabilities, emergency risk scores, evacuation times, or emergency action recommendations.**

> [!WARNING]
> **Phase 4D implements zero flood probability prediction, zero machine learning or neural networks, zero alert generation (SMS, WhatsApp, email), zero evacuation recommendations, zero emergency commands, and zero automatic actuation.**

---

## 2. Risk/Action Intelligence (RAI) Engine

### Purpose
RAI provides a transparent, deterministic, bounded synthetic index ($[0.0, 1.0]$) combining multi-sensor evidence coverage, telemetry anomaly count, directional trends, and the evaluated hazard state level.

### Mathematical Formula

$$\text{RAI} = 0.25 \cdot C_{\text{coverage}} + 0.30 \cdot C_{\text{anomaly}} + 0.25 \cdot C_{\text{trend}} + 0.20 \cdot C_{\text{state}}$$

$$\text{RAI} \in [0.0, 1.0]$$

#### 1. Coverage Component ($C_{\text{coverage}}$)
Reflects the proportion of supported canonical parameters available in the evidence snapshot:
$$C_{\text{coverage}} = \text{evidence.coverage\_ratio} = \frac{\text{len}(\text{available\_parameters})}{3.0}$$

#### 2. Anomaly Component ($C_{\text{anomaly}}$)
Scales linearly with total anomalous observations up to a prototype saturation cap of 10:
$$C_{\text{anomaly}} = \min\left(\frac{\text{evidence.anomaly\_count}}{10.0}, 1.0\right)$$

#### 3. Trend Component ($C_{\text{trend}}$)
Proportion of available parameter features currently exhibiting a `TrendDirection.RISING` trend:
$$C_{\text{trend}} = \frac{\text{rising\_parameter\_count}}{3.0}$$

#### 4. State Component ($C_{\text{state}}$)
Linear mapping of the discrete Phase 4C state levels ($S0$ to $S5$):

| State Level | Integer Mapping ($S_k$) | State Component ($C_{\text{state}} = S_k / 5.0$) |
| :---: | :---: | :---: |
| **S0** | 0 | $0.00$ |
| **S1** | 1 | $0.20$ |
| **S2** | 2 | $0.40$ |
| **S3** | 3 | $0.60$ |
| **S4** | 4 | $0.80$ |
| **S5** | 5 | $1.00$ |

### Confidence Indicator Calculation
The prototype confidence indicator combines telemetry coverage with data quality factor:
$$\text{confidence} = 0.5 \cdot \text{evidence.coverage\_ratio} + 0.5 \cdot \text{quality\_factor}$$

where $\text{quality\_factor}$ represents the proportion of available features satisfying:
$$\text{sample\_count} \ge 2 \quad \text{AND} \quad \text{trend\_direction} \ne \text{INSUFFICIENT\_DATA}$$

$$\text{confidence} \in [0.0, 1.0]$$

> [!NOTE]
> This confidence value is **NOT** a probability. It is an analytical indicator of evidence completeness and consistency.

---

## 3. Action Window Estimation (AWE) Engine

### Purpose
AWE provides a synthetic, deterministic time-window calculation representing the estimated remaining duration before progressive escalation under the synthetic state model.

### State Rules & Base Windows

| State Level | Base Window ($W_{\text{base}}$) | Status | Estimated Window Calculation |
| :---: | :---: | :---: | :---: |
| **S0** | N/A | `NOT_APPLICABLE` | $\text{None}$ (Normal conditions) |
| **S1** | 120.0 min | `ESTIMATED` | $W_{\text{base}} \cdot (1.0 - 0.5 \cdot \text{RAI})$ |
| **S2** | 90.0 min | `ESTIMATED` | $W_{\text{base}} \cdot (1.0 - 0.5 \cdot \text{RAI})$ |
| **S3** | 60.0 min | `ESTIMATED` | $W_{\text{base}} \cdot (1.0 - 0.5 \cdot \text{RAI})$ |
| **S4** | 30.0 min | `ESTIMATED` | $W_{\text{base}} \cdot (1.0 - 0.5 \cdot \text{RAI})$ |
| **S5** | 15.0 min | `ESTIMATED` | $W_{\text{base}} \cdot (1.0 - 0.5 \cdot \text{RAI})$ |

### Mathematical Formula ($S1$ through $S5$)

$$W_{\text{est}} = W_{\text{base}} \cdot (1.0 - 0.5 \cdot \text{RAI})$$

Clamped strictly:
$$1.0 \le W_{\text{est}} \le W_{\text{base}}$$

### RAI / AWE Mathematical Relationship
Higher synthetic RAI scores result in shorter synthetic action windows.
- At $\text{RAI} = 0.0$: $W_{\text{est}} = W_{\text{base}}$ (full window).
- At $\text{RAI} = 1.0$: $W_{\text{est}} = 0.5 \cdot W_{\text{base}}$ (compressed window).
- Clamped to minimum $1.0$ minute so the window is never zero or negative.

### Zero Evidence & Insufficient Data Handling
If $\text{evidence.coverage\_ratio} == 0.0$ or $\text{len}(\text{evidence.available\_parameters}) == 0$:
- `status`: `INSUFFICIENT_EVIDENCE`
- `estimated_window_minutes`: `None`
- Rationale explicitly notes that zero evidence prevents window estimation without fabricating arbitrary data.

---

## 4. Data Models (`engine/decision/models.py`)

### `RAIAssessment` (Immutable Pydantic Model)
```python
class RAIAssessment(BaseModel):
    assessment_id: UUID = Field(default_factory=uuid4)
    site_id: str
    state: StateLevel
    evidence_coverage: float
    anomaly_ratio: float
    rising_parameter_count: int
    anomalous_parameter_count: int
    rai_score: float
    confidence: float
    computed_at: datetime
    reasons: list[str]

    model_config = ConfigDict(frozen=True, extra="forbid")
```

### `AWEAssessment` (Immutable Pydantic Model)
```python
class AWEAssessment(BaseModel):
    assessment_id: UUID = Field(default_factory=uuid4)
    site_id: str
    state: StateLevel
    rai_score: float
    estimated_window_minutes: float | None
    confidence: float
    status: AWEStatus
    computed_at: datetime
    reasons: list[str]

    model_config = ConfigDict(frozen=True, extra="forbid")
```

---

## 5. REST API Endpoint

### `POST /api/v1/decision/evaluate`

Accepts a state assessment and evidence snapshot, computes RAI and AWE in-memory, and returns both assessments with zero database persistence.

#### Request Payload
```json
{
  "state_assessment": {
    "site_id": "BASIN_NORTH_01",
    "timestamp": "2026-01-01T12:00:00Z",
    "state": "S3",
    "previous_state": "S2",
    "state_changed": true,
    "evidence_coverage": 1.0,
    "anomaly_count": 5,
    "anomalous_parameters": ["rainfall", "water_level"],
    "supporting_reasons": ["Strong multi-sensor worsening evidence"]
  },
  "evidence": {
    "site_id": "BASIN_NORTH_01",
    "timestamp": "2026-01-01T12:00:00Z",
    "rainfall_feature": { ... },
    "water_level_feature": { ... },
    "soil_moisture_feature": { ... },
    "available_parameters": ["rainfall", "water_level", "soil_moisture"],
    "missing_parameters": [],
    "coverage_ratio": 1.0,
    "anomaly_count": 5,
    "anomalous_parameters": ["rainfall", "water_level"]
  }
}
```

#### Response Payload (HTTP 200)
```json
{
  "rai": {
    "assessment_id": "c1f7b054-...",
    "site_id": "BASIN_NORTH_01",
    "state": "S3",
    "evidence_coverage": 1.0,
    "anomaly_ratio": 0.3333,
    "rising_parameter_count": 3,
    "anomalous_parameter_count": 2,
    "rai_score": 0.7700,
    "confidence": 1.0,
    "computed_at": "2026-09-17T17:38:00Z",
    "reasons": [
      "Evidence coverage: 1.00 (3/3 parameters available).",
      "Anomaly contribution: 5 total anomalous observation(s) across 2 channel(s) (component: 0.50).",
      "Trend contribution: 3/3 parameter(s) exhibiting RISING trend (component: 1.00).",
      "State contribution: S3 (state level 3/5, component: 0.60).",
      "Evaluated synthetic prototype RAI score: 0.7700.",
      "Synthetic prototype confidence indicator: 1.00 (quality factor: 1.00)."
    ]
  },
  "awe": {
    "assessment_id": "e4299ca2-...",
    "site_id": "BASIN_NORTH_01",
    "state": "S3",
    "rai_score": 0.7700,
    "estimated_window_minutes": 36.90,
    "confidence": 1.0,
    "status": "ESTIMATED",
    "computed_at": "2026-09-17T17:38:00Z",
    "reasons": [
      "Synthetic prototype action window evaluated for state S3 with base window 60 minutes.",
      "Synthetic RAI score (0.7700) adjusted action window to 36.90 minutes.",
      "Synthetic prototype confidence indicator: 1.00."
    ]
  }
}
```

---

## 6. Architectural Isolation

The decision engine conforms strictly to PRE-SHIELD isolation standards:
1. **Zero Database Dependencies**: No imports of `sqlalchemy`, `psycopg`, or `psycopg2`. No database tables are read or written.
2. **Zero Framework Coupling**: Pure Python + Pydantic implementation. `fastapi`, `httpx`, and `requests` are never imported inside `engine/decision`.
3. **Zero Simulator Coupling**: Verified via static AST analysis in `test_decision_api.py`.
4. **Canonical Contract Immutability**: `backend/app/models/observation.py` was completely untouched.
