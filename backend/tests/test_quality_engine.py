"""Unit tests for PRE-SHIELD Phase 4A.1 Data Quality Engine."""

from datetime import datetime, timezone
import math
from uuid import uuid4
import pytest
from backend.app.models.observation import Observation, ParameterType
from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityStatus


def make_observation(
    parameter: ParameterType = ParameterType.RAINFALL,
    value: float = 2.5,
    unit: str = "mm/hr",
    quality_score: float = 0.95,
    reliability_score: float = 0.92,
    site_id: str = "SITE-001",
    sensor_id: str | None = "RAIN-001",
    latitude: float | None = 12.9716,
    longitude: float | None = 77.5946,
    timestamp: datetime | None = None,
) -> Observation:
    """Helper to construct a canonical Observation."""
    return Observation(
        observation_id=uuid4(),
        timestamp=timestamp or datetime(2026, 9, 1, 12, 0, 0, tzinfo=timezone.utc),
        received_at=datetime(2026, 9, 1, 12, 0, 1, tzinfo=timezone.utc),
        site_id=site_id,
        source_id="TEST",
        sensor_id=sensor_id,
        parameter=parameter,
        value=value,
        unit=unit,
        quality_score=quality_score,
        reliability_score=reliability_score,
        latitude=latitude,
        longitude=longitude,
        metadata={"source": "unit_test"},
    )


def test_1_valid_observation_classified_as_valid() -> None:
    """1. Verify standard observation with scores >= 0.8 is classified as VALID."""
    obs = make_observation(quality_score=0.95, reliability_score=0.90)
    assessment = QualityEvaluator.evaluate(obs)

    assert assessment.status == QualityStatus.VALID
    assert assessment.observation_id == obs.observation_id
    assert len(assessment.reasons) == 0


def test_2_low_quality_score_classified_as_degraded() -> None:
    """2. Verify structurally valid observation with quality_score < 0.8 is DEGRADED."""
    obs = make_observation(quality_score=0.75, reliability_score=0.95)
    assessment = QualityEvaluator.evaluate(obs)

    assert assessment.status == QualityStatus.DEGRADED
    assert any("quality_score" in r for r in assessment.reasons)


def test_3_low_reliability_score_classified_as_degraded() -> None:
    """3. Verify structurally valid observation with reliability_score < 0.8 is DEGRADED."""
    obs = make_observation(quality_score=0.95, reliability_score=0.70)
    assessment = QualityEvaluator.evaluate(obs)

    assert assessment.status == QualityStatus.DEGRADED
    assert any("reliability_score" in r for r in assessment.reasons)


def test_4_invalid_numeric_value_classified_as_invalid() -> None:
    """4. Verify non-finite values (NaN, Inf) trigger INVALID status."""
    # Since Pydantic model rejects NaN at instantiation, test through constructor bypass or object mutation
    obs = make_observation()
    # Test with simulated non-finite float
    object.__setattr__(obs, "value", float("nan"))
    assessment = QualityEvaluator.evaluate(obs)
    assert assessment.status == QualityStatus.INVALID
    assert any("non-finite" in r for r in assessment.reasons)

    object.__setattr__(obs, "value", float("inf"))
    assessment_inf = QualityEvaluator.evaluate(obs)
    assert assessment_inf.status == QualityStatus.INVALID

    object.__setattr__(obs, "value", float("-inf"))
    assessment_neginf = QualityEvaluator.evaluate(obs)
    assert assessment_neginf.status == QualityStatus.INVALID


def test_5_invalid_parameter_classified_as_invalid() -> None:
    """5. Verify unsupported parameter triggers INVALID status."""
    obs = make_observation()
    # Bypass enum to test evaluation logic resilience
    object.__setattr__(obs, "parameter", "temperature")
    assessment = QualityEvaluator.evaluate(obs)

    assert assessment.status == QualityStatus.INVALID
    assert any("Unsupported parameter" in r for r in assessment.reasons)


def test_6_parameter_unit_mismatch_classified_as_invalid() -> None:
    """6. Verify parameter and unit mismatch triggers INVALID status."""
    # Rainfall with water_level unit
    obs = make_observation(parameter=ParameterType.RAINFALL, unit="m")
    assessment = QualityEvaluator.evaluate(obs)

    assert assessment.status == QualityStatus.INVALID
    assert any("Unit mismatch" in r for r in assessment.reasons)

    # Water level with percent unit
    obs_water = make_observation(parameter=ParameterType.WATER_LEVEL, unit="%")
    assessment_water = QualityEvaluator.evaluate(obs_water)
    assert assessment_water.status == QualityStatus.INVALID

    # Soil moisture with mm/hr unit
    obs_soil = make_observation(parameter=ParameterType.SOIL_MOISTURE, unit="mm/hr")
    assessment_soil = QualityEvaluator.evaluate(obs_soil)
    assert assessment_soil.status == QualityStatus.INVALID


