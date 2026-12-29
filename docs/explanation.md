# Decision Explanation & Evidence Traceability Foundation

> **Phase**: 4E  
> **Status**: Complete & Verified  
> **Module**: `engine.explanation`  
> **Scope**: Pure analytical decision explanation and evidence traceability layer.

---

## 1. Overview & Purpose

Phase 4E establishes the **Decision Explanation & Evidence Traceability Foundation** for the PRE-SHIELD platform. The explanation layer provides a human-readable and machine-readable explanation of **WHY** the preceding analytical pipeline (Phases 4A through 4D) produced its results, while maintaining full backward traceability to contributing canonical observations and parameters.

### Critical Prototype Disclaimer

> [!IMPORTANT]
> **Phase 4E is a synthetic analytical explanation and traceability foundation. It explains existing analytical outputs but does not constitute real-world flood prediction, emergency decision-making, alerting, or disaster-response authorization.**

> [!WARNING]
> **Phase 4E implements ZERO new risk scoring, ZERO new anomaly calculations, ZERO new RAI/AWE formulas, ZERO alert generation (SMS, WhatsApp, email), ZERO evacuation instructions, ZERO emergency dispatching, and ZERO automated actuator control.**

---

## 2. Position in the PRE-SHIELD Pipeline

Phase 4E sits strictly at the end of the analytical evaluation pipeline, consuming detached result objects from previous phases without mutating them or changing decision logic:

```
Canonical Observation (backend/app/models/observation.py)
        ↓
QualityEvaluator (engine/quality)
        ↓
Historical Baseline (engine/baseline)
        ↓
AnomalyDetector (engine/anomaly)
        ↓
TemporalFeatureBuilder (engine/features/temporal)
        ↓
EvidenceAggregator (engine/features/evidence)
        ↓
EvidenceSnapshot (rainfall, water_level, soil_moisture, coverage_ratio)
        ↓
Hazard State Classification S0–S5 (engine/state)
        ↓
StateAssessment (state, previous_state, state_changed, supporting_reasons)
        ↓
Risk/Action Intelligence — RAI (engine/decision/rai)
        ↓
Action Window Estimation — AWE (engine/decision/awe)
        ↓
Phase 4E: DecisionExplanationBuilder (engine/explanation/builder)
        ↓
DecisionExplanation (structured factors + evidence trace)
```

---

## 3. Data Models (`engine/explanation/models.py`)

All models in `engine/explanation/models.py` are strictly defined with:
```python
model_config = ConfigDict(frozen=True, extra="forbid")
```

### `ExplanationFactor`
Structured, machine-readable factor detailing individual components of the decision context:
- `factor: str`: Machine-readable identifier (e.g. `"evidence_coverage"`, `"state_transition"`, `"rainfall_trend"`, `"rai_score"`).
- `value: str`: Observed analytical value or classification string.
- `description: str`: Descriptive, non-alarmist human-readable explanation.

### `EvidenceTrace`
Traceability container explicitly linking back to contributing telemetry:
- `observation_ids: list[UUID]`: Explicit list of canonical observation UUIDs contributing to the evaluation window (or empty list if omitted).
- `parameters: list[ParameterType]`: Canonical parameters evaluated in the evidence snapshot.
- `anomaly_count: int`: Total anomalous valid observations supporting the decision.
- `coverage_ratio: float`: Fraction of canonical parameters available $[0.0, 1.0]$.

### `DecisionExplanation`
Master immutable explanation record:
- `explanation_id: UUID`: Unique explanation identifier (default factory: `uuid4()`).
- `site_id: str`: Monitoring site code.
- `timestamp: datetime`: UTC timestamp of evaluated observation/evidence context.
- `state: StateLevel`: Evaluated hazard state ($S0$–$S5$).
- `previous_state: StateLevel | None`: Prior state before this evaluation.
- `state_changed: bool`: Whether state changed during evaluation.
- `evidence_coverage: float`: Evidence coverage ratio $[0.0, 1.0]$.
- `anomaly_count: int`: Total anomalous valid observations.
- `anomalous_parameters: list[ParameterType]`: Parameters exhibiting anomalous behavior.
- `rising_parameters: list[ParameterType]`: Parameters exhibiting a `RISING` trend.
- `falling_parameters: list[ParameterType]`: Parameters exhibiting a `FALLING` trend.
- `stable_parameters: list[ParameterType]`: Parameters exhibiting a `STABLE` trend.
- `rai_score: float | None`: Supporting synthetic prototype RAI score $[0.0, 1.0]$.
- `rai_confidence: float | None`: Supporting synthetic prototype RAI confidence $[0.0, 1.0]$.
- `awe_status: str | None`: Supporting synthetic prototype AWE status (`ESTIMATED`, `INSUFFICIENT_EVIDENCE`, `NOT_APPLICABLE`).
- `awe_estimated_minutes: float | None`: Supporting synthetic prototype action window in minutes.
- `primary_rationale: str`: Preserved human-readable primary rationale from the state machine.
- `factors: list[ExplanationFactor]`: List of machine-readable evidence factors.
- `trace: EvidenceTrace`: Traceability context.
- `created_at: datetime`: UTC timestamp of explanation assembly.

