"""Unit tests for Phase 6 AlertBuilder."""

from datetime import datetime, timezone
from uuid import UUID, uuid4
import pytest

from backend.app.models.observation import ParameterType
from engine.alerts.builder import AlertBuilder
from engine.alerts.models import AlertSeverity, AlertStatus, NotificationChannel
from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.explanation.models import DecisionExplanation, EvidenceTrace
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TemporalFeature, TrendDirection
from engine.state.models import StateAssessment, StateLevel


@pytest.fixture
def base_time() -> datetime:
    return datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)


def _make_state(
    state: StateLevel,
    site_id: str = "SITE_01",
    previous_state: StateLevel | None = None,
    reasons: list[str] | None = None,
) -> StateAssessment:
    return StateAssessment(
        site_id=site_id,
        timestamp=datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc),
        state=state,
        previous_state=previous_state,
        state_changed=previous_state is not None and previous_state != state,
        evidence_coverage=1.0,
        anomaly_count=0 if state in (StateLevel.S0, StateLevel.S1) else 2,
        anomalous_parameters=[] if state in (StateLevel.S0, StateLevel.S1) else [ParameterType.RAINFALL],
        supporting_reasons=reasons or [f"Synthetic test reason for {state.value}"],
    )


def _make_evidence(
    site_id: str = "SITE_01",
    coverage: float = 1.0,
    anomaly_count: int = 0,
    anomalous_parameters: list[ParameterType] | None = None,
    rising: bool = False,
) -> EvidenceSnapshot:
    now = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    rainfall_feature = None
    if rising:
        rainfall_feature = TemporalFeature(
            site_id=site_id,
            parameter=ParameterType.RAINFALL,
            window_start=now,
            window_end=now,
            sample_count=5,
            mean=25.0,
            minimum=10.0,
            maximum=40.0,
            absolute_change=30.0,
            rate_of_change=0.5,
            trend_direction=TrendDirection.RISING,
            anomaly_count=1,
            anomaly_ratio=0.2,
        )
    return EvidenceSnapshot(
        site_id=site_id,
        timestamp=now,
        rainfall_feature=rainfall_feature,
        available_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL, ParameterType.SOIL_MOISTURE],
        missing_parameters=[],
        coverage_ratio=coverage,
        anomaly_count=anomaly_count,
        anomalous_parameters=anomalous_parameters or [],
    )



def test_11_s0_to_info() -> None:
    """Test 11: Verify S0 maps to INFO severity."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S0), _make_evidence())
    assert alert.severity == AlertSeverity.INFO
    assert alert.state == StateLevel.S0


def test_12_s1_to_info() -> None:
    """Test 12: Verify S1 maps to INFO severity."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S1), _make_evidence())
    assert alert.severity == AlertSeverity.INFO
    assert alert.state == StateLevel.S1


def test_13_s2_to_warning() -> None:
    """Test 13: Verify S2 maps to WARNING severity."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S2), _make_evidence(anomaly_count=1))
    assert alert.severity == AlertSeverity.WARNING
    assert alert.state == StateLevel.S2


def test_14_s3_to_warning() -> None:
    """Test 14: Verify S3 maps to WARNING severity."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S3), _make_evidence(anomaly_count=2))
    assert alert.severity == AlertSeverity.WARNING
    assert alert.state == StateLevel.S3


def test_15_s4_to_critical() -> None:
    """Test 15: Verify S4 maps to CRITICAL severity."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S4), _make_evidence(anomaly_count=3))
    assert alert.severity == AlertSeverity.CRITICAL
    assert alert.state == StateLevel.S4


def test_16_s5_to_critical() -> None:
    """Test 16: Verify S5 maps to CRITICAL severity."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S5), _make_evidence(anomaly_count=4))
    assert alert.severity == AlertSeverity.CRITICAL
    assert alert.state == StateLevel.S5


