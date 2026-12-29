"""Comprehensive unit and integration tests for the baseline deviation and anomaly detection engine.

Verifies:
1. Pure statistical deviation (z-score) calculation.
2. Threshold-based classification (NORMAL vs ANOMALOUS) using prototype threshold z = 2.0.
3. Zero standard deviation edge cases.
4. Data quality integration (exclusion of DEGRADED and INVALID observations).
5. Baseline validation (site/parameter matching, non-finite statistics, empty baseline).
6. Batch detection matching by (site_id, parameter) independent of list order.
7. Determinism and reproducibility.
8. Canonical contract immutability and zero simulator leakage.
9. AST architectural isolation (zero database, framework, or simulator imports).
10. Prototype verification REST API endpoint (POST /api/v1/anomalies/evaluate).
"""

import ast
from datetime import datetime, timezone
import math
from pathlib import Path
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.detector import AnomalyDetector, DEFAULT_ANOMALY_Z_THRESHOLD
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.baseline.models import BaselineProfile


def make_test_observation(
    site_id: str = "SITE_TEST_01",
    parameter: ParameterType = ParameterType.RAINFALL,
    value: float = 10.0,
    unit: str = "mm/hr",
    quality_score: float = 1.0,
    reliability_score: float = 1.0,
    observation_id: UUID | None = None,
) -> Observation:
    """Helper to generate a canonical Observation."""
    return Observation(
        observation_id=observation_id or uuid4(),
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        site_id=site_id,
        source_id="source_test_01",
        sensor_id="sensor_test_01",
        parameter=parameter,
        value=value,
        unit=unit,
        quality_score=quality_score,
        reliability_score=reliability_score,
    )


def make_test_baseline(
    site_id: str = "SITE_TEST_01",
    parameter: ParameterType = ParameterType.RAINFALL,
    sample_count: int = 10,
    mean: float = 10.0,
    standard_deviation: float = 2.0,
    minimum: float = 5.0,
    maximum: float = 15.0,
    profile_id: UUID | None = None,
) -> BaselineProfile:
    """Helper to generate a BaselineProfile."""
    return BaselineProfile(
        profile_id=profile_id or uuid4(),
        site_id=site_id,
        parameter=parameter,
        sample_count=sample_count,
        mean=mean,
        standard_deviation=standard_deviation,
        minimum=minimum,
        maximum=maximum,
        start_time=datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
        end_time=datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
    )


# 1. Observation equal to baseline mean -> NORMAL
def test_1_observation_equal_to_baseline_mean_is_normal():
    detector = AnomalyDetector()
    obs = make_test_observation(value=10.0)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.NORMAL
    assert assessment.deviation == 0.0
    assert assessment.z_score == 0.0
    assert assessment.baseline_mean == 10.0
    assert assessment.baseline_standard_deviation == 2.0


# 2. Observation within threshold -> NORMAL
def test_2_observation_within_threshold_is_normal():
    detector = AnomalyDetector(anomaly_z_threshold=2.0)
    # value = 13.0, mean = 10.0, std = 2.0 -> deviation = +3.0, z = 1.5 < 2.0
    obs = make_test_observation(value=13.0)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.NORMAL
    assert assessment.deviation == 3.0
    assert assessment.z_score == 1.5


# 3. Observation beyond +2.0 z-score -> ANOMALOUS
def test_3_observation_beyond_positive_threshold_is_anomalous():
    detector = AnomalyDetector(anomaly_z_threshold=2.0)
    # value = 14.1, mean = 10.0, std = 2.0 -> deviation = +4.1, z = 2.05 >= 2.0
    obs = make_test_observation(value=14.1)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.ANOMALOUS
    assert round(assessment.deviation, 4) == 4.1
    assert round(assessment.z_score, 4) == 2.05


# 4. Observation beyond -2.0 z-score -> ANOMALOUS
def test_4_observation_beyond_negative_threshold_is_anomalous():
    detector = AnomalyDetector(anomaly_z_threshold=2.0)
    # value = 6.0, mean = 10.0, std = 2.0 -> deviation = -4.0, z = -2.0 -> abs(z) = 2.0 >= 2.0
    obs = make_test_observation(value=6.0)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.ANOMALOUS
    assert assessment.deviation == -4.0
    assert assessment.z_score == -2.0


# 5. Positive deviation calculation
def test_5_positive_deviation_calculation():
    detector = AnomalyDetector()
    obs = make_test_observation(value=15.0)
    base = make_test_baseline(mean=11.2, standard_deviation=2.5)

    assessment = detector.detect(obs, base)
    assert round(assessment.deviation, 4) == round(15.0 - 11.2, 4)
    assert assessment.deviation > 0


