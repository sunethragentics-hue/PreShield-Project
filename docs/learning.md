# PRE-SHIELD Phase 7: Adaptive Baseline & Controlled Continuous Learning Specification

## 1. Overview & Purpose

PRE-SHIELD Phase 7 establishes the **Adaptive Baseline & Controlled Continuous Learning Foundation**.
It enables conservative, auditable updating of site-specific hazard baselines as fresh observation data arrives, preventing catastrophic baseline drift through strict software rejection gates and an explicit two-phase proposal/approval workflow.

```
Canonical Observation
        ↓
QualityEvaluator (engine/quality/) ──[INVALID / DEGRADED]──► REJECTED_QUALITY
        ↓ (VALID)
AnomalyDetector (engine/anomaly/) ──[ANOMALOUS / UNVERIFIED]──► REJECTED_ANOMALY
        ↓ (NORMAL)
LearningEligibilityEvaluator (engine/learning/eligibility.py)
        ├── Site Match Check ─────────[MISMATCH]──────────► REJECTED_SITE
        ├── Parameter Match Check ────[MISMATCH]──────────► REJECTED_PARAMETER
        └── Timestamp Sequencing ────[REGRESSION]────────► REJECTED_TIMESTAMP
        ↓ (ELIGIBLE)
BaselineProposalBuilder (engine/learning/proposal.py)
        ↓
IncrementalBaselineCalculator (engine/learning/incremental.py)
        ↓ (Parallel Sum-of-Squares Population Statistics)
BaselineUpdateProposal (status="PROPOSED")
        │
        ▼
BaselineApprovalPolicy (engine/learning/approval.py)
        ├── Added Samples > 0
        ├── Monotonic Sample Count Increase
        ├── Finite Arithmetic Values (no NaN/Inf)
        ├── Non-Negative Population Standard Deviation
        ├── Distribution Bounds (Min <= Mean <= Max)
        └── Extrema Range Preservation
        ↓
BaselineUpdateProposal (status="APPROVED" / "REJECTED")
        │
        ▼
BaselineVersionManager (engine/learning/versioning.py)
        ↓
BaselineVersion (Immutable, version_number += 1, parent_version_id linked)
        │
        ▼
BaselineVersionRepository (backend/app/services/baseline_version_repository.py)
        ↓
[Database: baseline_versions table]
```

> [!WARNING]
> **Prototype Disclaimer**:
> Phase 7 is a software continuous learning and baseline updating foundation. It provides deterministic, auditable mathematical updates with explicit data hygiene rejection gates. It does NOT constitute artificial intelligence, deep learning, automated flood prediction, or real-world disaster alerting.

---

## 2. Core Architectural Principles

1. **Gatekeeper Before Learning**:
   Observations are NOT automatically incorporated into baseline distributions. Only observations verified as `QualityStatus.VALID` and `AnomalyStatus.NORMAL` for the matching site and parameter with non-regressive timestamps are admitted. Anomalous, degraded, invalid, or out-of-order samples are explicitly rejected.

2. **Zero Modification to Canonical Observation**:
   `backend/app/models/observation.py` remains 100% immutable and source-agnostic. No learning fields, baseline flags, or update state are added to the observation model.

3. **Strict Package Isolation (`engine/learning/`)**:
   `engine/learning/` is a pure analytical package. It contains ZERO imports from `sqlalchemy`, `psycopg`, `psycopg2`, `fastapi`, `requests`, `httpx`, or `simulator`.

4. **Exact Mathematical Formulation**:
   Population standard deviation is computed via a parallel sum-of-squares formulation (Chan et al. / Welford):
   $$\mu_{12} = \frac{N_1 \mu_1 + N_2 \mu_2}{N_1 + N_2}$$
   $$M_{2,12} = M_{2,1} + M_{2,2} + \frac{N_1 N_2}{N_1 + N_2} (\mu_1 - \mu_2)^2$$
   $$\sigma_{12} = \sqrt{\frac{M_{2,12}}{N_1 + N_2}}$$
   This avoids storing or replaying historical raw observations while achieving floating-point exactness (< $10^{-9}$ error).

5. **Two-Phase Update Workflow**:
   Learning is split into two explicit stages:
   - **Proposal**: Candidate observations are screened and aggregated into an auditable `BaselineUpdateProposal` with status `PROPOSED`.
   - **Approval & Versioning**: A deterministic `BaselineApprovalPolicy` evaluates distribution bounds and statistical validity. If approved, an immutable `BaselineVersion` is stamped with an incremented version number and parent link.

6. **Immutable Provenance & Lineage**:
   Every `BaselineVersion` references its immediate `parent_version_id` and tracks the contributing observation UUIDs, allowing full lineage reconstruction back to root version 1.

---

## 3. Data Models (`engine/learning/models.py`)

All models enforce strict immutability and schema validation via `ConfigDict(frozen=True, extra="forbid")`.

### `LearningEligibility`
Enumeration of gatekeeper decisions:
- `ELIGIBLE`: Observation meets all quality, anomaly normality, parameter, site, and chronological constraints.
- `REJECTED_QUALITY`: Observation is invalid or degraded.
- `REJECTED_ANOMALY`: Observation is flagged as anomalous or lacking normality verification.
- `REJECTED_PARAMETER`: Observation parameter does not match the target baseline parameter.
- `REJECTED_SITE`: Observation site does not match the target baseline site.
- `REJECTED_TIMESTAMP`: Observation timestamp regresses or fails to advance.
- `REJECTED_BASELINE`: Target baseline profile is unavailable or corrupted.

