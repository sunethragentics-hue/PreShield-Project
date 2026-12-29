# PRE-SHIELD Phase 6: Operational Alert & Notification Orchestration Specification

## 1. Overview & Purpose

PRE-SHIELD Phase 6 establishes the **Alert & Notification Orchestration Foundation**.
It translates upstream analytical pipeline outputs (`StateAssessment`, `EvidenceSnapshot`, `DecisionExplanation`, `RAIAssessment`, `AWEAssessment`) into structured operational alert records (`AlertEvent`) and coordinates simulated multi-channel notification dispatches (`NotificationResult`).

```
Canonical Observation
        ↓
Quality Evaluation
        ↓
Baseline Matching
        ↓
Anomaly Detection
        ↓
Temporal Features
        ↓
Multi-Sensor Evidence
        ↓
State Assessment (S0–S5)
        ↓
RAI Assessment
        ↓
AWE Assessment
        ↓
Decision Explanation
        ↓
PipelineResult
        │
        ▼
[AlertBuilder (engine/alerts/builder.py)]
        │
        ▼
   AlertEvent (State -> Severity -> Message -> Channels)
        │
        ├── [AlertSuppression (engine/alerts/suppression.py)] (15-min deduplication)
        │
        ├── [NotificationPolicy (engine/alerts/policy.py)] (Routing & dispatch checks)
        │
        ▼
[NotificationOrchestrator (engine/alerts/dispatcher.py)]
        │
        ├── CONSOLE Dispatcher (stdout logging)
        ├── EMAIL Dispatcher (in-memory simulator)
        └── SMS Dispatcher (in-memory simulator)
        │
        ▼
NotificationResult (Attempts, success/fail channels, overall status)
```

> [!WARNING]
> **Prototype Disclaimer**:
> All Phase 6 alert severities, routing rules, and suppression intervals are synthetic prototype parameters. They are not real-world flood warning levels, emergency instructions, evacuation orders, or disaster-response policies.

---

## 2. Core Architectural Principles

1. **Zero New Intelligence**:
   Phase 6 does not calculate or modify hazard states, anomaly scores, baseline thresholds, trend slopes, risk scores, flood probabilities, RAI scores, or AWE action windows. It purely translates and orchestrates upstream analytical outputs.
2. **Canonical Observation Immutability**:
   `backend/app/models/observation.py` remains 100% untouched. No alert, notification, or severity fields are added to `Observation`.
3. **Pure Python Engine**:
   `engine/alerts/` contains **zero** dependencies on `sqlalchemy`, `psycopg`, `psycopg2`, `fastapi`, `requests`, `httpx`, or `simulator`.
4. **Local and In-Memory Delivery Only**:
   Zero external communication providers (Twilio, SendGrid, AWS SNS, WhatsApp APIs, Telegram APIs, SMTP relays) are integrated. All channels use console output or in-memory recording structures.
5. **Traceability**:
   `AlertEvent` directly references the originating `DecisionExplanation.explanation_id` and copies underlying evidence metrics verbatim.
6. **Zero Persistence**:
   Neither `AlertEvent` nor `NotificationResult` write to the database. They operate purely in-memory.

---

## 3. Data Models (`engine/alerts/models.py`)

All models inherit from Pydantic `BaseModel` with `ConfigDict(frozen=True, extra="forbid")`.

### `AlertSeverity` (str, Enum)
- `INFO`: States S0, S1 (baseline or mild anomalous variations).
- `WARNING`: States S2, S3 (developing or strong multi-sensor worsening).
- `CRITICAL`: States S4, S5 (severe or peak multi-sensor conditions).

### `AlertStatus` (str, Enum)
- `CREATED`: Newly constructed active alert eligible for dispatch.
- `DISPATCHED`: Successfully processed and dispatched across channels.
- `SUPPRESSED`: Deduplicated by suppression policy (not dispatched).
- `FAILED`: Delivery orchestration failed across all channels.

### `NotificationChannel` (str, Enum)
- `CONSOLE`: Standard output / local terminal operator log.
- `EMAIL`: Simulated email transmission (in-memory adapter).
- `SMS`: Simulated SMS mobile alert transmission (in-memory adapter).

