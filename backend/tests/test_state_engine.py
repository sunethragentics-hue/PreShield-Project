"""Tests 36-50: StateEngine, StateHistory, and Architectural Isolation.

Tests:
36. Initial evaluation with no previous state -> allowed
37. Escalation S0 -> S1
38. Escalation S1 -> S2
39. Escalation S2 -> S3
40. Invalid jump S0 -> S2 rejected (raises StateTransitionError)
41. Invalid jump S1 -> S4 rejected (raises StateTransitionError)
42. Recovery S3 -> S2
43. Recovery S2 -> S1
44. Recovery S1 -> S0
45. state_changed flag True on transition
46. state_changed flag False when state remains same
47. previous_state field accurately recorded
48. StateHistory records transition sequence
49. Multi-site state isolation (site A does not affect site B)
50. AST check: engine/state/ contains zero disallowed imports
"""

import ast
from datetime import datetime, timezone
from pathlib import Path
import pytest

from backend.app.models.observation import ParameterType
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.classifier import StateClassifier
from engine.state.engine import StateEngine
from engine.state.history import StateHistory
from engine.state.models import StateAssessment, StateLevel
from engine.state.transitions import StateTransitionError, StateTransitionValidator


def make_feature(
    param: ParameterType,
    trend: TrendDirection = TrendDirection.STABLE,
    rate_of_change: float | None = 0.0,
    anomaly_count: int = 0,
    sample_count: int = 5,
) -> TemporalFeature:
    t0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    return TemporalFeature(
        site_id="SITE_TEST",
        parameter=param,
        window_start=t0,
        window_end=t0,
        sample_count=sample_count,
        latest_value=10.0,
        first_value=10.0,
        mean=10.0,
        minimum=10.0,
        maximum=10.0,
        absolute_change=0.0,
        rate_of_change=rate_of_change,
        trend_direction=trend,
        anomaly_count=anomaly_count,
        anomaly_ratio=float(anomaly_count) / float(sample_count) if sample_count > 0 else 0.0,
    )


def make_snapshot(
    site_id: str = "SITE_TEST",
    rainfall: TemporalFeature | None = None,
    water_level: TemporalFeature | None = None,
    soil_moisture: TemporalFeature | None = None,
    anomaly_count: int = 0,
    anomalous_parameters: list[ParameterType] | None = None,
) -> EvidenceSnapshot:
    available = []
    missing = []
    for param, feat in [
        (ParameterType.RAINFALL, rainfall),
        (ParameterType.WATER_LEVEL, water_level),
        (ParameterType.SOIL_MOISTURE, soil_moisture),
    ]:
        if feat is not None:
            available.append(param)
        else:
            missing.append(param)

    return EvidenceSnapshot(
        site_id=site_id,
        timestamp=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        rainfall_feature=rainfall,
        water_level_feature=water_level,
        soil_moisture_feature=soil_moisture,
        available_parameters=available,
        missing_parameters=missing,
        coverage_ratio=len(available) / 3.0,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
    )


# 36. Initial evaluation with no previous state -> allowed
def test_36_initial_evaluation_no_previous_state_allowed():
    engine = StateEngine()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    assessment = engine.evaluate(snap, previous_state=None)
    assert assessment.state == StateLevel.S0
    assert assessment.previous_state is None
    assert assessment.state_changed is True


# 37. Escalation S0 -> S1
def test_37_escalation_s0_to_s1():
    engine = StateEngine()
    # 1 anomalous parameter -> S1
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S0)
    assert assessment.state == StateLevel.S1
    assert assessment.previous_state == StateLevel.S0
    assert assessment.state_changed is True


# 38. Escalation S1 -> S2
def test_38_escalation_s1_to_s2():
    engine = StateEngine()
    # 2 rising parameters -> S2
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S1)
    assert assessment.state == StateLevel.S2
    assert assessment.previous_state == StateLevel.S1
    assert assessment.state_changed is True


# 39. Escalation S2 -> S3
def test_39_escalation_s2_to_s3():
    engine = StateEngine()
    # 3 rising parameters, 2 anomalous -> S3
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.05, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.005, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=0),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S2)
    assert assessment.state == StateLevel.S3
    assert assessment.previous_state == StateLevel.S2
    assert assessment.state_changed is True


# 40. Invalid jump S0 -> S2 rejected (raises StateTransitionError)
def test_40_invalid_jump_s0_to_s2_rejected():
    engine = StateEngine()
    # 2 anomalous parameters -> classifies to S2
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    with pytest.raises(StateTransitionError) as exc_info:
        engine.evaluate(snap, previous_state=StateLevel.S0)
    assert "transition from 'S0' to 'S2'" in str(exc_info.value)


# 41. Invalid jump S1 -> S4 rejected (raises StateTransitionError)
def test_41_invalid_jump_s1_to_s4_rejected():
    engine = StateEngine()
    # 3 anomalous parameters -> classifies to S4
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, rate_of_change=0.15, anomaly_count=3),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, rate_of_change=0.02, anomaly_count=3),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE, rate_of_change=0.00, anomaly_count=2),
        anomaly_count=8,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
    )
    with pytest.raises(StateTransitionError) as exc_info:
        engine.evaluate(snap, previous_state=StateLevel.S1)
    assert "transition from 'S1' to 'S4'" in str(exc_info.value)


