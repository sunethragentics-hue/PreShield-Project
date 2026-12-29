# PRE-SHIELD Virtual Sensor Simulator Foundation & Ingestion

## 1. Overview & Purpose

The **PRE-SHIELD Virtual Sensor Simulator** provides a software-only telemetry generation framework designed to model multi-hazard sensor networks.

> **Critical Architectural Mandate**:  
> The simulator is a **stand-in for future physical sensors**. It functions strictly as an input telemetry source adapter. The simulator communicates with the PRE-SHIELD platform **exclusively over HTTP REST endpoints**. The simulator **never** imports or accesses SQLAlchemy sessions, PostgreSQL drivers, repositories, or database models directly.

```
┌────────────────────────────────────────────────────────┐
│ Virtual Sensor Network                                 │
│ - Rainfall (mm/hr)                                     │
│ - Water Level (m)                                      │
│ - Soil Moisture (%)                                    │
└──────────────────────────┬─────────────────────────────┘
                           │ RawReading
                           ▼
┌────────────────────────────────────────────────────────┐
│ Simulator Source Adapter                               │
│ - Generates Unique UUIDs                               │
│ - Embeds Simulation Clock & Ingestion Time             │
│ - Verifies Canonical Observation Schema                │
└──────────────────────────┬─────────────────────────────┘
                           │ Canonical Observation (3 per step)
                           ▼
┌────────────────────────────────────────────────────────┐
│ HTTP Telemetry Client (HttpTelemetryClient)            │
│ POST http://127.0.0.1:8000/api/v1/observations/batch   │
└──────────────────────────┬─────────────────────────────┘
                           │ HTTP Request
                           ▼
┌────────────────────────────────────────────────────────┐
│ PRE-SHIELD Backend Pipeline                            │
│ ObservationService → ObservationRepository → PostgreSQL│
└────────────────────────────────────────────────────────┘
```

---

## 2. Virtual Sensor Architecture

Virtual sensors inherit from the abstract base class `VirtualSensor` in `simulator/sensors/base.py`:
- `generate_reading(timestamp, rng) -> RawReading`: Models physical telemetry measurement processes.

### Implemented Sensor Types
1. **Rainfall Sensor (`RAIN-001`)**:
   - Parameter: `rainfall`
   - Unit: `mm/hr`
   - Normal Baseline: Dry/light precipitation (0.0 to 5.0 mm/hr, non-negative).
2. **Water Level Sensor (`WATER-001`)**:
   - Parameter: `water_level`
   - Unit: `m`
   - Normal Baseline: Stable riverbed depth (1.5 to 2.2 m with minor hydrological variance).
3. **Soil Moisture Sensor (`SOIL-001`)**:
   - Parameter: `soil_moisture`
   - Unit: `%`
   - Normal Baseline: Volumetric soil saturation (25.0% to 40.0%).

---

## 3. Simulation Clock vs. Ingestion Time

The simulator decouples **simulation event time** from **wall-clock ingestion time**:
- **Simulation Clock (`timestamp`)**: Progresses deterministically from a configurable start time (`start_time`) by fixed time-steps (`time_step_seconds`), e.g., 60 seconds.
- **Ingestion Time (`received_at`)**: Uses current UTC wall-clock time (`datetime.now(timezone.utc)`), mirroring the latency of live telemetry ingress.

---

## 4. Deterministic Sensor-Value & Simulation-Time Generation

To guarantee reproducible test fixtures and scenario benchmarks, the simulator utilizes Python's pseudo-random generator with an explicit integer `seed`:
- **Reproducible**: Given identical `seed`, `scenario`, `start_time`, and `time_step_seconds`, the generated **sensor values**, **parameters**, **units**, and **simulation timestamps** are strictly identical across runs.
- **Runtime-Unique**: In accordance with production specifications, each observation receives a freshly generated UUID `observation_id` and a wall-clock UTC `received_at` timestamp.

---

## 5. NORMAL Flood Scenario & Step Batching

The `NormalScenario` (`simulator/scenarios/normal.py`) models baseline environmental non-flood conditions:
- Rainfall remains low and non-accumulating.
- River water levels remain stable within normal capacity.
- Soil moisture remains at moderate saturation levels.
- Every simulation step generates 3 synchronized canonical observations (`rainfall`, `water_level`, `soil_moisture`).

In API mode, the 3 synchronized observations produced in each clock step are transmitted as **one atomic batch** to `POST /api/v1/observations/batch`. Thus, a 3-step run results in 3 HTTP requests transmitting 9 observations in total.

---

## 6. Output Modes & Running the CLI

### Mode 1: Console Mode (`--output console` - Default)
Generates observations and prints readable JSON to stdout without contacting the backend:
```powershell
python -m simulator.main --scenario normal --steps 3 --seed 42 --output console
```

### Mode 2: API Mode (`--output api`)
Transmits synchronized batches to the PRE-SHIELD backend over HTTP:
```powershell
python -m simulator.main --scenario normal --steps 3 --seed 42 --output api
```

Expected Terminal Output:
```text
Total observations generated: 9
Total observations accepted: 9
```

### CLI Options:
- `--scenario`: Scenario identifier (default: `normal`).
- `--steps`: Number of simulation clock intervals (default: `5`).
- `--seed`: Integer pseudo-random seed (default: `42`).
- `--site-id`: Geographic site code (default: `SITE-001`).
- `--time-step`: Step interval in seconds (default: `60`).
- `--output`: Output destination: `console` or `api` (default: `console`).
- `--api-url`: Backend base URL (default: `http://127.0.0.1:8000`). Appends `/api/v1/observations/batch`.

### Environment Configuration:
- `PRE_SHIELD_API_URL`: Backend base URL only (expected: `http://127.0.0.1:8000`). `HttpTelemetryClient` deterministically appends `/api/v1/observations/batch`. Do not include `/api/v1` in this variable; ambiguous path configurations are intentionally not supported.
- `PRE_SHIELD_API_TIMEOUT`: HTTP request timeout in seconds (default: `10.0`).

---

## 7. Error Handling

`HttpTelemetryClient` handles error conditions gracefully:
- **Backend Unavailable / Connection Refused**: Raises `TelemetryConnectionError`, stops the CLI, and exits with a non-zero status.
- **Request Timeout**: Raises `TelemetryTimeoutError`, stopping the CLI.
- **Duplicate Observation (HTTP 409 Conflict)**: Raises `TelemetryConflictError`, reporting rejected duplicate.
- **Validation Failure (HTTP 422 Unprocessable Content)**: Raises `TelemetryValidationError`.
- **Server Failure (HTTP 500)**: Raises `TelemetryHttpError`.

---

## 8. Physical IoT Replacement Strategy

When physical IoT hardware (e.g., Campbell Scientific dataloggers, LoRaWAN rain gauges, radar water-level meters) is deployed:
1. An edge telemetry adapter will parse raw sensor protocols (e.g., MQTT, Modbus, CoAP).
2. The adapter maps the raw data into the identical canonical `Observation` Pydantic model.
3. Observations are submitted to `POST /api/v1/observations` (or `/batch`).
4. **No modifications to core analytical engines, database tables, or business logic are required.**
