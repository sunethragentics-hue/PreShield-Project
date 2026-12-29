# PRE-SHIELD API Specification: Canonical Observation Ingestion

This document details the REST API endpoints for ingesting canonical observations in PRE-SHIELD.

**Base URL**: `/api/v1`

---

## 1. Single Observation Ingestion

### `POST /api/v1/observations`
Ingests and persists a single validated canonical observation record.

#### Request Body
- **Content-Type**: `application/json`
- **Schema**: Canonical `Observation`

```json
{
  "observation_id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
  "timestamp": "2026-09-12T10:15:00Z",
  "received_at": "2026-09-12T10:15:02Z",
  "site_id": "SITE-001",
  "source_id": "SIM",
  "sensor_id": "RAIN-001",
  "parameter": "rainfall",
  "value": 48.2,
  "unit": "mm/hr",
  "quality_score": 0.98,
  "reliability_score": 0.95,
  "latitude": 12.9716,
  "longitude": 77.5946,
  "metadata": {
    "gauge_type": "tipping_bucket"
  }
}
```

#### Field Specifications
| Field | Type | Required | Description | Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `observation_id` | UUID | Yes | Globally unique observation identifier | Valid RFC 4122 UUID |
| `timestamp` | DateTime | Yes | UTC observation timestamp | Timezone-aware UTC |
| `received_at` | DateTime | No (Default: Now) | UTC ingestion timestamp | Timezone-aware UTC |
| `site_id` | String | Yes | Monitoring site identifier | Non-empty string |
| `source_id` | String | Yes | Telemetry source/adapter provenance | Non-empty string |
| `sensor_id` | String | No | Sensor hardware/channel identifier | Nullable or non-empty string |
| `parameter` | String Enum | Yes | Monitored hazard variable | `"rainfall"`, `"water_level"`, `"soil_moisture"` |
| `value` | Float | Yes | Numerical reading | Finite real number (no NaN/Inf) |
| `unit` | String | Yes | Measurement engineering unit | Non-empty string |
| `quality_score` | Float | No (Default: 1.0) | Data hygiene/quality score | `0.0 <= score <= 1.0` |
| `reliability_score`| Float | No (Default: 1.0) | Sensor reliability score | `0.0 <= score <= 1.0` |
| `latitude` | Float | No | WGS84 latitude | `-90.0 <= lat <= 90.0` |
| `longitude` | Float | No | WGS84 longitude | `-180.0 <= lon <= 180.0` |
| `metadata` | Object | No (Default: `{}`) | Extensible auxiliary metadata | Valid JSON object |

#### Responses
- **`201 Created`**: Observation accepted and persisted.
  ```json
  {
    "status": "accepted",
    "observation_id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
  }
  ```
- **`409 Conflict`**: Duplicate `observation_id` submitted.
  ```json
  {
    "error": {
      "code": "CONFLICT_ERROR",
      "message": "Observation with ID 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11' already exists.",
      "details": {
        "observation_id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
      }
    }
  }
  ```
- **`422 Unprocessable Entity`**: Constraint validation failure.
- **`503 Service Unavailable`**: Database unavailable.

---

## 2. Batch Observation Ingestion

### `POST /api/v1/observations/batch`
Ingests and persists a batch of validated canonical observations in a single transactional operation.

#### Request Body
- **Content-Type**: `application/json`
- **Schema**: `ObservationBatchRequest`

```json
{
  "observations": [
    {
      "observation_id": "b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22",
      "timestamp": "2026-09-12T10:15:00Z",
      "site_id": "SITE-001",
      "source_id": "SIM",
      "parameter": "rainfall",
      "value": 52.4,
      "unit": "mm/hr",
      "quality_score": 0.99,
      "reliability_score": 0.95
    },
    {
      "observation_id": "c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33",
      "timestamp": "2026-09-12T10:15:00Z",
      "site_id": "SITE-001",
      "source_id": "SIM",
      "parameter": "water_level",
      "value": 4.15,
      "unit": "m",
      "quality_score": 0.96,
      "reliability_score": 0.92
    }
  ]
}
```

#### Responses
- **`201 Created`**: Batch accepted and persisted.
  ```json
  {
    "status": "accepted",
    "count": 2,
    "observation_ids": [
      "b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22",
      "c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"
    ]
  }
  ```
- **`400 Bad Request`**: Empty batch payload.
- **`409 Conflict`**: One or more `observation_id` elements conflict with existing records or within the batch payload.
- **`422 Unprocessable Entity`**: One or more elements fail schema validation.
- **`503 Service Unavailable`**: Database unavailable.