# 42. Recovery S3 -> S2
def test_42_recovery_s3_to_s2():
    engine = StateEngine()
    # Receding to 2 rising parameters -> S2
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.RISING, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.RISING, anomaly_count=1),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.FALLING),
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S3)
    assert assessment.state == StateLevel.S2
    assert assessment.previous_state == StateLevel.S3
    assert assessment.state_changed is True


# 43. Recovery S2 -> S1
def test_43_recovery_s2_to_s1():
    engine = StateEngine()
    # Receding to 1 anomalous parameter -> S1
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.FALLING),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.FALLING),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S2)
    assert assessment.state == StateLevel.S1
    assert assessment.previous_state == StateLevel.S2
    assert assessment.state_changed is True


# 44. Recovery S1 -> S0
def test_44_recovery_s1_to_s0():
    engine = StateEngine()
    # Normal baseline -> S0
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S1)
    assert assessment.state == StateLevel.S0
    assert assessment.previous_state == StateLevel.S1
    assert assessment.state_changed is True


# 45. state_changed flag True on transition
def test_45_state_changed_flag_true_on_transition():
    engine = StateEngine()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S0)
    assert assessment.state == StateLevel.S1
    assert assessment.previous_state == StateLevel.S0
    assert assessment.state_changed is True


# 46. state_changed flag False when state remains same
def test_46_state_changed_flag_false_when_state_remains_same():
    engine = StateEngine()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S0)
    assert assessment.state == StateLevel.S0
    assert assessment.previous_state == StateLevel.S0
    assert assessment.state_changed is False


# 47. previous_state field accurately recorded
def test_47_previous_state_field_accurately_recorded():
    engine = StateEngine()
    snap = make_snapshot(
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    assessment = engine.evaluate(snap, previous_state=StateLevel.S2)
    assert assessment.previous_state == StateLevel.S2
    assert assessment.state == StateLevel.S1


# 48. StateHistory records transition sequence
def test_48_state_history_records_transition_sequence():
    history = StateHistory()
    engine = StateEngine()

    # Step 1: S0 initial
    snap0 = make_snapshot(
        site_id="SITE_HIST",
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    a0 = engine.evaluate(snap0, previous_state=None)
    history.append(a0)

    # Step 2: S0 -> S1
    snap1 = make_snapshot(
        site_id="SITE_HIST",
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    a1 = engine.evaluate(snap1, previous_state=history.latest("SITE_HIST").state)
    history.append(a1)

    site_hist = history.get_history("SITE_HIST")
    assert len(site_hist) == 2
    assert site_hist[0].state == StateLevel.S0
    assert site_hist[1].state == StateLevel.S1
    assert history.latest("SITE_HIST").state == StateLevel.S1


# 49. Multi-site state isolation (site A does not affect site B)
def test_49_multi_site_state_isolation():
    history = StateHistory()
    engine = StateEngine()

    # Site A at S1
    snap_a = make_snapshot(
        site_id="SITE_ALPHA",
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE, anomaly_count=1),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
    )
    a_alpha = engine.evaluate(snap_a, previous_state=None)
    history.append(a_alpha)

    # Site B at S0
    snap_b = make_snapshot(
        site_id="SITE_BETA",
        rainfall=make_feature(ParameterType.RAINFALL, TrendDirection.STABLE),
        water_level=make_feature(ParameterType.WATER_LEVEL, TrendDirection.STABLE),
        soil_moisture=make_feature(ParameterType.SOIL_MOISTURE, TrendDirection.STABLE),
    )
    a_beta = engine.evaluate(snap_b, previous_state=None)
    history.append(a_beta)

    assert history.latest("SITE_ALPHA").state == StateLevel.S1
    assert history.latest("SITE_BETA").state == StateLevel.S0
    assert len(history.get_history("SITE_ALPHA")) == 1
    assert len(history.get_history("SITE_BETA")) == 1


# 50. AST inspection: engine/state/ contains zero disallowed imports
def test_50_ast_inspection_zero_disallowed_imports():
    disallowed = {"fastapi", "sqlalchemy", "psycopg", "psycopg2", "simulator", "requests", "httpx"}
    state_dir = Path(__file__).resolve().parent.parent.parent / "engine" / "state"
    assert state_dir.is_dir(), f"State directory {state_dir} does not exist"

    python_files = list(state_dir.glob("*.py"))
    assert len(python_files) > 0, "No python files found in engine/state"

    for py_file in python_files:
        content = py_file.read_text(encoding="utf-8")
        tree = ast.parse(content, filename=str(py_file))

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_module = alias.name.split(".")[0]
                    assert root_module not in disallowed, (
                        f"Forbidden import '{alias.name}' found in {py_file.name}"
                    )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root_module = node.module.split(".")[0]
                    assert root_module not in disallowed, (
                        f"Forbidden from-import '{node.module}' found in {py_file.name}"
                    )
