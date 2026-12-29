# PRE-SHIELD Experiment Reproducibility Guide

> **Document Type**: Artifact Reproducibility & Replication Protocol  
> **System**: PRE-SHIELD (Predictive Self-Learning Pre-Disaster State & Action-Window System)  
> **Target Version**: Commit `HEAD`  
> **Publication Target**: Academic Peer-Reviewed Journal / Conference Submission  

---

## 1. Overview and Reproducibility Principles

This document provides complete, deterministic instructions enabling independent researchers to replicate every experimental result, benchmark, and figure reported in the PRE-SHIELD research paper.

The PRE-SHIELD analytical core is designed around four deterministic principles:
1. **Zero Randomness in Analytical Pipeline**: All algorithms (quality filtering, z-score anomaly detection, rate-of-change, evidence matrix, state machine, RAI score, AWE window, and adaptive learning) are strictly deterministic mathematical functions of input observations and baseline profiles.
2. **Stable Identifier Derivation**: Observation identifiers in scenario replay are derived deterministically using RFC 4122 UUID Version 5 with the DNS namespace:
   $$\text{UUID5}(\text{NAMESPACE\_DNS}, \text{"pre-shield:\{site\_id\}:\{param\}:\{step\}:\{sub\_idx\}"})$$
3. **Pure-Computational Pipeline**: The analytical pipeline executes without database I/O, external network calls, background threads, or wall-clock timing dependencies.
4. **Frozen Data Contracts**: Pydantic v2 schemas enforce `extra="forbid"` and frozen immutability across all analytical result objects.

---

## 2. Host System Prerequisites

The reference experimental environment is:

| Component | Minimum Version | Reference Version | Notes |
|---|---|---|---|
| **Operating System** | Windows 10/11, Ubuntu 22.04 LTS, or macOS 13+ | Windows 11 x86_64 | Platform-independent pure Python |
| **Python** | 3.11+ | 3.13.15 | Requires 64-bit interpreter |
| **Node.js** | 18.0+ | 22.20.0 | Required for dashboard UI only |
| **npm** | 9.0+ | 10.9.0 | Frontend package manager |
| **Git** | 2.30+ | 2.45+ | Version control |

---

## 3. Environment Installation and Setup

### 3.1 Repository Clone and Workspace Setup
Open a terminal in the root of the project directory:

```bash
# Clone the repository (if replicating from Git)
git clone <repository_url> pre-shield
cd pre-shield
```

### 3.2 Python Virtual Environment Setup
Create and activate an isolated Python virtual environment:

**On Windows (PowerShell / Command Prompt):**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**On Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3.3 Dependency Installation
Install backend application requirements, test dependencies, and scientific figure rendering libraries:

```bash
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
pip install pytest matplotlib python-docx
```

*Key Package Versions Verified*:
- `fastapi==0.135.1`
- `pydantic==2.12.5`
- `sqlalchemy==2.0.48`
- `uvicorn==0.41.0`
- `httpx==0.28.1`
- `pytest==9.1.1`
- `matplotlib==3.11.2`
- `python-docx==1.2.0`

---

## 4. Reproducing Automated Test Results

### 4.1 Running the Full Test Suite
To execute the complete 622-test automated suite:

```bash
pytest
```

To display a concise summary with execution duration:
```bash
pytest -q
```

**Expected Output**:
```
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 34%]
........................................................................ [ 46%]
........................................................................ [ 57%]
........................................................................ [ 69%]
........................................................................ [ 81%]
........................................................................ [ 92%]
..............................................                           [100%]
622 passed, 1 warning in 1.98s
```

### 4.2 Running Specific Test Subsystems
Researchers can inspect individual analytical stages:

```bash
# Verify the 13-stage pipeline orchestrator:
pytest backend/tests/test_pipeline.py

# Verify the S0-S5 state machine and single-step transitions:
pytest backend/tests/test_state_classifier.py backend/tests/test_state_transitions.py

# Verify the scenario replay runner and forbidden intelligence field validator:
pytest backend/tests/test_replay.py

# Verify the Welford/Chan adaptive baseline learning engine:
pytest backend/tests/test_baseline_proposal.py backend/tests/test_incremental_baseline.py

# Verify the RAI score and AWE action window calculators:
pytest backend/tests/test_rai.py backend/tests/test_awe.py
```

