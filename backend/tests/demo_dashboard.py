"""PRE-SHIELD Dashboard End-to-End Demonstration Script.

Simulates and verifies complete frontend-backend interaction flows for the
PRE-SHIELD Web Demonstration Dashboard.

Demonstrates:
1. CORS Preflight & API Availability
2. Initial Pipeline State Fetching (/api/v1/pipeline/latest)
3. Synthetic Replay Scenarios Enumeration (/api/v1/replay/scenarios)
4. Escalation Scenario Execution & Real-time State Transition (S0 -> S5)
5. Multi-Sensor Evidence Fusion, Anomaly Detection & RAI/AWE Scoring
6. Explainable Decision Traceability & Synthetic Alert Dispatch
7. Recovery Scenario Execution (S2 -> S0)
8. Pipeline Execution Observability & 13-Stage Audit Logs

PROTOTYPE DISCLAIMER:
This script demonstrates software validation and synthetic telemetry processing.
It does NOT perform real-world flood prediction, emergency decision-making,
or public disaster alerting.
"""

import os
import sys

# Ensure repository root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from fastapi.testclient import TestClient
from backend.app.main import app

def run_dashboard_demo() -> bool:
    print("=" * 80)
    print("PRE-SHIELD - WEB DEMONSTRATION DASHBOARD BACKEND DEMO")
    print("=" * 80)
    print("RESEARCH & SOFTWARE VERIFICATION PROTOTYPE ONLY")
    print("Zero real-world flood forecasting or emergency dispatch.")
    print("-" * 80)

    client = TestClient(app)
    assertions = 0

    # Step 1: CORS Preflight
    print("\n[Step 1/8] Verifying CORS Configuration for Dashboard...")
    cors_res = client.options(
        "/api/v1/pipeline/latest",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors_res.status_code == 200, f"CORS failed: {cors_res.status_code}"
    assert cors_res.headers.get("access-control-allow-origin") in ["*", "http://localhost:5173"]
    assertions += 2
    print("  [OK] CORS preflight accepted with Access-Control-Allow-Origin header.")

    # Step 2: Fetch Initial Pipeline Result
    print("\n[Step 2/8] Fetching Latest Pipeline Evaluation (/api/v1/pipeline/latest)...")
    init_res = client.get("/api/v1/pipeline/latest")
    assert init_res.status_code == 200
    init_data = init_res.json()
    assert "pipeline_id" in init_data
    assert "state_assessment" in init_data
    assert init_data["state_assessment"]["state"] == "S0"
    assertions += 3
    print(f"  [OK] Initial state evaluated: {init_data['state_assessment']['state']} (Baseline Normal)")
    print(f"  [OK] Observations processed: {init_data['observation_count']}")

    # Step 3: Enumerate Replay Scenarios
    print("\n[Step 3/8] Fetching Pre-configured Scenarios (/api/v1/replay/scenarios)...")
    sc_res = client.get("/api/v1/replay/scenarios")
    assert sc_res.status_code == 200
    sc_data = sc_res.json()
    assert len(sc_data) >= 5
    assertions += 2
    for sc in sc_data:
        print(f"  * {sc['name']} ({sc['scenario_type']}): {sc['step_count']} steps, trajectory: {sc['expected_trajectory']}")

    # Step 4: Run Escalation Scenario (S0 -> S5)
    print("\n[Step 4/8] Running Escalation Scenario Replay ('ESCALATING')...")
    escalate_res = client.post("/api/v1/replay/run", json={"scenario_type": "ESCALATING", "site_id": "site-01"})
    assert escalate_res.status_code == 200
    esc_data = escalate_res.json()
    assert esc_data["validation_passed"] is True
    assert esc_data["final_state"] in ["S4", "S5"]
    assertions += 3
    print(f"  [OK] Replay completed in {esc_data['duration_ms']:.2f}ms")
    print(f"  [OK] Replay steps: {esc_data['total_steps']}")
    print(f"  [OK] Final Reached State: {esc_data['final_state']}")
    print(f"  [OK] Observed States Sequence: {esc_data['states_observed']}")

    # Step 5: Verify Updated Pipeline State
    print("\n[Step 5/8] Verifying Updated Pipeline Analytical Layers...")
    pipe_res = client.get("/api/v1/pipeline/latest")
    assert pipe_res.status_code == 200
    pipe_data = pipe_res.json()

    state = pipe_data["state_assessment"]["state"]
    evidence = pipe_data["evidence_snapshot"]
    rai = pipe_data["rai_assessment"]
    awe = pipe_data["awe_assessment"]
    alert = pipe_data["alert_event"]

    assert state in ["S4", "S5"]
    assert evidence["coverage_ratio"] > 0
    assert rai["rai_score"] > 0.3
    assertions += 3
    print(f"  [OK] Active State Machine: {state}")
    print(f"  [OK] Evidence Coverage: {evidence['coverage_ratio'] * 100:.0f}% ({len(evidence['available_parameters'])} channels)")
    print(f"  [OK] Risk Assessment Index (RAI): {rai['rai_score']:.2f} (Confidence: {rai['confidence'] * 100:.0f}%)")
    if awe and awe.get("estimated_window_minutes"):
        print(f"  [OK] Action Window (AWE): {awe['estimated_window_minutes']:.1f} mins (Status: {awe['status']})")
    if alert:
        print(f"  [OK] Synthetic Alert: {alert['severity']} - Status: {alert['status']}")

    # Step 6: Verify Explainable Decision Rationale
    print("\n[Step 6/8] Inspecting Decision Explanation & Factors (Phase 4D)...")
    explanation = pipe_data["explanation"]
    assert explanation is not None
    assert "primary_rationale" in explanation
    assert len(explanation["factors"]) > 0
    assertions += 3
    print(f"  [OK] Primary Rationale: {explanation['primary_rationale']}")
    print(f"  [OK] Contributing Factors ({len(explanation['factors'])}):")
    for f in explanation["factors"][:3]:
        print(f"    - [{f['factor']}]: {f['value']} ({f['description']})")

    # Step 7: Run Recovery Scenario (S2 -> S0)
    print("\n[Step 7/8] Running Recovery Scenario Replay ('RECOVERING')...")
    rec_res = client.post("/api/v1/replay/run", json={"scenario_type": "RECOVERING", "site_id": "site-01"})
    assert rec_res.status_code == 200
    rec_data = rec_res.json()
    assert rec_data["validation_passed"] is True
    assert rec_data["final_state"] == "S0"
    assertions += 3
    print(f"  [OK] Recovery trajectory validated: {rec_data['states_observed']}")
    print(f"  [OK] Final State returned safely to: {rec_data['final_state']}")

    # Step 8: Observability & 13-Stage Audit Logs
    print("\n[Step 8/8] Verifying Pipeline Observability Traces (Phases 8 & 9)...")
    trace = pipe_data["trace"]
    assert trace is not None
    assert "run_id" in trace
    assert len(trace["stage_events"]) >= 10
    assertions += 3
    print(f"  [OK] Run ID: {trace['run_id']}")
    print(f"  [OK] Total Execution Duration: {trace['duration_ms']:.2f} ms")
    print(f"  [OK] Stage Events Logged: {len(trace['stage_events'])}")

    runs_res = client.get("/api/v1/observability/runs?limit=5")
    assert runs_res.status_code == 200
    runs_data = runs_res.json()
    assert len(runs_data) > 0
    assertions += 2
    print(f"  [OK] Historical Run Traces persisted in memory: {len(runs_data)} runs")

    print("\n" + "=" * 80)
    print(f"DEMO SUCCESSFUL: {assertions} assertions verified with 0 failures!")
    print("The PRE-SHIELD Dashboard Backend is fully operational and compliant.")
    print("=" * 80)
    return True


if __name__ == "__main__":
    success = run_dashboard_demo()
    sys.exit(0 if success else 1)