def test_7_8_9_valid_units_for_all_supported_parameters() -> None:
    """7, 8, 9. Verify expected units for rainfall, water_level, and soil_moisture are VALID."""
    rain_obs = make_observation(parameter=ParameterType.RAINFALL, unit="mm/hr", value=12.4)
    water_obs = make_observation(parameter=ParameterType.WATER_LEVEL, unit="m", value=2.15)
    soil_obs = make_observation(parameter=ParameterType.SOIL_MOISTURE, unit="%", value=45.0)

    assert QualityEvaluator.evaluate(rain_obs).status == QualityStatus.VALID
    assert QualityEvaluator.evaluate(water_obs).status == QualityStatus.VALID
    assert QualityEvaluator.evaluate(soil_obs).status == QualityStatus.VALID


def test_10_optional_sensor_id_none_is_valid() -> None:
    """10. Verify sensor_id=None (e.g. for virtual or aggregate station) is accepted as VALID."""
    obs = make_observation(sensor_id=None)
    assert obs.sensor_id is None
    assessment = QualityEvaluator.evaluate(obs)
    assert assessment.status == QualityStatus.VALID


def test_11_out_of_bounds_coordinates_classified_as_invalid() -> None:
    """11. Verify out-of-bounds geographic coordinates trigger INVALID status."""
    obs_lat = make_observation()
    object.__setattr__(obs_lat, "latitude", 95.0)
    assert QualityEvaluator.evaluate(obs_lat).status == QualityStatus.INVALID

    obs_lon = make_observation()
    object.__setattr__(obs_lon, "longitude", -190.0)
    assert QualityEvaluator.evaluate(obs_lon).status == QualityStatus.INVALID


def test_12_out_of_bounds_scores_classified_as_invalid() -> None:
    """12. Verify quality or reliability scores outside [0.0, 1.0] are INVALID."""
    obs_q = make_observation()
    object.__setattr__(obs_q, "quality_score", 1.5)
    assert QualityEvaluator.evaluate(obs_q).status == QualityStatus.INVALID

    obs_r = make_observation()
    object.__setattr__(obs_r, "reliability_score", -0.1)
    assert QualityEvaluator.evaluate(obs_r).status == QualityStatus.INVALID


def test_13_batch_evaluation_and_filtering() -> None:
    """13. Verify batch evaluation and filter_valid helper."""
    obs_valid_1 = make_observation(value=1.0, quality_score=0.90, reliability_score=0.90)
    obs_valid_2 = make_observation(value=2.0, quality_score=0.85, reliability_score=0.85)
    obs_degraded = make_observation(value=3.0, quality_score=0.50, reliability_score=0.90)
    obs_invalid = make_observation(value=4.0, unit="invalid_unit")

    batch = [obs_valid_1, obs_valid_2, obs_degraded, obs_invalid]
    assessments = QualityEvaluator.evaluate_batch(batch)

    assert len(assessments) == 4
    assert assessments[0].status == QualityStatus.VALID
    assert assessments[1].status == QualityStatus.VALID
    assert assessments[2].status == QualityStatus.DEGRADED
    assert assessments[3].status == QualityStatus.INVALID

    filtered = QualityEvaluator.filter_valid(batch)
    assert len(filtered) == 2
    assert filtered[0].observation_id == obs_valid_1.observation_id
    assert filtered[1].observation_id == obs_valid_2.observation_id


def test_14_quality_engine_isolation_rule() -> None:
    """14. Verify quality engine modules never import database or simulator modules."""
    import ast
    import glob

    quality_files = glob.glob("engine/quality/**/*.py", recursive=True)
    assert len(quality_files) >= 3

    forbidden = {
        "sqlalchemy",
        "psycopg",
        "psycopg2",
        "backend.app.database",
        "backend.app.services.observation_repository",
        "simulator",
    }

    for file_path in quality_files:
        with open(file_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=file_path)

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for fb in forbidden:
                        assert fb not in alias.name, f"Forbidden import '{alias.name}' in {file_path}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    for fb in forbidden:
                        assert fb not in node.module, f"Forbidden import from '{node.module}' in {file_path}"
