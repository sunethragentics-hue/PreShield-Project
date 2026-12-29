"""PRE-SHIELD Phase 4E Deterministic Demonstration.

Demonstrates deterministic, decoupled decision explanation and evidence traceability
built upon Phase 4C StateAssessment, Phase 4B EvidenceSnapshot, and Phase 4D RAI/AWE outputs.

Prototype Disclaimer:
  All explanations, factors, and traces are descriptive software summaries of
  synthetic prototype analytical outputs. They do NOT constitute real-world
  flood warnings, emergency action recommendations, evacuation orders, or
  disaster decisions.
"""

import ast
from datetime import datetime, timezone
from pathlib import Path
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from pydantic import ValidationError

from backend.app.models.observation import Observation, ParameterType
from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.explanation.builder import DecisionExplanationBuilder
from engine.explanation.models import DecisionExplanation, EvidenceTrace, ExplanationFactor
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.models import StateAssessment, StateLevel


def run_demo():
    print("=" * 60)
    print("PRE-SHIELD PHASE 4E DETERMINISTIC DEMONSTRATION")
    print("=" * 60)
    print("Prototype Disclaimer:")
    print("  Phase 4E produces a descriptive software explanation of synthetic")
    print("  analytical outputs. It does not constitute a real-world flood warning,")
    print("  emergency instruction, evacuation recommendation, or disaster decision.\n")

    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    site_id = "BASIN_NORTH_01"

    # 1. Contributing Observation UUIDs
    obs_ids = [
        UUID("11111111-1111-4111-8111-111111111111"),
        UUID("22222222-2222-4222-8222-222222222222"),
        UUID("33333333-3333-4333-8333-333333333333"),
    ]

    # 2. Phase 4B Features (rainfall, water_level, soil_moisture all rising)
    rain_feat = TemporalFeature(
        site_id=site_id,
        parameter=ParameterType.RAINFALL,
        window_start=t0,
        window_end=t0,
        sample_count=5,
        latest_value=15.0,
        first_value=10.0,
        mean=12.5,
        minimum=10.0,
        maximum=15.0,
        absolute_change=5.0,
        rate_of_change=1.0,
        trend_direction=TrendDirection.RISING,
        anomaly_count=1,
        anomaly_ratio=0.2,
    )
    water_feat = TemporalFeature(
        site_id=site_id,
        parameter=ParameterType.WATER_LEVEL,
        window_start=t0,
        window_end=t0,
        sample_count=5,
        latest_value=2.2,
        first_value=1.5,
        mean=1.85,
        minimum=1.5,
        maximum=2.2,
        absolute_change=0.7,
        rate_of_change=0.14,
        trend_direction=TrendDirection.RISING,
        anomaly_count=1,
        anomaly_ratio=0.2,
    )
    soil_feat = TemporalFeature(
        site_id=site_id,
        parameter=ParameterType.SOIL_MOISTURE,
        window_start=t0,
        window_end=t0,
        sample_count=5,
        latest_value=32.0,
        first_value=28.0,
        mean=30.0,
        minimum=28.0,
        maximum=32.0,
        absolute_change=4.0,
        rate_of_change=0.8,
        trend_direction=TrendDirection.RISING,
        anomaly_count=0,
        anomaly_ratio=0.0,
    )

    evidence_snapshot = EvidenceSnapshot(
        site_id=site_id,
        timestamp=t0,
        rainfall_feature=rain_feat,
        water_level_feature=water_feat,
        soil_moisture_feature=soil_feat,
        available_parameters=[
            ParameterType.RAINFALL,
            ParameterType.WATER_LEVEL,
            ParameterType.SOIL_MOISTURE,
        ],
        missing_parameters=[],
        coverage_ratio=1.0,
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )

    # 3. Phase 4C State Assessment (S2 -> S3 transition)
    state_assessment = StateAssessment(
        site_id=site_id,
        timestamp=t0,
        state=StateLevel.S3,
        previous_state=StateLevel.S2,
        state_changed=True,
        evidence_coverage=1.0,
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        supporting_reasons=[
            "Strong multi-sensor worsening evidence: 3 channels rising, 2 anomalous channels."
        ],
    )

    # 4. Phase 4D RAI and AWE Assessments
    rai_assessment = RAIAssessment(
        site_id=site_id,
        state=StateLevel.S3,
        evidence_coverage=1.0,
        anomaly_ratio=0.1333,
        rising_parameter_count=3,
        anomalous_parameter_count=2,
        rai_score=0.7700,
        confidence=1.0,
        reasons=[
            "Evidence coverage: 1.00.",
            "Anomaly contribution: 2 total anomalies (component: 0.20).",
            "Trend contribution: 3 rising channels (component: 1.00).",
            "State contribution: S3 (component: 0.60).",
        ],
    )

    awe_assessment = AWEAssessment(
        site_id=site_id,
        state=StateLevel.S3,
        rai_score=0.7700,
        estimated_window_minutes=36.90,
        confidence=1.0,
        status=AWEStatus.ESTIMATED,
        reasons=[
            "Base window 60.0 min for state S3 adjusted by RAI 0.7700 to 36.90 min."
        ],
    )

    # 5. Build Explanation using DecisionExplanationBuilder
    builder = DecisionExplanationBuilder()
    explanation = builder.build(
        state_assessment=state_assessment,
        evidence_snapshot=evidence_snapshot,
        rai_assessment=rai_assessment,
        awe_assessment=awe_assessment,
        observation_ids=obs_ids,
    )

    # Print Formatted Analytical Summary
    print(f"State:                 {explanation.state.value}")
    print(f"Previous State:        {explanation.previous_state.value if explanation.previous_state else 'None'}")
    print(f"State Changed:         {explanation.state_changed}")
    print(f"Evidence Coverage:     {explanation.evidence_coverage:.4f}")
    print(f"Anomaly Count:         {explanation.anomaly_count}")
    print(f"Anomalous Parameters:  {', '.join(p.value for p in explanation.anomalous_parameters)}")
    print(f"Rising Parameters:     {', '.join(p.value for p in explanation.rising_parameters)}")
    print(f"Falling Parameters:    {', '.join(p.value for p in explanation.falling_parameters) or 'none'}")
    print(f"Stable Parameters:     {', '.join(p.value for p in explanation.stable_parameters) or 'none'}")
    print(f"RAI Score:             {explanation.rai_score:.4f}" if explanation.rai_score is not None else "RAI Score:             None")
    print(f"RAI Confidence:        {explanation.rai_confidence:.4f}" if explanation.rai_confidence is not None else "RAI Confidence:        None")
    print(f"AWE Status:            {explanation.awe_status}")
    print(f"AWE Estimated Minutes: {explanation.awe_estimated_minutes:.2f} min" if explanation.awe_estimated_minutes is not None else "AWE Estimated Minutes: None")
    print(f"Primary Rationale:     {explanation.primary_rationale}\n")

    print("Factors:")
    for f in explanation.factors:
        print(f"  - [{f.factor}] {f.value}: {f.description}")

    print("\nEvidence Trace:")
    print(f"  - Observation IDs: {explanation.trace.observation_ids}")
    print(f"  - Parameters:       {[p.value for p in explanation.trace.parameters]}")
    print(f"  - Anomaly Count:    {explanation.trace.anomaly_count}")
    print(f"  - Coverage Ratio:   {explanation.trace.coverage_ratio:.2f}\n")

    # Programmatic Assertions
    assert explanation.site_id == site_id, "Site ID mismatch"
    assert explanation.state == StateLevel.S3, "State mismatch"
    assert explanation.previous_state == StateLevel.S2, "Previous state mismatch"
    assert explanation.state_changed is True, "State changed flag mismatch"
    assert explanation.evidence_coverage == 1.0, "Evidence coverage mismatch"
    assert explanation.anomaly_count == 2, "Anomaly count mismatch"
    assert explanation.anomalous_parameters == [ParameterType.RAINFALL, ParameterType.WATER_LEVEL], "Anomalous channels mismatch"
    assert explanation.rising_parameters == [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ], "Rising channels mismatch"
    assert explanation.falling_parameters == [], "Falling channels mismatch"
    assert explanation.stable_parameters == [], "Stable channels mismatch"
    assert explanation.rai_score == 0.7700, "RAI score mismatch"
    assert explanation.rai_confidence == 1.0, "RAI confidence mismatch"
    assert explanation.awe_status == "ESTIMATED", "AWE status mismatch"
    assert explanation.awe_estimated_minutes == 36.90, "AWE estimated minutes mismatch"
    assert explanation.primary_rationale == "Strong multi-sensor worsening evidence: 3 channels rising, 2 anomalous channels.", "Rationale preservation mismatch"
    assert explanation.trace.observation_ids == obs_ids, "Trace observation IDs mismatch"
    assert explanation.trace.parameters == [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ], "Trace parameters mismatch"
    assert explanation.trace.anomaly_count == 2, "Trace anomaly count mismatch"
    assert explanation.trace.coverage_ratio == 1.0, "Trace coverage ratio mismatch"

    # Verify Canonical Observation Contract unchanged
    obs_fields = Observation.model_fields.keys()
    assert "explanation_id" not in obs_fields, "Observation model must not contain explanation fields"
    assert "factors" not in obs_fields, "Observation model must not contain explanation fields"
    assert "trace" not in obs_fields, "Observation model must not contain explanation fields"

    # Verify unknown fields rejected by extra="forbid"
    try:
        DecisionExplanation(
            site_id=site_id,
            timestamp=t0,
            state=StateLevel.S3,
            state_changed=True,
            evidence_coverage=1.0,
            anomaly_count=2,
            primary_rationale="Test rationale",
            trace=explanation.trace,
            unauthorized_field="disallowed",
        )
        assert False, "Failed to reject extra field on DecisionExplanation"
    except ValidationError:
        pass

    # Verify Architectural Isolation (zero forbidden imports in engine/explanation/)
    forbidden = {"sqlalchemy", "psycopg", "psycopg2", "fastapi", "requests", "httpx", "simulator"}
    exp_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "explanation"
    assert exp_dir.is_dir(), f"Directory {exp_dir} missing"
    for py_file in exp_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in forbidden, f"Forbidden import '{alias.name}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden, f"Forbidden from-import '{node.module}' in {py_file.name}"

    print("=" * 60)
    print("ALL PHASE 4E DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()
    sys.exit(0)
