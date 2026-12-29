# PRE-SHIELD — Demonstration Dashboard Documentation

## 1. Overview & Prototype Scope Boundary

The PRE-SHIELD Demonstration Dashboard is a professional, responsive web application designed for interactive visualization and software validation of the complete 10-phase PRE-SHIELD analytical pipeline.

> [!IMPORTANT]
> **PROTOTYPE DISCLAIMER — DEMONSTRATION SOFTWARE ONLY**
> The PRE-SHIELD dashboard visualizes synthetic analytical state transitions, telemetry quality grades, statistical anomaly deviations, explainable decision factors, simulated alert events, and execution audit traces. It does **NOT** perform real-world flood prediction, emergency management authorization, life-safety alerting, or public evacuation dispatching.

---

## 2. Technology Stack & Design System

The frontend is implemented under `dashboard/` with a zero-framework CSS approach:

- **Core Framework**: React 19 + TypeScript (`react-ts`) bundled with Vite.
- **Styling Architecture**: Pure Vanilla CSS utilizing custom HSL design tokens (`src/styles/tokens.css`) and global utility rules (`src/styles/global.css`).
  - Dark mode aesthetic tailored for command & control observability environments.
  - Distinct state color coding ($S0$ to $S5$).
  - Sensor channel color glows (`rainfall`, `water_level`, `soil_moisture`).
  - Glassmorphic panels, subtle micro-animations, and live pulse indicators.
- **Visual Telemetry Curves**: Clean custom SVG line charts (`TelemetryCharts.tsx`) rendering time-series values with baseline mean dashed reference lines, $+2\sigma$ thresholds, and dynamic gradient fills.
- **Data Flow**: Stateless REST client (`src/api/`) consuming the backend FastAPI endpoints via typed contracts (`src/api/types.ts`).

---

## 3. Architecture & Component Hierarchy

```
dashboard/src/
├── api/
│   ├── client.ts            # Base fetch wrapper, error handling, CORS base URL
│   ├── types.ts             # TypeScript definitions matching backend Pydantic models
│   ├── pipeline.ts          # GET /api/v1/pipeline/latest, POST /api/v1/pipeline/evaluate
│   ├── replay.ts            # GET /api/v1/replay/scenarios, POST /api/v1/replay/run
│   ├── observability.ts     # GET /api/v1/observability/runs, GET /api/v1/observability/runs/{id}
│   ├── observations.ts      # GET /api/v1/observations
│   └── index.ts             # Barrel exports
├── components/
│   ├── Header.tsx           # Logo, title, prototype disclaimer, connection indicator, auto-refresh toggle
│   ├── Navigation.tsx       # 7 view tabs with real-time alert and anomaly badges
│   ├── TopStatusCards.tsx   # State level, anomaly count, coverage %, RAI gauge, AWE window, alert badge
│   ├── StateMachineVisualizer.tsx # S0 -> S5 linear visualizer, active state pulse, transition diagnostics
│   ├── SensorTelemetry.tsx  # 3 physical sensor cards with quality grades, z-scores, and SVG trend curves
│   ├── TelemetryCharts.tsx  # Responsive SVG time-series charts with baseline mean & +2σ reference lines
│   ├── TemporalTrends.tsx   # Rates of change, trend directions (RISING/FALLING/STABLE), sample counts
│   ├── EvidenceSnapshotPanel.tsx # Multi-sensor evidence matrix, coverage progress bar, channel availability
│   ├── DecisionExplanationPanel.tsx # Primary rationale, contributing factors table, RAI score breakdown
│   ├── AlertEventPanel.tsx  # Action window estimation (AWE) & synthetic alert card with routing channels
│   ├── AdaptiveLearningPanel.tsx # Continuous baseline proposals, quality gates, drift boundaries, version lineage
│   ├── PipelineExecutionPanel.tsx # 13 topological pipeline stages in sequence with execution latencies
│   ├── RunTraceAuditPanel.tsx # Execution run ID, total duration, cryptographic stage audit events table
│   ├── PrototypeControls.tsx# Interactive testbed: scenario selector, run scenario button, replay summary
│   └── index.ts             # Barrel exports
├── styles/
│   ├── tokens.css           # Color variables, typography, spacing, shadows, state colors
│   └── global.css           # Base styles, grids, cards, tables, badges, animations
├── App.tsx                  # Main application state, polling lifecycle, tab routing
└── main.tsx                 # Application entry point
```

---

## 4. View Tabs & Navigation

The dashboard offers 7 specialized tabs:

1. **System Overview (`overview`)**:
   - Interactive Scenario Controls (testbed to trigger any of the 5 synthetic scenarios).
   - Top-level status cards (State, Anomalies, Coverage, RAI, AWE, Alerts).
   - Linear State Machine visualizer ($S0 \to S5$).
   - Multi-sensor telemetry summary and operational alerts.
   - 13-stage pipeline execution status and total latency.
2. **Sensor Telemetry (`telemetry`)**:
   - Deep-dive into Precipitation (`rainfall`), Channel Stage (`water_level`), and Soil Saturation (`soil_moisture`).
   - Baseline statistical envelopes (Mean $\mu$, Std $\sigma$, Z-score deviation).
   - Quality scoring ($0.00$ to $1.00$) and status classification (`VALID`, `DEGRADED`, `INVALID`).
   - SVG time-series trend curves with $+2\sigma$ threshold indicators.
3. **Trends & Evidence (`analysis`)**:
   - First-derivative rates of change per minute.
   - Trend direction classification (`RISING` ↑, `FALLING` ↓, `STABLE` →).
   - Cross-channel evidence aggregation with parameter availability and missing channel detection.
4. **State & Decisions (`state`)**:
   - $S0 \to S5$ state transition diagnostics and transition validity check.
   - Explainable Decision Traceability (Phase 4D): primary analytical rationale and machine-readable causal factor table.
   - Composite Risk Assessment Index (RAI) score breakdown.
5. **Alerts & Windows (`alerts`)**:
   - Synthetic Operational Alert Event (Phase 6): severity (`INFO`, `WARNING`, `CRITICAL`), routing channels (`CONSOLE`, `EMAIL`, `SMS`), and anti-fatigue cooldown suppression status.
   - Action Window Estimation (AWE — Phase 5): recommended lead-time duration in minutes before unmitigated impact.
6. **Adaptive Learning (`learning`)**:
   - Controlled Continuous Learning (Phase 7): candidate baseline update proposals.
   - Multi-gate validation metrics: Quality gate, Min-sample gate ($N \ge 5$), Bounded drift gate ($\le 20\%$).
   - Immutable version lineage tracking.
7. **Traces & Audit (`observability`)**:
   - Deterministic 13-stage topological pipeline execution sequence.
   - Per-stage execution duration in milliseconds.
   - Cryptographic stage audit event sequence log with input/output record counts and status codes.

---

## 5. Backend Integration & API Endpoints

The dashboard interacts with the following backend endpoints:

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/v1/pipeline/latest` | `GET` | Retrieves the latest pipeline evaluation or generates initial baseline normal state |
| `/api/v1/pipeline/evaluate` | `POST` | Custom batch pipeline evaluation |
| `/api/v1/replay/scenarios` | `GET` | Lists the 5 pre-configured scenario templates (`NORMAL`, `ESCALATING`, `RECOVERING`, `SENSOR_DEGRADED`, `SENSOR_MISSING`) |
| `/api/v1/replay/run` | `POST` | Executes a deterministic scenario replay and synchronizes the latest pipeline result |
| `/api/v1/observability/runs` | `GET` | Fetches historical pipeline execution run traces |
| `/api/v1/observability/runs/{run_id}` | `GET` | Retrieves granular audit events for a specific execution run |
| `/api/v1/observations` | `GET` | Queries recent persisted canonical observations for telemetry charts |

---

## 6. How to Run Locally

### Step 1: Start the Backend API Server

Ensure the Python virtual environment is activated:

```powershell
.venv\Scripts\python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify backend health at: `http://127.0.0.1:8000/api/v1/health`

### Step 2: Start the Frontend Development Server

In a new terminal:

```powershell
cd dashboard
npm run dev
```

The Vite dev server will start at: `http://localhost:5173`

### Step 3: Production Build & Preview

To validate production packaging:

```powershell
cd dashboard
npm run build
npm run preview
```

---

## 7. Verification & Automated Test Results

- **Automated Backend Dashboard Tests**: `pytest backend/tests/test_dashboard.py`
  - 7 automated tests passed (CORS preflight, pipeline latest schema, replay execution, observations, observability, canonical Observation immutability).
- **Full Backend Regression Suite**: `pytest backend/tests -q`
  - **583 tests passed**, 0 failures in 1.65 seconds.
- **Standalone Demonstration Script**: `python backend/tests/demo_dashboard.py`
  - **24 assertions passed** across 8 demonstration steps with zero failures.
- **Frontend TypeScript Build**: `npm run build`
  - Compiled in 159ms with zero errors and zero warnings.