---

## 5. Reproducing Scenario Replay Experiments

### 5.1 Python Replay Script Execution
To replicate the step-by-step metrics (state transitions, RAI scores, AWE durations, and latency) across all 5 canonical scenarios:

Run the following script:

```bash
python -c "
import sys, os
sys.path.insert(0, os.path.abspath('.'))
from engine.replay.models import ScenarioType
from engine.replay.runner import ScenarioReplayRunner

runner = ScenarioReplayRunner()
for sc in [ScenarioType.NORMAL, ScenarioType.ESCALATING, ScenarioType.RECOVERING, ScenarioType.SENSOR_DEGRADED, ScenarioType.SENSOR_MISSING]:
    res = runner.run_scenario(sc, site_id='site-01')
    print(f'Scenario: {sc.value:<16} States: {res.states_observed} Passed: {res.validation_passed} Errors: {len(res.validation_errors)}')
"
```

**Expected Output**:
```
Scenario: NORMAL           States: ['S0', 'S0', 'S0'] Passed: True Errors: 0
Scenario: ESCALATING       States: ['S1', 'S2', 'S3', 'S4', 'S5'] Passed: True Errors: 0
Scenario: RECOVERING       States: ['S2', 'S1', 'S0'] Passed: True Errors: 0
Scenario: SENSOR_DEGRADED  States: ['S0', 'S0', 'S0'] Passed: True Errors: 0
Scenario: SENSOR_MISSING   States: ['S0', 'S0', 'S0'] Passed: True Errors: 0
```

### 5.2 Verifying the Architectural Forbidden-Field Validator
PRE-SHIELD includes an automated architectural boundary validator (`ReplayValidator` in `engine/replay/validator.py`) that audits analytical results to ensure no probabilistic or real-world emergency claims exist:

```bash
pytest backend/tests/test_replay.py -k "test_validator"
```

**Verified Forbidden Fields**:
- `risk_score` (Replaced by explicit prototype `rai_score`)
- `flood_probability` (Zero probabilistic claims)
- `emergency_order` (Zero automated evacuation commands)

---

## 6. Reproducing Research Figures

All 9 figures in `research_paper/FIGURES/` are generated via Matplotlib using exact source parameters and scenario replay logs:

```bash
python -c "
import subprocess
subprocess.run(['python', r'research_paper/FIGURES/generate_figures.py'], check=True)
"
```

*Figure Output Inventory*:
1. `fig1_system_architecture.png` (300 DPI, System Architecture & Subsystem Boundaries)
2. `fig2_processing_pipeline.png` (300 DPI, End-to-End 13-Stage Pipeline Workflow)
3. `fig3_state_transitions.png` (300 DPI, S0–S5 State Machine & Single-Step Invariant)
4. `fig4_sensor_trajectories.png` (300 DPI, Sensor Trajectories Across Escalating Steps)
5. `fig5_baseline_anomaly.png` (300 DPI, Z-Score Anomaly Cutoffs & Learning Eligibility Gate)
6. `fig6_multisensor_evidence_flow.png` (300 DPI, Multi-Sensor Evidence Fusion Instance)
7. `fig7_decision_flow.png` (300 DPI, Mathematical Coupling of RAI & AWE Indicators)
8. `fig8_replay_workflow.png` (300 DPI, Scenario Replay & Automated Validation Workflow)
9. `fig9_experimental_results.png` (300 DPI, RAI/AWE Dynamics & Latency Benchmarks)

---

## 7. Interactive System Execution (Optional)

### 7.1 Running the FastAPI Backend Service
```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive OpenAPI documentation will be accessible at:
- `http://127.0.0.1:8000/docs`

### 7.2 Running the React Telemetry Dashboard
```bash
cd dashboard
npm install
npm run dev
```
The operator interface will be available at `http://localhost:5173`.
