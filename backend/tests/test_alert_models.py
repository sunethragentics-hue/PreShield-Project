"""Unit tests for Phase 6 alert and notification data models."""

from datetime import datetime, timezone
from uuid import UUID, uuid4
import pytest
from pydantic import ValidationError

from backend.app.models.observation import Observation, ParameterType
from engine.alerts.models import (
    AlertEvent,
    AlertSeverity,
    AlertStatus,
    NotificationAttempt,
    NotificationChannel,
    NotificationResult,
)
from engine.state.models import StateLevel


def test_1_alert_severity_enum_validation() -> None:
    """Test 1: Validate AlertSeverity enum values."""
    assert AlertSeverity.INFO.value == "INFO"
    assert AlertSeverity.WARNING.value == "WARNING"
    assert AlertSeverity.CRITICAL.value == "CRITICAL"
    assert len(AlertSeverity) == 3


def test_2_alert_status_enum_validation() -> None:
    """Test 2: Validate AlertStatus enum values."""
    assert AlertStatus.CREATED.value == "CREATED"
    assert AlertStatus.DISPATCHED.value == "DISPATCHED"
    assert AlertStatus.SUPPRESSED.value == "SUPPRESSED"
    assert AlertStatus.FAILED.value == "FAILED"
    assert len(AlertStatus) == 4


def test_3_notification_channel_enum_validation() -> None:
    """Test 3: Validate NotificationChannel enum values."""
    assert NotificationChannel.CONSOLE.value == "CONSOLE"
    assert NotificationChannel.EMAIL.value == "EMAIL"
    assert NotificationChannel.SMS.value == "SMS"
    assert len(NotificationChannel) == 3


def test_4_alert_event_construction() -> None:
    """Test 4: Validate AlertEvent model instantiation and field types."""
    now = datetime.now(timezone.utc)
    alert = AlertEvent(
        site_id="SITE_TEST_01",
        timestamp=now,
        state=StateLevel.S3,
        severity=AlertSeverity.WARNING,
        title="PRE-SHIELD State S3",
        message="Test alert message",
        primary_rationale="Test rationale",
        evidence_coverage=1.0,
        anomaly_count=2,
        anomalous_parameters=[ParameterType.RAINFALL, ParameterType.WATER_LEVEL],
        rising_parameters=[ParameterType.RAINFALL],
        notification_channels=[NotificationChannel.CONSOLE, NotificationChannel.EMAIL],
    )
    assert alert.site_id == "SITE_TEST_01"
    assert alert.state == StateLevel.S3
    assert alert.severity == AlertSeverity.WARNING
    assert alert.status == AlertStatus.CREATED
    assert alert.evidence_coverage == 1.0
    assert alert.anomaly_count == 2
    assert isinstance(alert.alert_id, UUID)
    assert isinstance(alert.created_at, datetime)


def test_5_notification_attempt_construction() -> None:
    """Test 5: Validate NotificationAttempt model instantiation."""
    now = datetime.now(timezone.utc)
    alert_id = uuid4()
    attempt = NotificationAttempt(
        alert_id=alert_id,
        channel=NotificationChannel.CONSOLE,
        status=AlertStatus.DISPATCHED,
        attempted_at=now,
        recipient="console-operator",
    )
    assert attempt.alert_id == alert_id
    assert attempt.channel == NotificationChannel.CONSOLE
    assert attempt.status == AlertStatus.DISPATCHED
    assert attempt.recipient == "console-operator"
    assert attempt.error_message is None
    assert isinstance(attempt.attempt_id, UUID)


def test_6_notification_result_construction() -> None:
    """Test 6: Validate NotificationResult model instantiation."""
    alert_id = uuid4()
    attempt = NotificationAttempt(
        alert_id=alert_id,
        channel=NotificationChannel.CONSOLE,
        status=AlertStatus.DISPATCHED,
    )
    result = NotificationResult(
        alert_id=alert_id,
        attempts=[attempt],
        successful_channels=[NotificationChannel.CONSOLE],
        failed_channels=[],
        overall_status=AlertStatus.DISPATCHED,
    )
    assert result.alert_id == alert_id
    assert len(result.attempts) == 1
    assert result.successful_channels == [NotificationChannel.CONSOLE]
    assert result.failed_channels == []
    assert result.overall_status == AlertStatus.DISPATCHED


def test_7_extra_forbid_validation() -> None:
    """Test 7: Verify extra='forbid' is enforced across alert models."""
    now = datetime.now(timezone.utc)
    with pytest.raises(ValidationError):
        AlertEvent(
            site_id="SITE_TEST",
            timestamp=now,
            state=StateLevel.S0,
            severity=AlertSeverity.INFO,
            title="Test",
            message="Test",
            primary_rationale="Test",
            evidence_coverage=1.0,
            anomaly_count=0,
            extra_field="disallowed",
        )

    with pytest.raises(ValidationError):
        NotificationAttempt(
            alert_id=uuid4(),
            channel=NotificationChannel.CONSOLE,
            status=AlertStatus.DISPATCHED,
            unknown_arg=123,
        )

    with pytest.raises(ValidationError):
        NotificationResult(
            alert_id=uuid4(),
            attempts=[],
            successful_channels=[],
            failed_channels=[],
            overall_status=AlertStatus.DISPATCHED,
            forbidden_payload=True,
        )


def test_8_frozen_models() -> None:
    """Test 8: Verify models are immutable (frozen=True)."""
    now = datetime.now(timezone.utc)
    alert = AlertEvent(
        site_id="SITE_TEST",
        timestamp=now,
        state=StateLevel.S0,
        severity=AlertSeverity.INFO,
        title="Test",
        message="Test",
        primary_rationale="Test",
        evidence_coverage=1.0,
        anomaly_count=0,
    )
    with pytest.raises(ValidationError):
        alert.status = AlertStatus.DISPATCHED  # type: ignore[misc]


def test_9_uuid_validity() -> None:
    """Test 9: Verify default_factory generates valid UUIDs."""
    now = datetime.now(timezone.utc)
    alert1 = AlertEvent(
        site_id="SITE_TEST",
        timestamp=now,
        state=StateLevel.S0,
        severity=AlertSeverity.INFO,
        title="Test",
        message="Test",
        primary_rationale="Test",
        evidence_coverage=1.0,
        anomaly_count=0,
    )
    alert2 = AlertEvent(
        site_id="SITE_TEST",
        timestamp=now,
        state=StateLevel.S0,
        severity=AlertSeverity.INFO,
        title="Test",
        message="Test",
        primary_rationale="Test",
        evidence_coverage=1.0,
        anomaly_count=0,
    )
    assert isinstance(alert1.alert_id, UUID)
    assert isinstance(alert2.alert_id, UUID)
    assert alert1.alert_id != alert2.alert_id


def test_10_observation_model_unchanged() -> None:
    """Test 10: Verify canonical Observation model is completely unchanged."""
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
    actual_fields = set(Observation.model_fields.keys())
    assert actual_fields == expected_fields, f"Observation schema modified: {actual_fields ^ expected_fields}"

    # Also verify no alert/notification fields exist on Observation
    for forbidden in ["alert_id", "severity", "status", "notification_channels", "primary_rationale"]:
        assert forbidden not in actual_fields

