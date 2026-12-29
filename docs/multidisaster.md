# PRE-SHIELD Multi-Disaster Extension — Technical Documentation

> **MANDATORY PROTOTYPE DISCLAIMER**
>
> PRE-SHIELD is a **software-only prototype** using deterministic synthetic mathematical simulations.
> It does **NOT** constitute real-world flood prediction, landslide early warning, earthquake prediction,
> emergency evacuation authorization, public safety broadcasting, or any form of emergency management decision.
> All observation values, state transitions, and alert outputs are synthetic and exist solely for
> software validation and research demonstration purposes.

---

## 1. Overview

PRE-SHIELD (Predictive Self-Learning Pre-Disaster State & Action-Window System) has been extended from
a flood-only analytical prototype into a **multi-disaster analytical platform** supporting three distinct
hazard domains with isolated sensor profiles, deterministic simulation, and end-to-end pipeline orchestration.

### Supported Hazard Domains

| Hazard | Sensors | Phases |
|--------|---------|--------|
| 🌊 **FLOOD** | `rainfall`, `water_level`, `soil_moisture` | All existing phases |
| ⛰️ **LANDSLIDE** | `rainfall`, `soil_moisture`, `ground_tilt`, `ground_displacement` | Multi-disaster extension |
| 🌍 **EARTHQUAKE** | `ground_acceleration`, `seismic_vibration`, `ground_displacement` | Multi-disaster extension |

---

## 2. Architecture

### 2.1 Canonical Observation Contract (Unchanged)

The `Observation` model in `backend/app/models/observation.py` is **strictly unchanged**. No disaster-specific
fields were added. The multi-disaster extension uses:

- `ParameterType` enum extended with: `GROUND_TILT`, `GROUND_DISPLACEMENT`, `GROUND_ACCELERATION`, `SEISMIC_VIBRATION`
- `disaster_type` is carried at the **pipeline** and **engine** layer — never on `Observation` itself

```python
class ParameterType(str, Enum):
    RAINFALL = "rainfall"
    WATER_LEVEL = "water_level"
    SOIL_MOISTURE = "soil_moisture"
    GROUND_TILT = "ground_tilt"           # NEW — Landslide
    GROUND_DISPLACEMENT = "ground_displacement"  # NEW — Landslide + Earthquake
    GROUND_ACCELERATION = "ground_acceleration"  # NEW — Earthquake
    SEISMIC_VIBRATION = "seismic_vibration"      # NEW — Earthquake
```

### 2.2 Disaster Profile Registry (`engine/disaster/`)

```
engine/disaster/
  __init__.py          — Public exports
  models.py            — DisasterType enum, DisasterProfile dataclass
  profiles.py          — FLOOD_PROFILE, LANDSLIDE_PROFILE, EARTHQUAKE_PROFILE + get_disaster_profile()
  evidence.py          — DisasterEvidenceSnapshot, build_disaster_evidence()
  state.py             — DisasterStateAssessment
  rules/
    flood.py           — Flood state evaluation rules (S0-S5 based on water_level / soil_moisture thresholds)
    landslide.py       — Landslide rules (ground_tilt + displacement thresholds)
    earthquake.py      — Earthquake rules (ground_acceleration + seismic_vibration thresholds)
```

### 2.3 Parameter Unit Mapping

| Parameter | Unit |
|-----------|------|
| `rainfall` | `mm/hr` |
| `water_level` | `m` |
| `soil_moisture` | `%` |
| `ground_tilt` | `deg` |
| `ground_displacement` | `mm` |
| `ground_acceleration` | `g` |
| `seismic_vibration` | `mm/s` |

---

## 3. Disaster Profiles

### 3.1 FLOOD Profile

```python
DisasterProfile(
    disaster_type=DisasterType.FLOOD,
    supported_parameters=[RAINFALL, WATER_LEVEL, SOIL_MOISTURE],
    description="Riverine and pluvial flood hazard monitoring ..."
)
```

