"""Deterministic programmatic demonstration of PRE-SHIELD Phase 4B.

Demonstrates:
1. Scenario 1: Water level increasing [2.0, 2.2, 2.4, 2.6, 2.8] -> RISING, change=0.8
2. Scenario 2: Rainfall decreasing [20, 18, 15, 12, 10] -> FALLING
3. Scenario 3: Soil moisture fluctuating within tolerance [40.0, 40.01, 39.99, 40.00, 40.005] -> STABLE
4. Quality gate: Exclusion of degraded and invalid observations
5. Anomaly integration: Anomaly counting and ratio calculation
6. Three-sensor EvidenceSnapshot: coverage_ratio = 1.0
7. Missing sensor EvidenceSnapshot: coverage_ratio = 2/3 (0.6667)
8. AST architectural import verification
"""

import ast
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.features.evidence import EvidenceAggregator
from engine.features.models import TrendDirection
from engine.features.temporal import TemporalFeatureBuilder


def make_obs(
    parameter: ParameterType,
    val: float,
    unit: str,
    offset_minutes: int,
    q_score: float = 1.0,
    r_score: float = 1.0,
    obs_id=None,
) -> Observation:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    return Observation(
        observation_id=obs_id or uuid4(),
        timestamp=t0 + timedelta(minutes=offset_minutes),
        site_id="SITE_DEMO_4B",
        source_id="sim_demo",
        sensor_id=f"sensor_{parameter.value}",
        parameter=parameter,
        value=val,
        unit=unit,
        quality_score=q_score,
        reliability_score=r_score,
    )


