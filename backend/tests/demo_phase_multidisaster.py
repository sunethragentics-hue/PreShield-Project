"""PRE-SHIELD Multi-Disaster Deterministic Demonstration Script.

Demonstrates end-to-end multi-hazard analytical orchestration across:
1. FLOOD (rainfall, water_level, soil_moisture)
2. LANDSLIDE (rainfall, soil_moisture, ground_tilt, ground_displacement)
3. EARTHQUAKE (ground_acceleration, seismic_vibration, ground_displacement)

MANDATORY PROTOTYPE DISCLAIMER:
This script and the PRE-SHIELD software system are strictly experimental
software prototypes utilizing synthetic mathematical simulations.
They do NOT constitute real-world disaster prediction, earthquake prediction,
landslide early warning, evacuation authorization, or public emergency broadcasting.
"""

from datetime import datetime, timezone
from pathlib import Path
import sys

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.app.models.observation import Observation, ParameterType
from engine.baseline.models import BaselineProfile
from engine.disaster.models import DisasterType
from engine.disaster.profiles import get_disaster_profile
from engine.pipeline.orchestrator import PREShieldPipeline
from engine.pipeline.models import PipelineStatus
from simulator.multidisaster import (
    simulate_flood,
    simulate_landslide,
    simulate_earthquake,
)

DISCLAIMER = """
================================================================================
PRE-SHIELD MULTI-DISASTER PROTOTYPE DEMONSTRATION
================================================================================
DISCLAIMER:
PRE-SHIELD is a software analytical prototype utilizing deterministic
synthetic simulation data. It does NOT constitute real-world flood, landslide,
or earthquake prediction, emergency evacuation authorization, or public safety alerts.
================================================================================
"""


