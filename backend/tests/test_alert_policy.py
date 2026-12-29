"""Unit tests for Phase 6 NotificationPolicy."""

from datetime import datetime, timezone
import pytest

from engine.alerts.models import AlertEvent, AlertSeverity, AlertStatus, NotificationChannel
from engine.alerts.policy import NotificationPolicy
from engine.state.models import StateLevel


def _make_alert(
    severity: AlertSeverity,
    status: AlertStatus = AlertStatus.CREATED,
) -> AlertEvent:
    return AlertEvent(
        site_id="SITE_TEST",
        timestamp=datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc),
        state=StateLevel.S0 if severity == AlertSeverity.INFO else StateLevel.S3,
        severity=severity,
        status=status,
        title="Test Alert",
        message="Test message",
        primary_rationale="Test rationale",
        evidence_coverage=1.0,
        anomaly_count=0,
    )


def test_29_info_channel_selection() -> None:
    """Test 29: Verify INFO alerts route to CONSOLE only."""
    policy = NotificationPolicy()
    alert = _make_alert(AlertSeverity.INFO)
    channels = policy.select_channels(alert)
    assert channels == [NotificationChannel.CONSOLE]


def test_30_warning_channel_selection() -> None:
    """Test 30: Verify WARNING alerts route to CONSOLE and EMAIL."""
    policy = NotificationPolicy()
    alert = _make_alert(AlertSeverity.WARNING)
    channels = policy.select_channels(alert)
    assert channels == [NotificationChannel.CONSOLE, NotificationChannel.EMAIL]


def test_31_critical_channel_selection() -> None:
    """Test 31: Verify CRITICAL alerts route to CONSOLE, EMAIL, and SMS."""
    policy = NotificationPolicy()
    alert = _make_alert(AlertSeverity.CRITICAL)
    channels = policy.select_channels(alert)
    assert channels == [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
        NotificationChannel.SMS,
    ]


def test_32_deterministic_ordering() -> None:
    """Test 32: Verify channel ordering is deterministic across repeated calls."""
    policy = NotificationPolicy()
    for _ in range(10):
        alert_crit = _make_alert(AlertSeverity.CRITICAL)
        channels = policy.select_channels(alert_crit)
        assert channels == [
            NotificationChannel.CONSOLE,
            NotificationChannel.EMAIL,
            NotificationChannel.SMS,
        ]


def test_33_created_dispatch_decision() -> None:
    """Test 33: Verify CREATED status returns should_dispatch=True."""
    policy = NotificationPolicy()
    alert = _make_alert(AlertSeverity.INFO, status=AlertStatus.CREATED)
    assert policy.should_dispatch(alert) is True


def test_34_suppressed_dispatch_decision() -> None:
    """Test 34: Verify SUPPRESSED status returns should_dispatch=False."""
    policy = NotificationPolicy()
    alert = _make_alert(AlertSeverity.INFO, status=AlertStatus.SUPPRESSED)
    assert policy.should_dispatch(alert) is False


def test_35_dispatched_dispatch_decision() -> None:
    """Test 35: Verify DISPATCHED status returns should_dispatch=False."""
    policy = NotificationPolicy()
    alert = _make_alert(AlertSeverity.INFO, status=AlertStatus.DISPATCHED)
    assert policy.should_dispatch(alert) is False

    alert_failed = _make_alert(AlertSeverity.INFO, status=AlertStatus.FAILED)
    assert policy.should_dispatch(alert_failed) is False