def run_demonstration():
    print("=" * 70)
    print("PRE-SHIELD PHASE 4B DETERMINISTIC DEMONSTRATION")
    print("=" * 70)

    builder = TemporalFeatureBuilder(trend_tolerance=0.01)
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    t_end = t0 + timedelta(hours=2)

    # -------------------------------------------------------------
    # 1. Scenario 1: Water Level [2.0, 2.2, 2.4, 2.6, 2.8] -> RISING
    # -------------------------------------------------------------
    print("\n--- Scenario 1: Water Level Trend ---")
    water_vals = [2.0, 2.2, 2.4, 2.6, 2.8]
    water_obs = [
        make_obs(ParameterType.WATER_LEVEL, v, "m", i * 10)
        for i, v in enumerate(water_vals)
    ]
    water_feat = builder.build(water_obs, None, "SITE_DEMO_4B", ParameterType.WATER_LEVEL, t0, t_end)

    print(f"Values: {water_vals}")
    print(f"  First Value     : {water_feat.first_value:.2f}")
    print(f"  Latest Value    : {water_feat.latest_value:.2f}")
    print(f"  Absolute Change : {water_feat.absolute_change:+.2f}")
    print(f"  Rate of Change  : {water_feat.rate_of_change:+.4f} m/min")
    print(f"  Trend Direction : {water_feat.trend_direction.value}")

    assert water_feat.first_value == 2.0
    assert water_feat.latest_value == 2.8
    assert round(water_feat.absolute_change, 4) == 0.8
    assert water_feat.trend_direction == TrendDirection.RISING
    print("[PASS] Scenario 1 verified successfully.")

    # -------------------------------------------------------------
    # 2. Scenario 2: Rainfall [20, 18, 15, 12, 10] -> FALLING
    # -------------------------------------------------------------
    print("\n--- Scenario 2: Rainfall Trend ---")
    rain_vals = [20.0, 18.0, 15.0, 12.0, 10.0]
    rain_obs = [
        make_obs(ParameterType.RAINFALL, v, "mm/hr", i * 10)
        for i, v in enumerate(rain_vals)
    ]
    rain_feat = builder.build(rain_obs, None, "SITE_DEMO_4B", ParameterType.RAINFALL, t0, t_end)

    print(f"Values: {rain_vals}")
    print(f"  First Value     : {rain_feat.first_value:.2f}")
    print(f"  Latest Value    : {rain_feat.latest_value:.2f}")
    print(f"  Absolute Change : {rain_feat.absolute_change:+.2f}")
    print(f"  Rate of Change  : {rain_feat.rate_of_change:+.4f} mm/hr/min")
    print(f"  Trend Direction : {rain_feat.trend_direction.value}")

    assert rain_feat.first_value == 20.0
    assert rain_feat.latest_value == 10.0
    assert rain_feat.trend_direction == TrendDirection.FALLING
    print("[PASS] Scenario 2 verified successfully.")

    # -------------------------------------------------------------
    # 3. Scenario 3: Soil Moisture [40.0, 40.01, 39.99, 40.00, 40.005] -> STABLE
    # -------------------------------------------------------------
    print("\n--- Scenario 3: Soil Moisture Trend ---")
    soil_vals = [40.0, 40.01, 39.99, 40.00, 40.005]
    soil_obs = [
        make_obs(ParameterType.SOIL_MOISTURE, v, "%", i * 10)
        for i, v in enumerate(soil_vals)
    ]
    soil_feat = builder.build(soil_obs, None, "SITE_DEMO_4B", ParameterType.SOIL_MOISTURE, t0, t_end)

    print(f"Values: {soil_vals}")
    print(f"  First Value     : {soil_feat.first_value:.4f}")
    print(f"  Latest Value    : {soil_feat.latest_value:.4f}")
    print(f"  Absolute Change : {soil_feat.absolute_change:+.4f}")
    print(f"  Trend Direction : {soil_feat.trend_direction.value}")

    assert round(soil_feat.first_value, 4) == 40.0
    assert round(soil_feat.latest_value, 4) == 40.005
    assert soil_feat.trend_direction == TrendDirection.STABLE
    print("[PASS] Scenario 3 verified successfully.")

    # -------------------------------------------------------------
    # 4. Quality Filtering & Anomaly Assessment Integration
    # -------------------------------------------------------------
    print("\n--- Quality Gate & Anomaly Integration ---")
    anom_id = uuid4()
    mixed_rain_obs = [
        make_obs(ParameterType.RAINFALL, 10.0, "mm/hr", 0),
        make_obs(ParameterType.RAINFALL, 999.0, "mm/hr", 10, q_score=0.60),  # DEGRADED -> excluded
        make_obs(ParameterType.RAINFALL, 45.0, "mm/hr", 20, obs_id=anom_id), # VALID + ANOMALOUS
        make_obs(ParameterType.RAINFALL, 12.0, "INVALID_UNIT", 30),         # INVALID -> excluded
    ]
    mixed_assessments = [
        AnomalyAssessment(
            observation_id=anom_id,
            site_id="SITE_DEMO_4B",
            parameter=ParameterType.RAINFALL,
            status=AnomalyStatus.ANOMALOUS,
            value=45.0,
        )
    ]

    filtered_feat = builder.build(mixed_rain_obs, mixed_assessments, "SITE_DEMO_4B", ParameterType.RAINFALL, t0, t_end)
    print(f"  Total raw observations input : 4")
    print(f"  Valid sample count retained  : {filtered_feat.sample_count} (Expected: 2)")
    print(f"  Anomaly count                : {filtered_feat.anomaly_count} (Expected: 1)")
    print(f"  Anomaly ratio                : {filtered_feat.anomaly_ratio:.2f} (Expected: 0.50)")

    assert filtered_feat.sample_count == 2
    assert filtered_feat.anomaly_count == 1
    assert filtered_feat.anomaly_ratio == 0.50
    print("[PASS] Quality exclusion and anomaly integration verified.")

    # -------------------------------------------------------------
    # 5. Multi-Sensor EvidenceSnapshot (All 3 Sensors Available)
    # -------------------------------------------------------------
    print("\n--- Multi-Sensor EvidenceSnapshot (3 Sensors) ---")
    aggregator = EvidenceAggregator(feature_builder=builder)
    all_telemetry = water_obs + rain_obs + soil_obs

    snapshot_3 = aggregator.aggregate(all_telemetry, None, "SITE_DEMO_4B", t_end)
    print(f"  Available parameters: {[p.value for p in snapshot_3.available_parameters]}")
    print(f"  Missing parameters  : {[p.value for p in snapshot_3.missing_parameters]}")
    print(f"  Coverage ratio      : {snapshot_3.coverage_ratio:.4f}")

    assert snapshot_3.available_parameters == [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ]
    assert snapshot_3.missing_parameters == []
    assert snapshot_3.coverage_ratio == 1.0
    print("[PASS] Three-sensor evidence snapshot verified.")

    # -------------------------------------------------------------
    # 6. Multi-Sensor EvidenceSnapshot (Missing Soil Moisture Sensor)
    # -------------------------------------------------------------
    print("\n--- Multi-Sensor EvidenceSnapshot (Missing Soil Moisture) ---")
    partial_telemetry = water_obs + rain_obs  # soil moisture completely omitted

    snapshot_missing = aggregator.aggregate(partial_telemetry, None, "SITE_DEMO_4B", t_end)
    print(f"  Available parameters: {[p.value for p in snapshot_missing.available_parameters]}")
    print(f"  Missing parameters  : {[p.value for p in snapshot_missing.missing_parameters]}")
    print(f"  Coverage ratio      : {snapshot_missing.coverage_ratio:.4f}")

    assert snapshot_missing.available_parameters == [
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
    ]
    assert snapshot_missing.missing_parameters == [
        ParameterType.SOIL_MOISTURE,
    ]
    assert round(snapshot_missing.coverage_ratio, 4) == round(2.0 / 3.0, 4)
    print("[PASS] Missing sensor evidence snapshot verified.")

    # -------------------------------------------------------------
    # 7. AST Architectural Isolation Verification
    # -------------------------------------------------------------
    print("\n--- AST Architectural Import Verification ---")
    forbidden = ("sqlalchemy", "psycopg", "fastapi", "simulator", "httpx")
    files_to_check = [
        Path("engine/features/models.py"),
        Path("engine/features/temporal.py"),
        Path("engine/features/evidence.py"),
        Path("engine/features/__init__.py"),
    ]

    for fpath in files_to_check:
        tree = ast.parse(fpath.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    imports.append(n.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)

        violations = [imp for imp in imports if any(imp.startswith(prefix) for prefix in forbidden)]
        assert not violations, f"Forbidden imports in {fpath}: {violations}"
        print(f"  Checked {fpath}: CLEAN")

    print("\n" + "=" * 70)
    print("ALL PHASE 4B DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    run_demonstration()
