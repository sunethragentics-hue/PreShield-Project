# PRE-SHIELD Historical Baseline Engine

> [!IMPORTANT]
> **Descriptive Statistics Disclaimer**:
> Baseline statistics are descriptive historical measurements and are not themselves hazard predictions or risk scores.
>
> **Prototype Scope**:
> No real-world flood thresholds are implemented in Phase 4A.1.
>
> **Pure Analytical Architecture**:
> `BaselineBuilder` is a pure mathematical module operating exclusively on in-memory `Observation` collections. It does not import SQLAlchemy, database drivers, or web frameworks.

---

## 1. Baseline Architecture

```
                 [Historical Ingested Observations]
                                │
                                ▼
                   [QualityEvaluator.filter_valid]
                   (Excludes DEGRADED and INVALID data)
                                │
                                ▼
                       [BaselineBuilder]
            ┌───────────────────┼───────────────────┐
            ▼                   ▼                   ▼
     Rainfall Profile   Water Level Profile  Soil Moisture Profile
     ├── sample_count   ├── sample_count     ├── sample_count
     ├── mean           ├── mean             ├── mean
     ├── std_deviation  ├── std_deviation    ├── std_deviation
     ├── min / max      ├── min / max        ├── min / max
     └── start / end    └── start / end      └── start / end
                                │
                                ▼
                    [BaselineRepository]
                                │
                                ▼
                 [Database: baseline_profiles table]
```

---

## 2. Statistical Definitions

### Sample Count ($N$)
The total count of observations matching the parameter and site that passed `QualityEvaluator` with `QualityStatus.VALID`.

### Arithmetic Mean ($\mu$)
$$\mu = \frac{1}{N} \sum_{i=1}^{N} x_i$$

### Population Standard Deviation ($\sigma$)
For this prototype, the complete historical observation set within the window is treated as a population:
$$\sigma = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (x_i - \mu)^2}$$

### Minimum & Maximum ($\min, \max$)
$$\min = \min_{1 \le i \le N} x_i, \quad \max = \max_{1 \le i \le N} x_i$$

### Time Window Bounds
- `start_time`: Minimum UTC observation timestamp in the valid sample set.
- `end_time`: Maximum UTC observation timestamp in the valid sample set.

---

## 3. Handling Insufficient Data

If zero valid observations are available for a requested parameter or site, the engine **never fabricates synthetic placeholders**. Instead, it raises an explicit `InsufficientDataError` condition:

```python
from engine.baseline import BaselineBuilder, InsufficientDataError

try:
    profiles = BaselineBuilder.build(observations, site_id="SITE-001")
except InsufficientDataError as exc:
    print(f"Cannot compute baseline: {exc}")
```

---

## 4. Database Persistence Model

Persistent baseline profiles are stored in the dedicated `baseline_profiles` table ([backend/app/models/baseline_profile_db.py](file:///c:/Users/Tushar/Desktop/agentics%20project/backend/app/models/baseline_profile_db.py)), preserving strict physical and logical separation from the raw `observations` table:

```sql
CREATE TABLE baseline_profiles (
    id UUID PRIMARY KEY,
    site_id VARCHAR(64) NOT NULL,
    parameter VARCHAR(32) NOT NULL,
    sample_count INTEGER NOT NULL,
    mean FLOAT NOT NULL,
    standard_deviation FLOAT NOT NULL,
    minimum FLOAT NOT NULL,
    maximum FLOAT NOT NULL,
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);
```

---

## 5. API Endpoint

Build and persist baseline profiles via the versioned API:

```http
POST /api/v1/baselines/build
Content-Type: application/json

{
  "site_id": "SITE-001",
  "start_time": "2026-09-01T00:00:00Z",
  "end_time": "2026-09-01T01:00:00Z"
}
```

Response (`HTTP 200`):
```json
{
  "site_id": "SITE-001",
  "count": 3,
  "profiles": [
    {
      "profile_id": "b78b0561-55ad-47bc-8a39-38b3cfeb3709",
      "site_id": "SITE-001",
      "parameter": "rainfall",
      "sample_count": 60,
      "mean": 1.2415,
      "standard_deviation": 0.2311,
      "minimum": 0.81,
      "maximum": 1.72,
      "start_time": "2026-09-01T00:00:00Z",
      "end_time": "2026-09-01T00:59:00Z",
      "created_at": "2026-09-17T16:55:00Z"
    }
  ]
}
```