def test_17_site_id_propagation() -> None:
    """Test 17: Verify site_id propagates accurately."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S0, site_id="SITE_ALPHA"), _make_evidence(site_id="SITE_ALPHA"))
    assert alert.site_id == "SITE_ALPHA"


def test_18_state_propagation() -> None:
    """Test 18: Verify state level propagates accurately."""
    builder = AlertBuilder()
    for state in StateLevel:
        alert = builder.build(_make_state(state), _make_evidence())
        assert alert.state == state


def test_19_evidence_propagation() -> None:
    """Test 19: Verify evidence coverage ratio propagates accurately."""
    builder = AlertBuilder()
    evidence = _make_evidence(coverage=0.67)
    alert = builder.build(_make_state(StateLevel.S1), evidence)
    assert alert.evidence_coverage == 0.67


def test_20_anomaly_propagation() -> None:
    """Test 20: Verify anomaly count and anomalous parameters propagate accurately."""
    builder = AlertBuilder()
    evidence = _make_evidence(
        anomaly_count=3,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
    )
    alert = builder.build(_make_state(StateLevel.S3), evidence)
    assert alert.anomaly_count == 3
    assert alert.anomalous_parameters == [ParameterType.RAINFALL, ParameterType.WATER_LEVEL]


def test_21_rising_parameter_propagation() -> None:
    """Test 21: Verify rising parameters propagate from features or explanation."""
    builder = AlertBuilder()
    evidence = _make_evidence(rising=True)
    alert = builder.build(_make_state(StateLevel.S2), evidence)
    assert alert.rising_parameters == [ParameterType.RAINFALL]


def test_22_rationale_propagation() -> None:
    """Test 22: Verify primary rationale propagates correctly."""
    builder = AlertBuilder()
    state = _make_state(StateLevel.S2, reasons=["Specific state reasoning 1", "Reasoning 2"])
    alert = builder.build(state, _make_evidence())
    assert "Specific state reasoning 1; Reasoning 2" in alert.primary_rationale


def test_23_explanation_id_propagation(base_time: datetime) -> None:
    """Test 23: Verify explanation_id propagates from DecisionExplanation."""
    builder = AlertBuilder()
    expl_id = uuid4()
    expl = DecisionExplanation(
        explanation_id=expl_id,
        site_id="SITE_01",
        timestamp=base_time,
        state=StateLevel.S3,
        previous_state=StateLevel.S2,
        state_changed=True,
        evidence_coverage=1.0,
        anomaly_count=1,
        anomalous_parameters=[ParameterType.RAINFALL],
        rising_parameters=[ParameterType.RAINFALL],
        falling_parameters=[],
        stable_parameters=[],
        primary_rationale="Explanation rationale override.",
        factors=[],
        trace=EvidenceTrace(observation_ids=[], parameters=[ParameterType.RAINFALL], anomaly_count=1, coverage_ratio=1.0),
    )
    alert = builder.build(_make_state(StateLevel.S3), _make_evidence(), explanation=expl)
    assert alert.explanation_id == expl_id
    assert alert.primary_rationale == "Explanation rationale override."


def test_24_rai_propagation(base_time: datetime) -> None:
    """Test 24: Verify RAI score and confidence propagate accurately."""
    builder = AlertBuilder()
    rai = RAIAssessment(
        site_id="SITE_01",
        state=StateLevel.S3,
        evidence_coverage=1.0,
        anomaly_ratio=0.5,
        rising_parameter_count=1,
        anomalous_parameter_count=1,
        rai_score=0.825,
        confidence=0.95,
        reasons=["RAI test"],
    )
    alert = builder.build(_make_state(StateLevel.S3), _make_evidence(), rai_assessment=rai)
    assert alert.rai_score == 0.825
    assert alert.rai_confidence == 0.95


def test_25_awe_propagation(base_time: datetime) -> None:
    """Test 25: Verify AWE status and estimated window propagate accurately."""
    builder = AlertBuilder()
    awe = AWEAssessment(
        site_id="SITE_01",
        state=StateLevel.S3,
        rai_score=0.8,
        estimated_window_minutes=25.5,
        confidence=1.0,
        status=AWEStatus.ESTIMATED,
        reasons=["AWE test"],
    )
    alert = builder.build(_make_state(StateLevel.S3), _make_evidence(), awe_assessment=awe)
    assert alert.awe_status == "ESTIMATED"
    assert alert.awe_estimated_minutes == 25.5


def test_26_deterministic_message() -> None:
    """Test 26: Verify message is deterministic and structured."""
    builder = AlertBuilder()
    state = _make_state(StateLevel.S2, previous_state=StateLevel.S1)
    evidence = _make_evidence(coverage=1.0, anomaly_count=1, anomalous_parameters=[ParameterType.RAINFALL])
    alert = builder.build(state, evidence)
    assert "Site 'SITE_01' evaluated at hazard state S2 (WARNING)." in alert.message
    assert "Transition: S1 -> S2." in alert.message
    assert "Coverage: 1.00, Anomaly Count: 1." in alert.message


def test_27_no_new_analytical_calculations() -> None:
    """Test 27: Verify builder performs zero analytical calculations (unmodified pass-through)."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S0), _make_evidence())
    assert alert.rai_score is None
    assert alert.rai_confidence is None
    assert alert.awe_status is None
    assert alert.awe_estimated_minutes is None


def test_28_no_simulator_fields() -> None:
    """Test 28: Verify AlertEvent has no simulator-specific attributes."""
    builder = AlertBuilder()
    alert = builder.build(_make_state(StateLevel.S0), _make_evidence())
    forbidden_fields = {"scenario", "noise", "clock", "generator", "drift", "fault"}
    actual_fields = set(alert.model_dump().keys())
    assert forbidden_fields.isdisjoint(actual_fields)