### `LearningDecision`
Structured output from `LearningEligibilityEvaluator`:
- `observation_id: UUID`
- `site_id: str`
- `parameter: ParameterType`
- `decision: LearningEligibility`
- `reason: str`
- `evaluated_at: datetime`

### `BaselineStatistics`
Aggregate summary representing a baseline distribution:
- `sample_count: int` ($\ge 0$)
- `mean: float`
- `standard_deviation: float` ($\ge 0.0$, population standard deviation)
- `minimum: float`
- `maximum: float`

### `BaselineUpdateProposal`
Candidate baseline modification resulting from a batch of eligible observations:
- `proposal_id: UUID`
- `site_id: str`
- `parameter: ParameterType`
- `previous_sample_count: int`
- `added_sample_count: int`
- `proposed_sample_count: int`
- `previous_statistics: BaselineStatistics`
- `proposed_statistics: BaselineStatistics`
- `source_observation_ids: list[UUID]`
- `created_at: datetime`
- `status: str` (`"PROPOSED"`, `"APPROVED"`, or `"REJECTED"`)
- `rejection_reasons: list[str]`

### `BaselineVersion`
Immutable, versioned baseline record:
- `version_id: UUID`
- `site_id: str`
- `parameter: ParameterType`
- `version_number: int` ($\ge 1$, monotonically increasing)
- `statistics: BaselineStatistics`
- `source_observation_ids: list[UUID]`
- `parent_version_id: UUID | None`
- `created_at: datetime`

---

## 4. Components

### `LearningEligibilityEvaluator` (`engine/learning/eligibility.py`)
Performs deterministic evaluation against 5 sequential gates:
1. **Quality Check**: Rejects `INVALID` and `DEGRADED` observations.
2. **Parameter Match**: Rejects observations whose parameter does not match the target parameter.
3. **Site Match**: Rejects observations from a different site ID.
4. **Chronological Sequencing**: Rejects timestamps less than or equal to the previous timestamp.
5. **Normality Verification**: Rejects `ANOMALOUS`, `INSUFFICIENT_QUALITY`, `INSUFFICIENT_BASELINE`, or missing anomaly assessments (unless `allow_quality_only=True`).

### `IncrementalBaselineCalculator` (`engine/learning/incremental.py`)
Implements parallel sum-of-squares:
- Handles empty updates ($N_2 = 0$) by returning existing statistics.
- Handles cold-start initialization ($N_1 = 0$) by computing statistics from the new batch.
- Rejects non-finite values (NaN, $+\infty$, $-\infty$) with `ValueError`.

### `BaselineProposalBuilder` (`engine/learning/proposal.py`)
- Evaluates batches of observations.
- Discards ineligible observations with auditable rejection tracking.
- Sorts eligible observations chronologically.
- Produces a complete `BaselineUpdateProposal`.

### `BaselineApprovalPolicy` (`engine/learning/approval.py`)
Enforces 8 mathematical and distribution validation rules before committing a proposal:
1. Added sample count $> 0$.
2. Proposed sample count $>$ previous sample count.
3. Sample count arithmetic: $N_{proposed} == N_{prev} + N_{added}$.
4. Contributing observation ID count == added sample count.
5. All statistics are finite numbers.
6. Standard deviation $\ge 0.0$.
7. Distribution bounds: $\text{minimum} \le \text{mean} \le \text{maximum}$.
8. Global extrema: $\text{minimum}_{proposed} \le \text{minimum}_{prev}$ and $\text{maximum}_{proposed} \ge \text{maximum}_{prev}$.

### `BaselineVersionManager` (`engine/learning/versioning.py`)
- `create_version`: Staps approved proposals into immutable `BaselineVersion` instances with incremented version numbers ($v_1, v_2, \dots$).
- `same_statistics`: Compares distributions for equality within a given tolerance.
- `lineage`: Reconstructs complete parent ancestry from root version to current version.

### `LearningService` (`engine/learning/service.py`)
Orchestrates the pure in-memory pipeline:
- `propose_update()`
- `approve_update()`
- `create_version()`

---

## 5. Persistence (`backend/app/models/baseline_version_db.py`)

Dedicated `baseline_versions` database table preserving complete historical versions and parent links:

| Column | Type | Description |
|---|---|---|
| `id` | `UUID` | Primary key identifier |
| `site_id` | `VARCHAR(64)` | Monitoring site code (indexed) |
| `parameter` | `VARCHAR(32)` | Monitored hazard parameter (indexed) |
| `version_number` | `INTEGER` | Monotonically increasing version number (indexed) |
| `sample_count` | `INTEGER` | Number of contributing observation samples |
| `mean` | `FLOAT` | Population arithmetic mean |
| `standard_deviation` | `FLOAT` | Population standard deviation |
| `minimum` | `FLOAT` | Distribution minimum |
| `maximum` | `FLOAT` | Distribution maximum |
| `source_observation_ids` | `JSON` | List of contributing observation UUIDs |
| `parent_version_id` | `UUID` | Foreign key referencing parent `baseline_versions.id` |
| `created_at` | `DATETIME(TZ)` | UTC creation timestamp |

The legacy `baseline_profiles` table remains completely untouched and functional.

---

## 6. REST API Endpoints

All endpoints are mounted under `/api/v1/learning`:

| Method | Endpoint | Description | Status |
|---|---|---|---|
| `POST` | `/api/v1/learning/evaluate` | Evaluates an observation's eligibility against gatekeeper rules | 200 OK |
| `POST` | `/api/v1/learning/propose` | Formulates an incremental baseline update proposal | 200 OK |
| `POST` | `/api/v1/learning/approve` | Validates and approves/rejects a baseline update proposal | 200 OK |
| `POST` | `/api/v1/learning/version` | Creates and persists an auditable baseline version to DB | 200 OK |
