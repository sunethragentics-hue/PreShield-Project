# PRE-SHIELD System Architecture

## 1. System Overview

**PRE-SHIELD** (*Predictive Self-Learning Pre-Disaster State & Action-Window System*) is an early-warning and mitigation lead-time optimization platform. Its primary goal is to predict pre-disaster transitions before threshold breaches and calculate optimal intervention windows.

The initial target scenario is **FLOOD** monitoring (rainfall, river water level, soil moisture saturation).

---

## 2. Core Architectural Separation

A central architectural mandate of PRE-SHIELD is strict decoupling across five distinct functional layers:

```
┌────────────────────────────────────────────────────────┐
│ 1. Telemetry Sources (Adapters)                        │
│    - Virtual Simulator (Phase 1/2)                    │
│    - Physical IoT Sensors / Edge Gateways (Later)      │
└──────────────────────────┬─────────────────────────────┘
                           │ Produces
                           ▼
┌────────────────────────────────────────────────────────┐
│ 2. Canonical Observation Contract                      │
│    - Standardized Pydantic Schema                      │
│    - Common Units, Scores, and Coordinates             │
└──────────────────────────┬─────────────────────────────┘
                           │ Consumed by
                           ▼
┌────────────────────────────────────────────────────────┐
│ 3. Analytical Engine Layer                             │
│    - Quality & Hygiene     - Temporal Trends           │
│    - Baselines             - Multi-source Evidence     │
│    - Anomaly Detection     - Confidence Estimation     │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 4. State & Decision Layer                              │
│    - Pre-Disaster States (S0-S5)                       │
│    - Action Window Engine (AWE)                        │
│    - Risk Assessment                                   │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 5. Presentation Layer                                  │
│    - REST / WebSocket API (/api/v1/*)                  │
│    - Operator Dashboard Interface                      │
└────────────────────────────────────────────────────────┘
```

---

## 3. Pluggable Sensor Ingestion (Zero Core Logic Rewrites)

The system is designed so that physical IoT hardware can replace or run concurrently with the simulator **without altering the core analytical engine or decision pipelines**.

### Key Rules:
1. **Source Agnosticism**: No core analytical code may contain source conditionals like `if source == "simulator": ...`.
2. **Adapter Responsibility**: Adapters translate raw protocols (MQTT, CoAP, virtual generators) into `Observation` records.
3. **Immutability & Integrity**: Every observation record carries an `observation_id`, timestamps (`timestamp` and `received_at`), quality metrics (`quality_score`), and sensor health (`reliability_score`).

---

## 4. Canonical Ingestion & Persistence Pipeline (Phase 2)

```
Input Source (Virtual Simulator / Future Physical IoT / Replay)
                       ↓
           Source Ingestion Adapter
                       ↓
         Canonical Observation (Pydantic)
                       ↓
     Schema & Range Validation (422 if invalid)
                       ↓
     Observation Service (Deduplication Check)
                       ↓
     Observation Repository (Data Access Layer)
                       ↓
         PostgreSQL Database (observations)
```

### Architectural Guarantees:
- **Contract Uniformity**: Both the virtual simulator and future physical IoT sensors must produce the exact same canonical `Observation` structure before entering the backend.
- **Database Layer Independence**: The database and repository layers have no awareness of whether an observation originated from a virtual simulator or a physical IoT device beyond source provenance metadata (`source_id`).
- **Strict Deduplication**: `observation_id` is an immutable UUID. Re-submitting an identical UUID is rejected with HTTP 409 Conflict.
- **Transactional Batch Support**: Batch requests (`/api/v1/observations/batch`) execute atomically, rolling back on integrity or validation failures.
