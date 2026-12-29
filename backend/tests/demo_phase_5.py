"""PRE-SHIELD Phase 5 Deterministic Demonstration.

Demonstrates the complete end-to-end analytical pipeline orchestration:
Observation -> Quality -> Baselines -> Anomalies -> Features -> Evidence -> State -> RAI -> AWE -> Explanation -> PipelineResult

Prototype Disclaimer:
  All calculations, states, scores, and windows in this demonstration are
  synthetic prototype parameters for software validation. They do NOT
  constitute real-world flood forecasts, disaster warnings, evacuation
  instructions, or emergency dispatch orders.
"""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
import socket
import sys
from uuid import UUID, uuid4

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from pydantic import ValidationError

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyStatus
from engine.baseline.models import BaselineProfile
from engine.decision.models import AWEStatus
from engine.features.models import TrendDirection
from engine.pipeline.models import PipelineResult, PipelineStatus
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.state.models import StateLevel


def run_demo():
    print("=" * 60)
    print("PRE-SHIELD PHASE 5 DETERMINISTIC DEMONSTRATION")
    print("=" * 60)
    print("Prototype Disclaimer:")
    print("  Phase 5 coordinates synthetic analytical components and does not")
    print("  constitute real-world flood prediction, emergency warning, evacuation")
    print("  authorization, or disaster-response decision-making.\n")

    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)
    t2 = t0 + timedelta(minutes=10)
    site_id = "BASIN_ORCH_01"

    # 1. Build deterministic multi-sensor dataset with valid, degraded, and invalid telemetry
    observations: list[Observation] = [
        # Rainfall: valid, rising, anomalous at t2 (value 16.0 vs baseline mean 10.0, std 1.5 -> z = 4.0)
        Observation(
            observation_id=UUID("11111111-0001-4000-8000-000000000001"),
            timestamp=t0,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="rain_01",
            parameter=ParameterType.RAINFALL,
            value=10.0,
            unit="mm/hr",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        Observation(
            observation_id=UUID("11111111-0001-4000-8000-000000000002"),
            timestamp=t1,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="rain_01",
            parameter=ParameterType.RAINFALL,
            value=13.0,
            unit="mm/hr",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        Observation(
            observation_id=UUID("11111111-0001-4000-8000-000000000003"),
            timestamp=t2,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="rain_01",
            parameter=ParameterType.RAINFALL,
            value=16.0,
            unit="mm/hr",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        # Water Level: valid, rising, anomalous at t2 (value 2.2 vs baseline mean 1.5, std 0.2 -> z = 3.5)
        Observation(
            observation_id=UUID("22222222-0002-4000-8000-000000000001"),
            timestamp=t0,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="water_01",
            parameter=ParameterType.WATER_LEVEL,
            value=1.5,
            unit="m",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        Observation(
            observation_id=UUID("22222222-0002-4000-8000-000000000002"),
            timestamp=t1,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="water_01",
            parameter=ParameterType.WATER_LEVEL,
            value=1.8,
            unit="m",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        Observation(
            observation_id=UUID("22222222-0002-4000-8000-000000000003"),
            timestamp=t2,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="water_01",
            parameter=ParameterType.WATER_LEVEL,
            value=2.2,
            unit="m",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        # Soil Moisture: valid, rising, normal at t2 (value 32.0 vs baseline mean 30.0, std 2.0 -> z = 1.0)
        Observation(
            observation_id=UUID("33333333-0003-4000-8000-000000000001"),
            timestamp=t0,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="soil_01",
            parameter=ParameterType.SOIL_MOISTURE,
            value=30.0,
            unit="%",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        Observation(
            observation_id=UUID("33333333-0003-4000-8000-000000000002"),
            timestamp=t1,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="soil_01",
            parameter=ParameterType.SOIL_MOISTURE,
            value=31.0,
            unit="%",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        Observation(
            observation_id=UUID("33333333-0003-4000-8000-000000000003"),
            timestamp=t2,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="soil_01",
            parameter=ParameterType.SOIL_MOISTURE,
            value=32.0,
            unit="%",
            quality_score=1.0,
            reliability_score=1.0,
        ),
        # Degraded Observation: quality_score < 0.80 (properly isolated by quality engine)
        Observation(
            observation_id=UUID("44444444-0004-4000-8000-000000000001"),
            timestamp=t1,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="soil_01",
            parameter=ParameterType.SOIL_MOISTURE,
            value=30.5,
            unit="%",
            quality_score=0.65,
            reliability_score=0.90,
        ),
        # Invalid Observation: unit mismatch (unit="m" for rainfall, rejected by quality engine)
        Observation(
            observation_id=UUID("55555555-0005-4000-8000-000000000001"),
            timestamp=t1,
            site_id=site_id,
            source_id="sim_alpha",
            sensor_id="rain_01",
            parameter=ParameterType.RAINFALL,
            value=11.0,
            unit="m",
            quality_score=1.0,
            reliability_score=1.0,
        ),
    ]

    # 2. Historical Baseline Profiles for the monitoring site
    baselines: list[BaselineProfile] = [
        BaselineProfile(
            profile_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
            site_id=site_id,
            parameter=ParameterType.RAINFALL,
            sample_count=100,
            mean=10.0,
            standard_deviation=1.5,
            minimum=5.0,
            maximum=15.0,
            start_time=t0 - timedelta(days=7),
            end_time=t0,
        ),
        BaselineProfile(
            profile_id=UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),
            site_id=site_id,
            parameter=ParameterType.WATER_LEVEL,
            sample_count=100,
            mean=1.5,
            standard_deviation=0.2,
            minimum=1.0,
            maximum=2.0,
            start_time=t0 - timedelta(days=7),
            end_time=t0,
        ),
        BaselineProfile(
            profile_id=UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc"),
            site_id=site_id,
            parameter=ParameterType.SOIL_MOISTURE,
            sample_count=100,
            mean=30.0,
            standard_deviation=2.0,
            minimum=24.0,
            maximum=36.0,
            start_time=t0 - timedelta(days=7),
            end_time=t0,
        ),
    ]

    # 3. Execute the full PREShieldPipeline
    pipeline = PREShieldPipeline()
    result = pipeline.run(
        observations=observations,
        baselines=baselines,
        site_id=site_id,
        start_time=t0,
        end_time=t2,
        previous_state=StateLevel.S3,
    )

    # 4. Print structured demonstration output
    print(f"Input observations:    {result.observation_count}")
    print(f"Valid observations:    {result.valid_observation_count}")
    print(f"Pipeline status:       {result.status.value}\n")

    print("Anomaly results:")
    for a in result.anomaly_assessments:
        z_str = f"{a.z_score:.2f}" if a.z_score is not None else "None"
        print(f"  - [{a.parameter.value}] ID: {str(a.observation_id)[:8]}... Status: {a.status.value:<21} z-score: {z_str}")

    print("\nEvidence:")
    ev = result.evidence_snapshot
    assert ev is not None
    print(f"  - Coverage:             {ev.coverage_ratio:.2f}")
    print(f"  - Anomaly Count:        {ev.anomaly_count}")
    print(f"  - Anomalous Parameters: {[p.value for p in ev.anomalous_parameters]}")
    trends = []
    if ev.rainfall_feature:
        trends.append(f"rainfall={ev.rainfall_feature.trend_direction.value}")
    if ev.water_level_feature:
        trends.append(f"water_level={ev.water_level_feature.trend_direction.value}")
    if ev.soil_moisture_feature:
        trends.append(f"soil_moisture={ev.soil_moisture_feature.trend_direction.value}")
    print(f"  - Trends:               {', '.join(trends)}\n")

    print("State:")
    st = result.state_assessment
    assert st is not None
    print(f"  - Previous State:       {st.previous_state.value if st.previous_state else 'None'}")
    print(f"  - Current State:        {st.state.value}")
    print(f"  - State Changed:        {st.state_changed}")
    print(f"  - Primary Reason:       {st.supporting_reasons[0] if st.supporting_reasons else 'None'}\n")

    print("RAI:")
    rai = result.rai_assessment
    assert rai is not None
    print(f"  - Score:                {rai.rai_score:.4f}")
    print(f"  - Confidence:           {rai.confidence:.2f}\n")

    print("AWE:")
    awe = result.awe_assessment
    assert awe is not None
    print(f"  - Status:               {awe.status.value}")
    print(f"  - Estimated Minutes:    {awe.estimated_window_minutes:.2f} min\n")

    print("Explanation:")
    exp = result.explanation
    assert exp is not None
    print(f"  - Primary Rationale:    {exp.primary_rationale}")
    print("  - Factors:")
    for f in exp.factors:
        print(f"      * [{f.factor}] {f.value}: {f.description}")
    print("  - Trace:")
    print(f"      * Observation IDs:  {len(exp.trace.observation_ids)} contributing")
    print(f"      * Parameters:       {[p.value for p in exp.trace.parameters]}")
    print(f"      * Anomaly Count:    {exp.trace.anomaly_count}")
    print(f"      * Coverage Ratio:   {exp.trace.coverage_ratio:.2f}\n")

    # 5. Programmatic Assertions
    assert result.observation_count == 11, "Observation count mismatch"
    assert result.valid_observation_count == 9, "Valid observation count mismatch (1 degraded + 1 invalid isolated)"
    assert result.status == PipelineStatus.PARTIAL, "Pipeline status must be PARTIAL due to degraded/invalid observations"
    assert ev.coverage_ratio == 1.0, "Coverage ratio must be 1.0 across valid observations"
    assert ev.anomaly_count == 3, "Anomaly count must equal 3 (2 in rainfall, 1 in water_level)"
    assert ev.anomalous_parameters == [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]
    assert st.state == StateLevel.S4, "Candidate state must evaluate to S4"
    assert st.previous_state == StateLevel.S3, "Previous state must propagate S3"
    assert st.state_changed is True, "State changed flag must be True (S3 -> S4)"
    assert 0.0 <= rai.rai_score <= 1.0, "RAI score must be clamped in [0, 1]"
    assert awe.status == AWEStatus.ESTIMATED, "AWE status must be ESTIMATED"
    assert 1.0 <= awe.estimated_window_minutes <= 30.0, "AWE window for S4 must be in [1.0, 30.0]"
    assert len(exp.factors) > 0, "Factors must be populated"
    assert len(exp.trace.observation_ids) == 11, "Trace must preserve all site observation IDs"

    # 6. Architectural Verification
    # (1) Observation model immutability
    obs_fields = Observation.model_fields.keys()
    for forbidden in ["pipeline_id", "status", "rai_score", "awe_minutes", "factors", "trace"]:
        assert forbidden not in obs_fields, f"Observation must not contain {forbidden}"

    # (2) Pipeline models extra="forbid"
    try:
        PipelineResult(
            site_id=site_id,
            timestamp=t2,
            status=PipelineStatus.SUCCESS,
            observation_count=0,
            valid_observation_count=0,
            unauthorized_field="disallowed",
        )
        assert False, "PipelineResult must reject extra fields"
    except ValidationError:
        pass

    # (3)-(6) Engine architectural isolation: AST inspection
    forbidden_modules = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    pipeline_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "pipeline"
    for py_file in pipeline_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden_modules, f"Forbidden import '{alias.name}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden_modules, f"Forbidden from-import '{node.module}' in {py_file.name}"

    # (7)-(8) Zero external network calls
    orig_connect = socket.socket.connect

    def forbidden_connect(*args, **kwargs):
        raise RuntimeError("External network call detected!")

    socket.socket.connect = forbidden_connect
    try:
        pipeline.run(observations[:3], baselines, site_id, t0, t2)
    finally:
        socket.socket.connect = orig_connect

    print("=" * 60)
    print("ALL PHASE 5 DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()
    sys.exit(0)