State rules (`engine/disaster/rules/flood.py`):
- **S0** — All channels normal
- **S1** — Rainfall rising + soil saturation elevated
- **S2** — Water level rising, 1 anomalous channel
- **S3** — ≥2 anomalous channels
- **S4** — All 3 channels anomalous
- **S5** — All channels anomalous + all rising simultaneously

### 3.2 LANDSLIDE Profile

```python
DisasterProfile(
    disaster_type=DisasterType.LANDSLIDE,
    supported_parameters=[RAINFALL, SOIL_MOISTURE, GROUND_TILT, GROUND_DISPLACEMENT],
    description="Geotechnical slope-failure hazard monitoring ..."
)
```

State rules (`engine/disaster/rules/landslide.py`):
- **S0** — All channels at baseline
- **S1** — Tilt or displacement rising
- **S2** — Both tilt + displacement rising
- **S3** — Soil saturation + tilt/displacement elevated
- **S4** — All 4 channels anomalous
- **S5** — Multi-sensor acute escalation across all 4 channels

### 3.3 EARTHQUAKE Profile

```python
DisasterProfile(
    disaster_type=DisasterType.EARTHQUAKE,
    supported_parameters=[GROUND_ACCELERATION, SEISMIC_VIBRATION, GROUND_DISPLACEMENT],
    description="Seismic ground-motion hazard monitoring ..."
)
```

State rules (`engine/disaster/rules/earthquake.py`):
- **S0** — Background seismic noise baseline
- **S1** — Acceleration or vibration slightly elevated
- **S2** — Both acceleration + vibration elevated
- **S3** — 2+ channels anomalous with displacement
- **S4** — All 3 channels anomalous
- **S5** — Acute multi-channel seismic excitation, all rising

---

## 4. Multi-Disaster Simulator (`simulator/multidisaster.py`)

Deterministic, seed-fixed synthetic scenario generators:

```python
from simulator.multidisaster import simulate_flood, simulate_landslide, simulate_earthquake

flood_obs    = simulate_flood(site_id="SITE_01", step_count=4)
landslide_obs = simulate_landslide(site_id="SITE_01", step_count=4)
earthquake_obs = simulate_earthquake(site_id="SITE_01", step_count=4)
```

Each returns `list[Observation]` with monotonically increasing values per step to demonstrate progressive hazard escalation.

---

## 5. Pipeline Orchestration

The `PREShieldPipeline.run()` method accepts a `disaster_type` parameter:

```python
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.disaster.models import DisasterType

pipeline = PREShieldPipeline()

result = pipeline.run(
    observations=obs,
    baselines=[],
    site_id="SITE_01",
    start_time=t0,
    end_time=t1,
    disaster_type=DisasterType.EARTHQUAKE,  # ← new
)

print(result.disaster_type)     # EARTHQUAKE
print(result.disaster_evidence) # DisasterEvidenceSnapshot
print(result.disaster_state)    # DisasterStateAssessment
```

### Pipeline Routing Logic

1. `disaster_type` normalised → `DisasterProfile` fetched
2. `TemporalFeatureBuilder.build()` called per `supported_parameters` of the active profile
3. `build_disaster_evidence()` constructs `DisasterEvidenceSnapshot`
4. `evaluate_disaster_state()` selects the correct rule module (flood/landslide/earthquake)
5. For non-FLOOD types, a compat `EvidenceSnapshot` wraps the evidence for RAI/AWE/Explanation engines
6. `BaselineProfile` matching uses `disaster_type` field to avoid cross-hazard contamination

---

## 6. Data Models

### DisasterEvidenceSnapshot

```python
@dataclass
class DisasterEvidenceSnapshot:
    disaster_type: DisasterType
    site_id: str
    timestamp: datetime
    available_parameters: list[ParameterType]
    missing_parameters: list[ParameterType]
    coverage_ratio: float
    anomaly_count: int
    anomalous_parameters: list[ParameterType]
    rising_parameters: list[ParameterType]
    features: dict[ParameterType, TemporalFeature]
    computed_at: datetime
```

### DisasterStateAssessment

```python
@dataclass
class DisasterStateAssessment:
    disaster_type: DisasterType
    site_id: str
    timestamp: datetime
    previous_state: StateLevel | None
    current_state: StateLevel
    state_changed: bool
    evidence_coverage: float
    anomaly_count: int
    anomalous_parameters: list[ParameterType]
    rising_parameters: list[ParameterType]
    primary_rationale: str
```

