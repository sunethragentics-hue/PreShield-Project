# PRE-SHIELD Controlled Flood Scenario Engine

> [!IMPORTANT]
> **Prototype Telemetry Disclaimer**:
> All scenario values and thresholds are synthetic prototype values and are NOT real-world flood thresholds.
>
> **Architectural Boundary**:
> The scenario engine acts strictly as a synthetic telemetry generator. Scenarios contain **zero** intelligence, prediction, risk assessment, state classification, anomaly detection, or decision logic. The canonical `Observation` model is strictly source-agnostic and unmodified.

---

## 1. Scenario Architecture Overview

```
                 [Scenario Engine]
                         │
        ┌────────────────┴────────────────┐
        ▼                                 ▼
   Deterministic                     Simulation
   Pseudo-Random Seed                Time Clock
        │                                 │
        └────────────────┬────────────────┘
                         ▼
             [Virtual Sensors (Channels)]
             ├── RainfallSensor       (mm/hr)
             ├── WaterLevelSensor     (m)
             └── SoilMoistureSensor   (%)
                         │
                         ▼ RawReading
               [ObservationAdapter]
                         │
                         ▼ Canonical Observation (UUID, UTC timestamps)
          ┌──────────────┴──────────────┐
          ▼                             ▼
   [Console Output]           [HttpTelemetryClient]
   (Standard Output)                    │
                                        ▼
                         [POST /api/v1/observations/batch]
                                        │
                         [FastAPI -> PostgreSQL Database]
```