# 6. Negative deviation calculation
def test_6_negative_deviation_calculation():
    detector = AnomalyDetector()
    obs = make_test_observation(value=7.5)
    base = make_test_baseline(mean=12.0, standard_deviation=3.0)

    assessment = detector.detect(obs, base)
    assert round(assessment.deviation, 4) == round(7.5 - 12.0, 4)
    assert assessment.deviation < 0


# 7. Correct z-score calculation
def test_7_correct_z_score_calculation():
    detector = AnomalyDetector()
    obs = make_test_observation(value=25.0)
    base = make_test_baseline(mean=20.0, standard_deviation=4.0)

    assessment = detector.detect(obs, base)
    assert round(assessment.deviation, 4) == 5.0
    assert round(assessment.z_score, 4) == 1.25


# 8. Zero standard deviation with equal value -> NORMAL
def test_8_zero_standard_deviation_with_equal_value_is_normal():
    detector = AnomalyDetector()
    obs = make_test_observation(value=5.0)
    base = make_test_baseline(mean=5.0, standard_deviation=0.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.NORMAL
    assert assessment.z_score == 0.0
    assert assessment.deviation == 0.0
    assert any("zero" in r.lower() for r in assessment.reasons)


# 9. Zero standard deviation with different value -> ANOMALOUS
def test_9_zero_standard_deviation_with_different_value_is_anomalous():
    detector = AnomalyDetector()
    obs = make_test_observation(value=6.0)
    base = make_test_baseline(mean=5.0, standard_deviation=0.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.ANOMALOUS
    assert assessment.z_score is None
    assert assessment.deviation == 1.0
    assert any("zero" in r.lower() for r in assessment.reasons)


# 10. DEGRADED observation is not analytically classified as normal/anomalous
def test_10_degraded_observation_returns_insufficient_quality():
    detector = AnomalyDetector()
    # Quality score 0.70 < 0.80 -> DEGRADED
    obs = make_test_observation(value=10.0, quality_score=0.70)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.INSUFFICIENT_QUALITY
    assert assessment.status != AnomalyStatus.NORMAL
    assert assessment.status != AnomalyStatus.ANOMALOUS
    assert any("degraded" in r.lower() for r in assessment.reasons)


# 11. INVALID observation is not analytically classified as normal/anomalous
def test_11_invalid_observation_returns_insufficient_quality():
    detector = AnomalyDetector()
    # Unit mismatch -> INVALID
    obs = Observation.model_construct(
        observation_id=uuid4(),
        timestamp=datetime.now(timezone.utc),
        received_at=datetime.now(timezone.utc),
        site_id="SITE_TEST_01",
        source_id="source_test_01",
        sensor_id="sensor_test_01",
        parameter=ParameterType.RAINFALL,
        value=10.0,
        unit="INVALID_UNIT",
        quality_score=1.0,
        reliability_score=1.0,
        metadata={},
    )
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.INSUFFICIENT_QUALITY
    assert assessment.status != AnomalyStatus.NORMAL
    assert assessment.status != AnomalyStatus.ANOMALOUS
    assert any("quality" in r.lower() or "invalid" in r.lower() for r in assessment.reasons)


# 12. Site mismatch is rejected/handled explicitly
def test_12_site_mismatch_produces_insufficient_baseline():
    detector = AnomalyDetector()
    obs = make_test_observation(site_id="SITE_ALPHA")
    base = make_test_baseline(site_id="SITE_BETA")

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.INSUFFICIENT_BASELINE
    assert any("site mismatch" in r.lower() for r in assessment.reasons)


# 13. Parameter mismatch is rejected/handled explicitly
def test_13_parameter_mismatch_produces_insufficient_baseline():
    detector = AnomalyDetector()
    obs = make_test_observation(parameter=ParameterType.RAINFALL, unit="mm/hr")
    base = make_test_baseline(parameter=ParameterType.WATER_LEVEL)

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.INSUFFICIENT_BASELINE
    assert any("parameter mismatch" in r.lower() for r in assessment.reasons)


# 14. Empty/invalid baseline produces INSUFFICIENT_BASELINE
def test_14_empty_or_zero_sample_baseline_produces_insufficient_baseline():
    detector = AnomalyDetector()
    obs = make_test_observation()
    # sample_count = 0 constructed via model_construct
    base = BaselineProfile.model_construct(
        profile_id=uuid4(),
        site_id="SITE_TEST_01",
        parameter=ParameterType.RAINFALL,
        sample_count=0,
        mean=10.0,
        standard_deviation=2.0,
        minimum=5.0,
        maximum=15.0,
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )

    assessment = detector.detect(obs, base)
    assert assessment.status == AnomalyStatus.INSUFFICIENT_BASELINE
    assert any("sample count" in r.lower() for r in assessment.reasons)

    # Also test None baseline
    assessment_none = detector.detect(obs, None)
    assert assessment_none.status == AnomalyStatus.INSUFFICIENT_BASELINE


# 15. Non-finite baseline values are rejected/handled
def test_15_non_finite_baseline_values_produce_insufficient_baseline():
    detector = AnomalyDetector()
    obs = make_test_observation()

    base_nan_mean = BaselineProfile.model_construct(
        profile_id=uuid4(),
        site_id="SITE_TEST_01",
        parameter=ParameterType.RAINFALL,
        sample_count=10,
        mean=float("nan"),
        standard_deviation=2.0,
        minimum=5.0,
        maximum=15.0,
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    assessment = detector.detect(obs, base_nan_mean)
    assert assessment.status == AnomalyStatus.INSUFFICIENT_BASELINE
    assert any("non-finite" in r.lower() for r in assessment.reasons)

    base_inf_std = BaselineProfile.model_construct(
        profile_id=uuid4(),
        site_id="SITE_TEST_01",
        parameter=ParameterType.RAINFALL,
        sample_count=10,
        mean=10.0,
        standard_deviation=float("inf"),
        minimum=5.0,
        maximum=15.0,
        start_time=datetime.now(timezone.utc),
        end_time=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
    )
    assessment2 = detector.detect(obs, base_inf_std)
    assert assessment2.status == AnomalyStatus.INSUFFICIENT_BASELINE


# 16. Batch detection correctly matches baselines by site_id + parameter
def test_16_batch_detection_matches_by_site_and_parameter():
    detector = AnomalyDetector()
    obs_rain = make_test_observation(parameter=ParameterType.RAINFALL, value=10.0, unit="mm/hr")
    obs_water = make_test_observation(parameter=ParameterType.WATER_LEVEL, value=2.5, unit="m")
    obs_soil = make_test_observation(parameter=ParameterType.SOIL_MOISTURE, value=45.0, unit="%")

    base_rain = make_test_baseline(parameter=ParameterType.RAINFALL, mean=10.0, standard_deviation=2.0)
    base_water = make_test_baseline(parameter=ParameterType.WATER_LEVEL, mean=2.5, standard_deviation=0.5)
    base_soil = make_test_baseline(parameter=ParameterType.SOIL_MOISTURE, mean=45.0, standard_deviation=5.0)

    assessments = detector.detect_batch(
        [obs_rain, obs_water, obs_soil],
        [base_rain, base_water, base_soil],
    )

    assert len(assessments) == 3
    assert assessments[0].parameter == ParameterType.RAINFALL
    assert assessments[0].status == AnomalyStatus.NORMAL
    assert assessments[1].parameter == ParameterType.WATER_LEVEL
    assert assessments[1].status == AnomalyStatus.NORMAL
    assert assessments[2].parameter == ParameterType.SOIL_MOISTURE
    assert assessments[2].status == AnomalyStatus.NORMAL


# 17. Batch order does not affect matching
def test_17_batch_order_independence():
    detector = AnomalyDetector()
    obs_rain = make_test_observation(parameter=ParameterType.RAINFALL, value=16.0, unit="mm/hr")  # z = (16-10)/2 = 3.0 -> ANOMALOUS
    obs_water = make_test_observation(parameter=ParameterType.WATER_LEVEL, value=2.5, unit="m")  # z = (2.5-2.5)/0.5 = 0.0 -> NORMAL
    obs_soil = make_test_observation(parameter=ParameterType.SOIL_MOISTURE, value=45.0, unit="%") # z = (45-45)/5 = 0.0 -> NORMAL

    base_rain = make_test_baseline(parameter=ParameterType.RAINFALL, mean=10.0, standard_deviation=2.0)
    base_water = make_test_baseline(parameter=ParameterType.WATER_LEVEL, mean=2.5, standard_deviation=0.5)
    base_soil = make_test_baseline(parameter=ParameterType.SOIL_MOISTURE, mean=45.0, standard_deviation=5.0)

    # Baselines provided in reversed/different order: [soil, water, rain]
    assessments = detector.detect_batch(
        [obs_rain, obs_water, obs_soil],
        [base_soil, base_water, base_rain],
    )

    assert len(assessments) == 3
    assert assessments[0].parameter == ParameterType.RAINFALL
    assert assessments[0].status == AnomalyStatus.ANOMALOUS
    assert assessments[0].z_score == 3.0

    assert assessments[1].parameter == ParameterType.WATER_LEVEL
    assert assessments[1].status == AnomalyStatus.NORMAL

    assert assessments[2].parameter == ParameterType.SOIL_MOISTURE
    assert assessments[2].status == AnomalyStatus.NORMAL


# 18. Same observation + same baseline produces deterministic result
def test_18_determinism_and_reproducibility():
    detector = AnomalyDetector()
    obs = make_test_observation(value=14.5)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    res1 = detector.detect(obs, base)
    res2 = detector.detect(obs, base)

    assert res1.status == res2.status
    assert res1.deviation == res2.deviation
    assert res1.z_score == res2.z_score
    assert res1.baseline_mean == res2.baseline_mean
    assert res1.baseline_standard_deviation == res2.baseline_standard_deviation


# 19. Different observations produce expected different z-scores
def test_19_different_observations_produce_different_z_scores():
    detector = AnomalyDetector()
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    obs1 = make_test_observation(value=12.0)  # z = 1.0
    obs2 = make_test_observation(value=14.0)  # z = 2.0
    obs3 = make_test_observation(value=16.0)  # z = 3.0

    res1 = detector.detect(obs1, base)
    res2 = detector.detect(obs2, base)
    res3 = detector.detect(obs3, base)

    assert res1.z_score == 1.0
    assert res2.z_score == 2.0
    assert res3.z_score == 3.0
    assert res1.status == AnomalyStatus.NORMAL
    assert res2.status == AnomalyStatus.ANOMALOUS
    assert res3.status == AnomalyStatus.ANOMALOUS


# 20. No simulator-specific fields are introduced
def test_20_no_simulator_fields_in_anomaly_assessment():
    detector = AnomalyDetector()
    obs = make_test_observation()
    base = make_test_baseline()

    assessment = detector.detect(obs, base)
    model_keys = assessment.model_dump().keys()

    simulator_specific_fields = {
        "scenario", "step", "seed", "clock", "tick", "virtual",
        "flood_probability", "hazard_state", "risk_index", "action_window",
    }
    for field in simulator_specific_fields:
        assert field not in model_keys, f"Found leaked field '{field}' in AnomalyAssessment"


# 21. Canonical Observation model remains unchanged
def test_21_canonical_observation_contract_unchanged():
    obs = make_test_observation()
    expected_fields = {
        "observation_id", "timestamp", "received_at", "site_id", "source_id",
        "sensor_id", "parameter", "value", "unit", "quality_score",
        "reliability_score", "latitude", "longitude", "metadata",
    }
    assert set(obs.model_fields.keys()) == expected_fields


# 22. AST isolation: engine/anomaly/detector.py contains zero forbidden imports
def test_22_detector_ast_isolation():
    detector_path = Path("engine/anomaly/detector.py")
    assert detector_path.exists(), "engine/anomaly/detector.py must exist"

    tree = ast.parse(detector_path.read_text(encoding="utf-8"))
    imported_modules: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                imported_modules.append(name.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.append(node.module)

    forbidden_prefixes = ("sqlalchemy", "psycopg", "fastapi", "simulator", "httpx")
    for imp in imported_modules:
        for forbidden in forbidden_prefixes:
            assert not imp.startswith(forbidden), (
                f"engine/anomaly/detector.py imports forbidden module '{imp}'"
            )


# 23. REST API endpoint test: POST /api/v1/anomalies/evaluate
def test_23_api_evaluate_anomaly_success():
    client = TestClient(app)
    obs = make_test_observation(value=13.0)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    payload = {
        "observation": obs.model_dump(mode="json"),
        "baseline": base.model_dump(mode="json"),
    }

    response = client.post("/api/v1/anomalies/evaluate", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "NORMAL"
    assert data["deviation"] == 3.0
    assert data["z_score"] == 1.5
    assert data["baseline_mean"] == 10.0
    assert data["baseline_standard_deviation"] == 2.0


def test_24_api_evaluate_anomaly_anomalous_response():
    client = TestClient(app)
    obs = make_test_observation(value=14.5)
    base = make_test_baseline(mean=10.0, standard_deviation=2.0)

    payload = {
        "observation": obs.model_dump(mode="json"),
        "baseline": base.model_dump(mode="json"),
    }

    response = client.post("/api/v1/anomalies/evaluate", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ANOMALOUS"
    assert round(data["deviation"], 4) == 4.5
    assert round(data["z_score"], 4) == 2.25