---

## 7. API Endpoints

### GET `/api/v1/disasters/profiles`

Returns all registered disaster profiles.

**Response:**
```json
{
  "profiles": [
    {
      "disaster_type": "FLOOD",
      "supported_parameters": ["rainfall", "water_level", "soil_moisture"],
      "description": "..."
    },
    ...
  ]
}
```

### POST `/api/v1/disasters/{disaster_type}/simulate`

Generate synthetic Canonical Observations for the specified hazard type.

**Path param:** `FLOOD`, `LANDSLIDE`, or `EARTHQUAKE`

**Body:**
```json
{
  "site_id": "SITE_01",
  "step_count": 4,
  "interval_minutes": 10
}
```

### POST `/api/v1/disasters/evaluate`

Execute the full PRE-SHIELD pipeline on provided observations with a specified disaster profile.

**Body:**
```json
{
  "disaster_type": "EARTHQUAKE",
  "site_id": "SITE_01",
  "observations": [...],
  "baselines": [],
  "start_time": "2026-01-01T00:00:00Z",
  "end_time": "2026-01-01T01:00:00Z"
}
```

### POST `/api/v1/disasters/quick-demo`

One-shot demo endpoint — generates synthetic observations and runs the full pipeline.

**Query params:** `disaster_type`, `site_id`, `step_count`

**Returns:** Full `PipelineResult` for dashboard display.

---

## 8. Baseline Isolation

Each `BaselineProfile` carries a `disaster_type: str` field. The pipeline only matches baselines where:

```python
b.site_id == site_id
AND b.parameter == param
AND b.disaster_type == norm_disaster.value
```

This ensures FLOOD baselines never contaminate EARTHQUAKE or LANDSLIDE assessments.

---

## 9. Quality Evaluator Extension

`engine/quality/evaluator.py` was extended to recognise the 4 new parameter types and their canonical units:

| Parameter | Expected Unit |
|-----------|---------------|
| `ground_tilt` | `deg` |
| `ground_displacement` | `mm` |
| `ground_acceleration` | `g` |
| `seismic_vibration` | `mm/s` |

Observations using these parameter types are now validated as `VALID` rather than `INVALID`.

---

## 10. Dashboard Multi-Disaster Integration

The Vite/React dashboard was extended with:

### Disaster Type Pill Selector

Three interactive pill buttons in `PrototypeControls` allow switching between:
- 🌊 **Flood** — Blue
- ⛰️ **Landslide** — Orange
- 🌍 **Earthquake** — Red

### Quick Demo Buttons

Instant one-click demo buttons that call `POST /api/v1/disasters/quick-demo` and populate the
dashboard with a full synthetic disaster pipeline result.

### Dynamic Sensor Telemetry (`SensorTelemetry.tsx`)

The sensor cards and telemetry charts dynamically adapt:
- **FLOOD** → 3 sensor cards (rainfall, water level, soil moisture)
- **LANDSLIDE** → 4 sensor cards (rainfall, soil moisture, slope tilt, ground displacement)
- **EARTHQUAKE** → 3 sensor cards (ground acceleration, seismic vibration, ground displacement)

---

## 11. Test Coverage

| Test File | Tests | Focus |
|-----------|-------|-------|
| `backend/tests/test_multidisaster.py` | 34 | Multi-disaster unit and integration tests |
| All other existing tests | 583 | Regression (unchanged from Phases 1–10) |
| **Total** | **617** | 0 failures |

---

## 12. Demo Scripts

### Full Multi-Disaster Demo

```bash
.venv\Scripts\python backend/tests/demo_phase_multidisaster.py
```

Runs 31 programmatic assertions across Flood, Landslide, and Earthquake scenarios.

### Legacy Demos (Still Passing)

```bash
.venv\Scripts\python backend/tests/demo_phase_8.py   # 66 assertions
.venv\Scripts\python backend/tests/demo_phase_9.py   # 33 assertions
.venv\Scripts\python backend/tests/demo_phase_10.py  # 55 assertions
```