### `AlertEvent`
| Field | Type | Description |
|---|---|---|
| `alert_id` | `UUID` | Unique identifier (default `uuid4`). |
| `site_id` | `str` | Monitoring site code. |
| `timestamp` | `datetime` | UTC timestamp of the evaluated evidence snapshot. |
| `state` | `StateLevel` | Upstream hazard state (S0–S5). |
| `severity` | `AlertSeverity` | Synthetic severity (INFO, WARNING, CRITICAL). |
| `status` | `AlertStatus` | Lifecycle status (`CREATED`, `SUPPRESSED`, etc.). |
| `title` | `str` | Deterministic title: `PRE-SHIELD State <S0-S5>`. |
| `message` | `str` | Structured summary of analytical context. |
| `primary_rationale` | `str` | Upstream decision rationale. |
| `evidence_coverage` | `float` | Available parameter ratio $[0.0, 1.0]$. |
| `anomaly_count` | `int` | Total anomalous valid samples. |
| `anomalous_parameters`| `list[ParameterType]` | Channels with detected anomalies. |
| `rising_parameters` | `list[ParameterType]` | Channels exhibiting rising temporal trends. |
| `rai_score` | `float \| None` | Upstream synthetic RAI score $[0.0, 1.0]$. |
| `rai_confidence` | `float \| None` | Upstream synthetic RAI confidence $[0.0, 1.0]$. |
| `awe_status` | `str \| None` | Upstream AWE status string. |
| `awe_estimated_minutes`| `float \| None`| Upstream AWE estimated window duration. |
| `explanation_id` | `UUID \| None` | Linked `DecisionExplanation` UUID. |
| `created_at` | `datetime` | Timestamp of alert generation. |
| `notification_channels`| `list[NotificationChannel]`| Channels selected by routing policy. |

### `NotificationAttempt` & `NotificationResult`
- `NotificationAttempt`: Captures individual channel attempt (`channel`, `status`, `attempted_at`, `recipient`, `error_message`).
- `NotificationResult`: Aggregates attempts for an alert (`alert_id`, `attempts`, `successful_channels`, `failed_channels`, `overall_status`).

---

## 4. Alert Construction & Severity Mapping (`engine/alerts/builder.py`)

The `AlertBuilder` maps upstream hazard states to prototype severities:

| State | Severity | Logical Channels |
|---|---|---|
| `S0` | `INFO` | `[CONSOLE]` |
| `S1` | `INFO` | `[CONSOLE]` |
| `S2` | `WARNING` | `[CONSOLE, EMAIL]` |
| `S3` | `WARNING` | `[CONSOLE, EMAIL]` |
| `S4` | `CRITICAL` | `[CONSOLE, EMAIL, SMS]` |
| `S5` | `CRITICAL` | `[CONSOLE, EMAIL, SMS]` |

---

## 5. Notification Routing & Suppression Policy

### Routing Policy (`engine/alerts/policy.py`)
- Evaluates `AlertSeverity` to determine deterministic channel order: `CONSOLE` $\rightarrow$ `EMAIL` $\rightarrow$ `SMS`.
- Determines dispatch eligibility via `should_dispatch(alert)`:
  - `CREATED`: Returns `True`.
  - `SUPPRESSED`, `DISPATCHED`, `FAILED`: Returns `False`.

### Deduplication Suppression (`engine/alerts/suppression.py`)
Suppresses duplicate operator notifications if an identical alert was recently dispatched:
- **Same Site ID** (`alert.site_id == prev.site_id`)
- **Same Hazard State** (`alert.state == prev.state`)
- **Same Alert Severity** (`alert.severity == prev.severity`)
- **Previous Alert Dispatched** (`prev.status == AlertStatus.DISPATCHED`)
- **Elapsed Time Within 15 Minutes** ($|\Delta t| \le 15 \text{ min}$)

> [!NOTE]
> This is strictly an operator notification deduplication mechanism. It is NOT hazard suppression or risk dampening.

---

## 6. Delivery Dispatcher Architecture (`engine/alerts/dispatcher.py`)

All delivery is handled by clean, decoupled dispatchers implementing `NotificationDispatcher`:

```python
class NotificationDispatcher(ABC):
    @abstractmethod
    def dispatch(self, alert: AlertEvent, channel: NotificationChannel, recipient: str | None = None) -> NotificationAttempt:
        pass
```

- **`ConsoleNotificationDispatcher`**: Formats and prints alert information to stdout.
- **`InMemoryNotificationDispatcher`**: Records attempts in an internal list for test assertions.
- **`NotificationOrchestrator`**:
  - Dispatches channels sequentially in deterministic order: `CONSOLE` $\rightarrow$ `EMAIL` $\rightarrow$ `SMS`.
  - Isolate exceptions: if one channel dispatcher throws an exception, it is caught and recorded as a `FAILED` attempt without crashing the orchestration loop.

---

## 7. REST API Endpoints

### 1. `POST /api/v1/alerts/create`
Builds an `AlertEvent` from analytical outputs and evaluates suppression against an optional `previous_alert`.

```json
// Request Body
{
  "state_assessment": { ... },
  "evidence_snapshot": { ... },
  "explanation": null,
  "rai_assessment": null,
  "awe_assessment": null,
  "previous_alert": null
}

// Response (HTTP 200)
{
  "alert_id": "c1f391a8-8be4-43cb-b0bb-2a138bb1092e",
  "site_id": "SITE_API_01",
  "timestamp": "2026-09-17T12:00:00Z",
  "state": "S3",
  "severity": "WARNING",
  "status": "CREATED",
  "title": "PRE-SHIELD State S3",
  "message": "Site 'SITE_API_01' evaluated at hazard state S3 (WARNING)...",
  "primary_rationale": "Moderate worsening multi-sensor evidence.",
  "evidence_coverage": 1.0,
  "anomaly_count": 2,
  "anomalous_parameters": ["rainfall", "water_level"],
  "rising_parameters": ["rainfall"],
  "rai_score": null,
  "rai_confidence": null,
  "awe_status": null,
  "awe_estimated_minutes": null,
  "explanation_id": null,
  "created_at": "2026-09-17T12:00:01Z",
  "notification_channels": ["CONSOLE", "EMAIL"]
}
```

### 2. `POST /api/v1/alerts/dispatch`
Simulates dispatch of an `AlertEvent` across its configured channels using local/in-memory adapters.

```json
// Request Body
{
  "alert": { ... },
  "recipients": {
    "CONSOLE": "operator-1",
    "EMAIL": "ops@preshield.local"
  }
}

// Response (HTTP 200)
{
  "alert_id": "c1f391a8-8be4-43cb-b0bb-2a138bb1092e",
  "attempts": [
    {
      "attempt_id": "5fa23d10-3ef0-4d44-9fa4-706d3972a921",
      "alert_id": "c1f391a8-8be4-43cb-b0bb-2a138bb1092e",
      "channel": "CONSOLE",
      "status": "DISPATCHED",
      "attempted_at": "2026-09-17T12:00:02Z",
      "recipient": "operator-1",
      "error_message": null
    },
    {
      "attempt_id": "67b931fa-30a2-46be-91c2-19e4871e98d1",
      "alert_id": "c1f391a8-8be4-43cb-b0bb-2a138bb1092e",
      "channel": "EMAIL",
      "status": "DISPATCHED",
      "attempted_at": "2026-09-17T12:00:02Z",
      "recipient": "ops@preshield.local",
      "error_message": null
    }
  ],
  "successful_channels": ["CONSOLE", "EMAIL"],
  "failed_channels": [],
  "overall_status": "DISPATCHED"
}
```

---

## 8. Security & Future Provider Integration

1. **Security Isolation**:
   - Zero credentials or API keys exist in the repository for notification vendors.
   - Pydantic models enforce `extra="forbid"` to prevent payload injection.
   - The dispatch endpoints execute in-memory with zero socket or database persistence vulnerabilities.
2. **Future Production Path**:
   - For real-world deployments in subsequent production iterations, concrete `NotificationDispatcher` implementations (e.g. AWS SNS, SendGrid, Twilio) can be injected into `NotificationOrchestrator` via dependency injection without modifying the pure alert building or suppression business logic.