---

## 4. Analytical Builder (`engine/explanation/builder.py`)

`DecisionExplanationBuilder` operates as a pure, stateless summarizer:

### Rationale Preservation
- If `StateAssessment.supporting_reasons` contains reasons, they are preserved verbatim as `primary_rationale`.
- If reasons are absent:
  - $S0$: `"All monitored telemetry channels exhibit normal, stable, or receding baseline behavior."`
  - State changed ($S_a \rightarrow S_b$): `"State transitioned from S_a to S_b based on the existing multi-sensor evidence assessment."`
  - State unchanged ($S_k$): `"State remained S_k because the existing evidence assessment did not satisfy a state transition condition."`

### Trend Extraction Without Recalculation
- Reads existing `TrendDirection` (`RISING`, `FALLING`, `STABLE`) directly from `rainfall_feature`, `water_level_feature`, and `soil_moisture_feature`.
- Categorizes parameters into `rising_parameters`, `falling_parameters`, and `stable_parameters` in canonical order.
- Features with `INSUFFICIENT_DATA` or missing features (`None`) are omitted without error or fabrication.

### RAI & AWE Propagation
- Copies existing `rai_score` and `confidence` from `RAIAssessment` if supplied; sets `None` if absent.
- Copies existing `status` and `estimated_window_minutes` from `AWEAssessment` if supplied; sets `None` if absent.
- Never recalculates or modifies synthetic scores or time windows.

---

## 5. REST Verification API

### Endpoint: `POST /api/v1/explanation/build`

#### Request Payload (`ExplanationBuildRequest`)
```json
{
  "state_assessment": {
    "site_id": "BASIN_NORTH_01",
    "timestamp": "2026-01-01T12:00:00Z",
    "state": "S3",
    "previous_state": "S2",
    "state_changed": true,
    "evidence_coverage": 1.0,
    "anomaly_count": 2,
    "anomalous_parameters": ["rainfall", "water_level"],
    "supporting_reasons": ["Strong multi-sensor worsening evidence: 3 channels rising, 2 anomalous channels."]
  },
  "evidence_snapshot": {
    "site_id": "BASIN_NORTH_01",
    "timestamp": "2026-01-01T12:00:00Z",
    "rainfall_feature": { ... },
    "water_level_feature": { ... },
    "soil_moisture_feature": { ... },
    "available_parameters": ["rainfall", "water_level", "soil_moisture"],
    "missing_parameters": [],
    "coverage_ratio": 1.0,
    "anomaly_count": 2,
    "anomalous_parameters": ["rainfall", "water_level"]
  },
  "rai_assessment": {
    "site_id": "BASIN_NORTH_01",
    "state": "S3",
    "evidence_coverage": 1.0,
    "anomaly_ratio": 0.1333,
    "rising_parameter_count": 3,
    "anomalous_parameter_count": 2,
    "rai_score": 0.77,
    "confidence": 1.0,
    "reasons": ["..."]
  },
  "awe_assessment": {
    "site_id": "BASIN_NORTH_01",
    "state": "S3",
    "rai_score": 0.77,
    "estimated_window_minutes": 36.90,
    "confidence": 1.0,
    "status": "ESTIMATED",
    "reasons": ["..."]
  },
  "observation_ids": [
    "11111111-1111-4111-8111-111111111111",
    "22222222-2222-4222-8222-222222222222"
  ]
}
```

#### Response (`HTTP 200 OK`)
Returns complete `DecisionExplanation` JSON object. Unrecognized fields trigger `HTTP 422 Unprocessable Entity`.

---

## 6. Architectural Isolation & Guarantees

1. **Zero Database Persistence**: The explanation module and API perform zero database queries, mutations, or table creations.
2. **Zero External Network Calls**: Pure in-memory transformation. No socket connections or HTTP dispatches.
3. **Zero Prohibited Imports**: Verified via AST inspection (`test_28_ast_isolation_check`) that `engine/explanation/` contains zero imports of:
   - `sqlalchemy`
   - `psycopg`
   - `psycopg2`
   - `fastapi`
   - `requests`
   - `httpx`
   - `simulator`
4. **Canonical Contract Immutability**: `backend/app/models/observation.py` is 100% untouched.