---

## 13. Invariants & Constraints

| Constraint | Status |
|------------|--------|
| `Observation` model unchanged (11 canonical fields) | ✅ Verified |
| No disaster-specific fields on `Observation` | ✅ Verified |
| All 583 original tests still pass | ✅ Verified |
| Zero real-world prediction logic | ✅ Verified (all outputs synthetic) |
| Deterministic simulation output | ✅ Verified (same seed → same values) |
| Baseline isolation by `disaster_type` | ✅ Verified |
| Dashboard TypeScript builds with 0 errors | ✅ Verified |

---

## 14. File Map (New / Modified)

### New Files

| Path | Purpose |
|------|---------|
| `engine/disaster/__init__.py` | Package exports |
| `engine/disaster/models.py` | `DisasterType`, `DisasterProfile` |
| `engine/disaster/profiles.py` | Deterministic profile registry |
| `engine/disaster/evidence.py` | `DisasterEvidenceSnapshot`, `build_disaster_evidence()` |
| `engine/disaster/state.py` | `DisasterStateAssessment` |
| `engine/disaster/rules/flood.py` | Flood state evaluation rules |
| `engine/disaster/rules/landslide.py` | Landslide state evaluation rules |
| `engine/disaster/rules/earthquake.py` | Earthquake state evaluation rules |
| `simulator/multidisaster.py` | Deterministic multi-disaster simulators |
| `engine/simulator/multidisaster.py` | Engine-layer alias |
| `backend/app/api/v1/endpoints/disasters.py` | REST API endpoints |
| `backend/tests/test_multidisaster.py` | 34 tests |
| `backend/tests/demo_phase_multidisaster.py` | 31-assertion demo script |
| `dashboard/src/api/disasters.ts` | Frontend disaster API client |

### Modified Files

| Path | Change |
|------|--------|
| `backend/app/models/observation.py` | Added 4 new `ParameterType` enum values |
| `engine/quality/evaluator.py` | Added new parameter units to `VALID_PARAMETER_UNITS` |
| `engine/pipeline/orchestrator.py` | Multi-disaster routing, temporal features, evidence, state |
| `engine/pipeline/models.py` | Added `disaster_type`, `disaster_evidence`, `disaster_state` fields |
| `engine/baseline/models.py` | Added `disaster_type` field |
| `engine/learning/models.py` | Added `disaster_type` field |
| `engine/observability/models.py` | Added `disaster_type` to audit events |
| `engine/alerts/models.py` | Added `disaster_type` field |
| `engine/explanation/models.py` | Added `disaster_type` field |
| `dashboard/src/api/types.ts` | Added `DisasterType`, `DisasterProfile`, updated `ParameterType` |
| `dashboard/src/api/index.ts` | Exports `disasters.ts` |
| `dashboard/src/components/SensorTelemetry.tsx` | Dynamic sensor configs per disaster type |
| `dashboard/src/components/PrototypeControls.tsx` | Disaster pill selector + quick demo buttons |
| `dashboard/src/App.tsx` | Disaster type state, demo handler |
| `dashboard/src/App.css` | Disaster pill/button/info-bar CSS |

---

## 15. Running the Full System

```bash
# 1. Backend API server
.venv\Scripts\python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

# 2. Dashboard dev server
cd dashboard
npm run dev   # → http://localhost:5173

# 3. Run all tests
.venv\Scripts\python -m pytest backend/tests -q

# 4. Run multi-disaster demo
.venv\Scripts\python backend/tests/demo_phase_multidisaster.py
```

---

## 16. Prototype Boundaries

The following are explicitly **OUT OF SCOPE** for PRE-SHIELD:

- ❌ Real-world seismic data ingestion or real earthquake prediction
- ❌ Real-world landslide susceptibility assessment
- ❌ Public emergency alert dispatch
- ❌ Integration with governmental emergency systems
- ❌ Probabilistic risk scoring for insurance or planning
- ❌ Real sensor hardware integration

All outputs are deterministic synthetic values designed exclusively for **software architecture demonstration and prototype validation**.