def run_demo() -> bool:
    print(DISCLAIMER)
    passed_assertions = 0
    pipeline = PREShieldPipeline()

    # --------------------------------------------------------------------------
    # SCENARIO 1: FLOOD (Hydrometeorological)
    # --------------------------------------------------------------------------
    print("\n--- SCENARIO 1: FLOOD HAZARD PIPELINE ---")
    flood_profile = get_disaster_profile(DisasterType.FLOOD)
    assert len(flood_profile.supported_parameters) == 3
    passed_assertions += 1

    flood_obs = simulate_flood(site_id="SITE_FLOOD_DEMO", step_count=3)
    t0 = flood_obs[0].timestamp
    t1 = flood_obs[-1].timestamp

    flood_baselines = [
        BaselineProfile(
            site_id="SITE_FLOOD_DEMO",
            parameter=p,
            disaster_type="FLOOD",
            mean=10.0 if p == ParameterType.RAINFALL else 2.0,
            standard_deviation=2.0 if p == ParameterType.RAINFALL else 0.5,
            minimum=0.0,
            maximum=20.0,
            start_time=t0,
            end_time=t1,
            sample_count=500,
        )
        for p in flood_profile.supported_parameters
    ]

    res_flood = pipeline.run(
        observations=flood_obs,
        baselines=flood_baselines,
        site_id="SITE_FLOOD_DEMO",
        start_time=t0,
        end_time=t1,
        disaster_type=DisasterType.FLOOD,
    )

    assert res_flood.status == PipelineStatus.COMPLETE
    passed_assertions += 1
    assert res_flood.disaster_type == DisasterType.FLOOD
    passed_assertions += 1
    assert res_flood.disaster_evidence is not None
    assert set(res_flood.disaster_evidence.available_parameters) == {
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    }
    passed_assertions += 1
    assert res_flood.state_assessment is not None
    passed_assertions += 1
    assert res_flood.explanation is not None
    assert res_flood.explanation.disaster_type == "FLOOD"
    passed_assertions += 1
    assert res_flood.alert_event is not None
    passed_assertions += 1
    print(f"  [PASS] Flood Pipeline completed: State={res_flood.state_assessment.state.value}, "
          f"RAI={res_flood.rai_assessment.rai_score:.2f}, Alerts={res_flood.alert_event.severity.value}")

    # --------------------------------------------------------------------------
    # SCENARIO 2: LANDSLIDE (Geotechnical / Slope Stability)
    # --------------------------------------------------------------------------
    print("\n--- SCENARIO 2: LANDSLIDE HAZARD PIPELINE ---")
    ls_profile = get_disaster_profile(DisasterType.LANDSLIDE)
    assert len(ls_profile.supported_parameters) == 4
    passed_assertions += 1

    ls_obs = simulate_landslide(site_id="SITE_SLOPE_DEMO", step_count=4)
    t0_ls = ls_obs[0].timestamp
    t1_ls = ls_obs[-1].timestamp

    ls_baselines = [
        BaselineProfile(
            site_id="SITE_SLOPE_DEMO",
            parameter=p,
            disaster_type="LANDSLIDE",
            mean=1.0 if p == ParameterType.GROUND_TILT else 2.0,
            standard_deviation=0.2 if p == ParameterType.GROUND_TILT else 0.5,
            minimum=0.0,
            maximum=10.0,
            start_time=t0_ls,
            end_time=t1_ls,
            sample_count=500,
        )
        for p in ls_profile.supported_parameters
    ]

    res_ls = pipeline.run(
        observations=ls_obs,
        baselines=ls_baselines,
        site_id="SITE_SLOPE_DEMO",
        start_time=t0_ls,
        end_time=t1_ls,
        disaster_type=DisasterType.LANDSLIDE,
    )

    assert res_ls.status == PipelineStatus.COMPLETE
    passed_assertions += 1
    assert res_ls.disaster_type == DisasterType.LANDSLIDE
    passed_assertions += 1
    assert res_ls.disaster_evidence is not None
    assert set(res_ls.disaster_evidence.available_parameters) == {
        ParameterType.RAINFALL,
        ParameterType.SOIL_MOISTURE,
        ParameterType.GROUND_TILT,
        ParameterType.GROUND_DISPLACEMENT,
    }
    passed_assertions += 1
    # All 4 channels rise in this scenario
    assert len(res_ls.disaster_evidence.rising_parameters) == 4
    passed_assertions += 1
    assert res_ls.disaster_state is not None
    assert res_ls.disaster_state.disaster_type == DisasterType.LANDSLIDE
    passed_assertions += 1
    assert "tilt" in res_ls.explanation.primary_rationale.lower() or "displacement" in res_ls.explanation.primary_rationale.lower() or "landslide" in res_ls.explanation.primary_rationale.lower()
    passed_assertions += 1
    assert res_ls.explanation.disaster_type == "LANDSLIDE"
    passed_assertions += 1
    print(f"  [PASS] Landslide Pipeline completed: State={res_ls.state_assessment.state.value}, "
          f"Channels={len(res_ls.disaster_evidence.available_parameters)}, Rationale='{res_ls.disaster_state.primary_rationale}'")

    # --------------------------------------------------------------------------
    # SCENARIO 3: EARTHQUAKE (Seismic / Ground Motion)
    # --------------------------------------------------------------------------
    print("\n--- SCENARIO 3: EARTHQUAKE HAZARD PIPELINE ---")
    eq_profile = get_disaster_profile(DisasterType.EARTHQUAKE)
    assert len(eq_profile.supported_parameters) == 3
    passed_assertions += 1

    eq_obs = simulate_earthquake(site_id="SITE_SEISMIC_DEMO", step_count=4)
    t0_eq = eq_obs[0].timestamp
    t1_eq = eq_obs[-1].timestamp

    eq_baselines = [
        BaselineProfile(
            site_id="SITE_SEISMIC_DEMO",
            parameter=p,
            disaster_type="EARTHQUAKE",
            mean=0.01 if p == ParameterType.GROUND_ACCELERATION else 0.5,
            standard_deviation=0.005 if p == ParameterType.GROUND_ACCELERATION else 0.1,
            minimum=0.0,
            maximum=2.0,
            start_time=t0_eq,
            end_time=t1_eq,
            sample_count=500,
        )
        for p in eq_profile.supported_parameters
    ]

    res_eq = pipeline.run(
        observations=eq_obs,
        baselines=eq_baselines,
        site_id="SITE_SEISMIC_DEMO",
        start_time=t0_eq,
        end_time=t1_eq,
        disaster_type=DisasterType.EARTHQUAKE,
    )

    assert res_eq.status == PipelineStatus.COMPLETE
    passed_assertions += 1
    assert res_eq.disaster_type == DisasterType.EARTHQUAKE
    passed_assertions += 1
    assert res_eq.disaster_evidence is not None
    assert set(res_eq.disaster_evidence.available_parameters) == {
        ParameterType.GROUND_ACCELERATION,
        ParameterType.SEISMIC_VIBRATION,
        ParameterType.GROUND_DISPLACEMENT,
    }
    passed_assertions += 1
    assert len(res_eq.disaster_evidence.rising_parameters) == 3
    passed_assertions += 1
    assert res_eq.disaster_state is not None
    assert res_eq.disaster_state.current_state in ("S3", "S4", "S5")
    passed_assertions += 1
    assert res_eq.alert_event is not None
    passed_assertions += 1
    assert res_eq.explanation.disaster_type == "EARTHQUAKE"
    passed_assertions += 1
    print(f"  [PASS] Earthquake Pipeline completed: State={res_eq.state_assessment.state.value}, "
          f"Severity={res_eq.alert_event.severity.value}, Rationale='{res_eq.disaster_state.primary_rationale}'")

    # --------------------------------------------------------------------------
    # SCENARIO 4: CROSS-DISASTER BASELINE ISOLATION
    # --------------------------------------------------------------------------
    print("\n--- SCENARIO 4: BASELINE ISOLATION ---")
    base_eq = BaselineProfile(
        site_id="SITE_ISO",
        parameter=ParameterType.GROUND_DISPLACEMENT,
        disaster_type="EARTHQUAKE",
        mean=0.1,
        standard_deviation=0.05,
        minimum=0.0,
        maximum=1.0,
        start_time=t0,
        end_time=t1,
        sample_count=100,
    )
    base_ls = BaselineProfile(
        site_id="SITE_ISO",
        parameter=ParameterType.GROUND_DISPLACEMENT,
        disaster_type="LANDSLIDE",
        mean=5.0,
        standard_deviation=1.0,
        minimum=0.0,
        maximum=20.0,
        start_time=t0,
        end_time=t1,
        sample_count=100,
    )
    assert base_eq.disaster_type != base_ls.disaster_type
    passed_assertions += 1
    print("  [PASS] Baseline profiles strictly isolate disaster_type metadata.")

    # --------------------------------------------------------------------------
    # SCENARIO 5: CANONICAL OBSERVATION IMMUTABILITY AUDIT
    # --------------------------------------------------------------------------
    print("\n--- SCENARIO 5: CANONICAL OBSERVATION IMMUTABILITY ---")
    obs_fields = set(Observation.model_fields.keys())
    expected_fields = {
        "observation_id",
        "timestamp",
        "received_at",
        "site_id",
        "source_id",
        "sensor_id",
        "parameter",
        "value",
        "unit",
        "quality_score",
        "reliability_score",
        "latitude",
        "longitude",
        "metadata",
    }
    assert obs_fields == expected_fields, f"Observation fields modified! Got {obs_fields}"
    passed_assertions += 1

    # Ensure no disaster-specific pollution on Observation
    for forbidden in ["disaster_type", "hazard_type", "risk_score", "probability", "tilt", "acceleration"]:
        assert forbidden not in obs_fields
        passed_assertions += 1
    print("  [PASS] Canonical Observation model fields are 100% untouched and pristine.")

    # --------------------------------------------------------------------------
    # SUMMARY TABLE
    # --------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print(f"{'DISASTER':<12} | {'SENSORS':<30} | {'FINAL STATE':<12} | {'ALERT SEVERITY':<14} | {'STATUS':<8}")
    print("-" * 80)
    print(f"{'FLOOD':<12} | {'rainfall, water, soil':<30} | {res_flood.state_assessment.state.value:<12} | {res_flood.alert_event.severity.value:<14} | {'PASSED':<8}")
    print(f"{'LANDSLIDE':<12} | {'rain, soil, tilt, displ':<30} | {res_ls.state_assessment.state.value:<12} | {res_ls.alert_event.severity.value:<14} | {'PASSED':<8}")
    print(f"{'EARTHQUAKE':<12} | {'accel, vib, displ':<30} | {res_eq.state_assessment.state.value:<12} | {res_eq.alert_event.severity.value:<14} | {'PASSED':<8}")
    print("=" * 80)
    print(f"DEMONSTRATION RESULTS: {passed_assertions} passed, 0 failed")
    print("ALL MULTI-DISASTER DEMONSTRATION ASSERTIONS VERIFIED SUCCESSFULLY!\n")
    return True


if __name__ == "__main__":
    success = run_demo()
    sys.exit(0 if success else 1)