All scenarios inherit from `BaseScenario` ([simulator/scenarios/base.py](file:///c:/Users/Tushar/Desktop/agentics%20project/simulator/scenarios/base.py)) and instantiate virtual sensors configured via the central `SimulatorConfig`.

---

## 2. Implemented Scenarios

| Scenario Name | Key Dynamics | Qualitative Telemetry Behavior |
| :--- | :--- | :--- |
| `normal` | Baseline equilibrium | Stable, dry-to-light rain (~1.2 mm/hr), normal river stage (~1.85 m), steady soil moisture (~32%). |
| `early_anomaly` | Gradual pre-hazard divergence | Gentle, smooth upward drift across all three channels away from baseline. |
| `developing_flood` | Sustained worsening | Directionally coherent, sustained elevated rainfall, steadily climbing water levels, and rising soil saturation. |
| `rapid_escalation` | Fast-onset cloudburst / flash flood | Sharp, rapid rates of increase ($\Delta \text{value} / \Delta t$) across rainfall, stage, and saturation. |
| `recovery` | Hazard inflection & recession | Two distinct phases: initial worsening up to peak step, followed by sharp drop in rain and gradual drainage of stage/soil. |
| `sensor_failure` | Telemetry degradation & dropout | Degraded quality metrics (`quality_score=0.15`, `reliability_score=0.20`) followed by packet dropout (omitted reading). |
| `conflicting_evidence` | Directional contradiction | Heavy precipitation and saturated soil coupled with flat/falling water stage; no internal evaluation or scoring. |

---

## 3. Detailed Scenario Specifications

### 1. NORMAL (`normal`)
- **Purpose**: Establishes steady-state baseline environmental conditions.
- **Qualitative Behavior**:
  - Rainfall: Low/stable (0.0 to 3.0 mm/hr, base rate 1.2 mm/hr $\pm 0.4$).
  - Water Level: Stable river stage (1.6 to 2.1 m, base level 1.85 m $\pm 0.05$).
  - Soil Moisture: Baseline saturation (28.0% to 36.0%, base saturation 32.0% $\pm 0.8$).
- **Progression**: Flat baseline across time steps.
- **Seed Behavior**: Reproducible sensor measurements for identical seeds.
- **Future Use**: Foundation for baseline learning and non-anomalous state verification.

### 2. EARLY ANOMALY (`early_anomaly`)
- **Purpose**: Simulates subtle, gradual pre-hazard environmental changes.
- **Qualitative Behavior**:
  - Rainfall: Monotonically increasing rate ($1.2 + 0.8 \times s$ mm/hr).
  - Water Level: Gentle rise ($1.85 + 0.05 \times s$ m).
  - Soil Moisture: Gradual saturation drift ($32.0 + 1.8 \times s$ %).
- **Progression**: Step-by-step smooth departure from baseline.
- **Seed Behavior**: Identical seed reproduces exact progression curves.
- **Future Use**: Benchmark for early anomaly detection algorithms and pre-alert triggers.

### 3. DEVELOPING FLOOD (`developing_flood`)
- **Purpose**: Simulates a sustained, worsening hydrological flood scenario.
- **Qualitative Behavior**:
  - Rainfall: Sustained elevated and increasing downpour ($3.5 + 2.5 \times s$ mm/hr).
  - Water Level: Steadily climbing river depth ($1.90 + 0.20 \times s$ m).
  - Soil Moisture: Saturation moving toward capacity ($38.0 + 5.0 \times s$ %).
- **Progression**: Multi-step coherent worsening trend across all 3 channels.
- **Seed Behavior**: Reproducible across repeated runs.
- **Future Use**: Validates multi-sensor evidence fusion and state engine progression (e.g. S1 $\rightarrow$ S2 $\rightarrow$ S3).

### 4. RAPID ESCALATION (`rapid_escalation`)
- **Purpose**: Simulates high-velocity hazard dynamics (e.g. flash flooding or severe cloudburst).
- **Qualitative Behavior**:
  - Rainfall: Rapid escalation ($5.0 + 8.0 \times s$ mm/hr).
  - Water Level: Rapid surge in river depth ($2.00 + 0.55 \times s$ m).
  - Soil Moisture: Rapid saturation ($42.0 + 12.0 \times s$ %).
- **Progression**: Rate of change ($\Delta v / \Delta t$) is substantially higher than `developing_flood`.
- **Future Use**: Tests rapid action-window calculation and urgent warning mechanisms.

### 5. RECOVERY (`recovery`)
- **Purpose**: Simulates a complete hazard event followed by post-hazard drainage and recovery.
- **Qualitative Behavior**:
  - **Phase A (Worsening, steps $\le 4$)**: Rain, stage, and soil moisture escalate toward peak hazard levels.
  - **Phase B (Recovery, steps $> 4$)**: Precipitation ceases/drops sharply, stage recedes gradually, and soil dries down.
- **Progression**: Clearly observable trend reversal at step 4.
- **Seed Behavior**: Inflection point and decay rates remain strictly deterministic.
- **Future Use**: Tests hazard de-escalation, state recovery (e.g. S3 $\rightarrow$ S2 $\rightarrow$ S0), and all-clear triggers.

### 6. SENSOR FAILURE (`sensor_failure`)
- **Purpose**: Simulates hardware degradation and communication dropout.
- **Representation using Canonical Contract**:
  - **No Schema Changes**: No custom fields such as `is_faulty`, `failure_type`, or `sensor_failed` are used.
  - **Steps 0–1 (Normal)**: All 3 sensors transmit with full quality (`quality_score=0.98`, `reliability_score=0.95`).
  - **Step 2 (Degradation)**: The water level sensor transmits degraded quality metrics (`quality_score=0.15`, `reliability_score=0.20`) with erratic measurement variance.
  - **Steps 3+ (Dropout)**: The water level sensor experiences hardware or packet failure. It produces **no observation** for that step (omitted from the batch list, yielding 2 observations instead of 3).
- **Future Use**: Tests data-quality filtering, missing data imputation, and sensor fault tolerance.

### 7. CONFLICTING EVIDENCE (`conflicting_evidence`)
- **Purpose**: Simulates contradictory sensor readings without computing conflict scores or classifying discrepancies.
- **Qualitative Behavior**:
  - Rainfall: Elevated and rising ($8.0 + 3.0 \times s$ mm/hr).
  - Soil Moisture: High and rising ($50.0 + 5.0 \times s$ %).
  - Water Level: Low, flat, or slightly receding ($1.45 - 0.04 \times s$ m).
- **Progression**: Strong precipitation and saturated soil co-occur with low river stages.
- **Philosophy**: The simulator strictly outputs the physical measurements. Any interpretation, conflict calculation, or cross-channel disagreement resolution belongs exclusively to future intelligence and evidence-fusion layers.
- **Future Use**: Evaluates Bayesian fusion, Dempster-Shafer belief functions, and multi-sensor consistency checking.

---

## 4. Execution & CLI Usage

### Central Scenario Registry
Scenarios are instantiated via the registry in [simulator/scenarios/\_\_init\_\_.py](file:///c:/Users/Tushar/Desktop/agentics%20project/simulator/scenarios/__init__.py):
```python
from simulator.scenarios import SCENARIOS, get_scenario

scenario = get_scenario("developing_flood", seed=42)
batch = scenario.step()
```

### Console CLI Mode
```powershell
.venv\Scripts\python.exe -m simulator.main --scenario normal --steps 5 --seed 42 --output console
.venv\Scripts\python.exe -m simulator.main --scenario early_anomaly --steps 5 --seed 42 --output console
.venv\Scripts\python.exe -m simulator.main --scenario developing_flood --steps 5 --seed 42 --output console
.venv\Scripts\python.exe -m simulator.main --scenario rapid_escalation --steps 5 --seed 42 --output console
.venv\Scripts\python.exe -m simulator.main --scenario recovery --steps 10 --seed 42 --output console
.venv\Scripts\python.exe -m simulator.main --scenario sensor_failure --steps 5 --seed 42 --output console
.venv\Scripts\python.exe -m simulator.main --scenario conflicting_evidence --steps 5 --seed 42 --output console
```

### API Ingestion Mode
```powershell
.venv\Scripts\python.exe -m simulator.main --scenario developing_flood --steps 5 --seed 42 --output api --api-url http://127.0.0.1:8000
```
- Transmits 5 atomic HTTP batch requests to `POST /api/v1/observations/batch`.
- Ingests 15 canonical observations into the PRE-SHIELD database with zero database coupling in the simulator.
