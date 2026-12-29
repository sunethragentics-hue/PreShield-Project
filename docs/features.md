# Temporal Feature & Multi-Sensor Evidence Foundation

> **Phase**: 4B  
> **Status**: Complete & Verified  
> **Module**: `engine.features`  
> **Scope**: Pure analytical temporal feature extraction and multi-sensor evidence aggregation.

---

## 1. Overview & Architectural Boundaries

Phase 4B builds the temporal feature extraction and multi-sensor evidence aggregation foundation for **PRE-SHIELD** (*Predictive Self-Learning Pre-Disaster State & Action-Window System*).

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
```

### Critical Prototype Disclaimers

> [!IMPORTANT]
> **All temporal tolerances and analytical parameters in this phase are synthetic prototype parameters. They are not real-world flood thresholds and must not be interpreted as emergency decision criteria.**

> [!WARNING]
> **Phase 4B does NOT implement S0–S5 state transitions, flood-risk classification, flood probability, RAI, AWE/action-window prediction, alert generation, SMS/WhatsApp/email notifications, machine-learning model training, or emergency decision logic.**

---

## 2. Temporal Feature Extraction (`TemporalFeature`)

### Data Model (`engine.features.models.TemporalFeature`)
- `site_id`: Monitoring site code.
- `parameter`: Canonical hazard parameter (`rainfall`, `water_level`, `soil_moisture`).
- `window_start`: UTC start timestamp of evaluation window.
- `window_end`: UTC end timestamp of evaluation window.
- `sample_count`: Count of valid observations within the window.
- `latest_value`: Value of the latest valid observation.
- `first_value`: Value of the earliest valid observation.
- `mean`: Arithmetic mean of valid values in window.
- `minimum`: Minimum valid value in window.
- `maximum`: Maximum valid value in window.
- `absolute_change`: $\Delta = \text{latest\_value} - \text{first\_value}$.
- `rate_of_change`: Rate of change per minute ($\Delta / \Delta t_{\text{min}}$).
- `trend_direction`: `TrendDirection` enum (`RISING`, `FALLING`, `STABLE`, `INSUFFICIENT_DATA`).
- `anomaly_count`: Count of valid observations evaluated as `AnomalyStatus.ANOMALOUS`.
- `anomaly_ratio`: $\text{anomaly\_count} / \text{sample\_count}$.
- `computed_at`: UTC evaluation timestamp.

### Quality Gate & Trend Classification Rules
1. **Quality Filtering**: Observations are evaluated with `QualityEvaluator`. Only `QualityStatus.VALID` observations are admitted. `DEGRADED` and `INVALID` observations are strictly excluded.
2. **Chronological Ordering**: Observations are sorted chronologically by UTC timestamp.
3. **Insufficient Data**: If `sample_count < 2`:
   - `trend_direction = TrendDirection.INSUFFICIENT_DATA`
   - `rate_of_change = None`
   - `absolute_change = None`
4. **Trend Direction Determination**:
   Using a configurable synthetic prototype tolerance (default $\tau_{\text{trend}} = 0.01$):
   $$\text{TrendDirection} = \begin{cases} \text{RISING} & \text{if } (\text{latest} - \text{first}) > \tau_{\text{trend}} \\ \text{FALLING} & \text{if } (\text{latest} - \text{first}) < -\tau_{\text{trend}} \\ \text{STABLE} & \text{otherwise} \end{cases}$$
5. **Rate of Change**:
   $$\text{rate\_of\_change} = \frac{\text{latest\_value} - \text{first\_value}}{\Delta t_{\text{minutes}}}$$
   If $\Delta t_{\text{minutes}} == 0.0$, `rate_of_change = None` (division by zero avoided).
6. **Anomaly Integration**:
   Matches `AnomalyAssessment` records by `observation_id`. Only `AnomalyStatus.ANOMALOUS` observations that passed the `VALID` quality gate contribute to `anomaly_count`.

---

## 3. Multi-Sensor Evidence Aggregation (`EvidenceSnapshot`)

### Data Model (`engine.features.evidence.EvidenceSnapshot`)
- `site_id`: Monitoring site code.
- `timestamp`: Evaluation timestamp.
- `rainfall_feature`: `TemporalFeature` for rainfall, or `None` if sensor data is unavailable.
- `water_level_feature`: `TemporalFeature` for water level, or `None` if sensor data is unavailable.
- `soil_moisture_feature`: `TemporalFeature` for soil moisture, or `None` if sensor data is unavailable.
- `available_parameters`: List of available parameters in canonical order.
- `missing_parameters`: List of missing parameters in canonical order.
- `coverage_ratio`: $\frac{\text{len(available\_parameters)}}{3.0}$ (e.g. $1.0$, $0.6667$, $0.3333$, $0.0$).
- `anomaly_count`: Sum of anomalies across all available parameter features.
- `anomalous_parameters`: Parameters having at least one anomalous observation.
- `computed_at`: UTC snapshot creation timestamp.

### Canonical Parameter Ordering
All parameter lists maintain fixed canonical ordering:
1. `rainfall`
2. `water_level`
3. `soil_moisture`

### Sensor Failure Compatibility
If a sensor channel drops out or fails (e.g. Scenario 6 `sensor_failure`), the aggregator:
- Sets the corresponding feature to `None`.
- Places the parameter in `missing_parameters`.
- Accurately adjusts `coverage_ratio` (e.g., $2/3 \approx 0.6667$).

### Conflicting Evidence Representation
When telemetry exhibits contradictory directional patterns (e.g. Scenario 7 `conflicting_evidence` where rainfall is rising, soil is saturated, but river stage is falling):
- Conflicting telemetry is preserved purely descriptively.
- The snapshot preserves individual features without synthesizing a "conflict score", hazard index, or risk score.

---

## 4. Verification REST API

A prototype verification endpoint is provided:
- **Endpoint**: `POST /api/v1/features/temporal`
- **Request Body**:
  ```json
  {
    "site_id": "SITE_ALPHA",
    "parameter": "water_level",
    "start_time": "2026-01-01T12:00:00Z",
    "end_time": "2026-01-01T13:00:00Z"
  }
  ```
- **Response (`HTTP 200 OK`)**:
  ```json
  {
    "site_id": "SITE_ALPHA",
    "parameter": "water_level",
    "window_start": "2026-01-01T12:00:00Z",
    "window_end": "2026-01-01T13:00:00Z",
    "sample_count": 5,
    "latest_value": 2.8,
    "first_value": 2.0,
    "mean": 2.4,
    "minimum": 2.0,
    "maximum": 2.8,
    "absolute_change": 0.8,
    "rate_of_change": 0.02,
    "trend_direction": "RISING",
    "anomaly_count": 0,
    "anomaly_ratio": 0.0,
    "computed_at": "2026-09-17T17:15:00Z"
  }
  ```
- **Stateless Operation**: The endpoint retrieves stored observations and baseline profiles, delegates calculations to `TemporalFeatureBuilder`, and returns the feature without writing to the database.

---

## 5. Architectural Isolation

1. **Zero Database Coupling**: `engine/features/` contains zero imports of `SQLAlchemy`, `psycopg`, or database drivers.
2. **Zero Framework/Simulator Coupling**: Contains zero imports of `FastAPI`, `httpx`, or `simulator`. Verified via AST static analysis tests.
3. **Canonical Contract Immutability**: [backend/app/models/observation.py](file:///c:/Users/Tushar/Desktop/agentics%20project/backend/app/models/observation.py) is completely unchanged.
