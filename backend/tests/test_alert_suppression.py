"""Unit tests for Phase 6 AlertSuppression."""

from datetime import datetime, timedelta, timezone
import pytest

from engine.alerts.models import AlertEvent, AlertSeverity, AlertStatus
from engine.alerts.suppression import AlertSuppression
from engine.state.models import StateLevel


def _make_alert(
    site_id: str = "SITE_01",
    state: StateLevel = StateLevel.S3,
    severity: AlertSeverity = AlertSeverity.WARNING,
    status: AlertStatus = AlertStatus.DISPATCHED,
    timestamp: datetime | None = None,
) -> AlertEvent:
    now = timestamp or datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    return AlertEvent(
        site_id=site_id,
        timestamp=now,
        state=state,
        severity=severity,
        status=status,
        title=f"PRE-SHIELD State {state.value}",
        message="Test suppression alert",
        primary_rationale="Test rationale",
        evidence_coverage=1.0,
        anomaly_count=2,
    )


def test_36_same_site_same_state_recent_alert_suppressed() -> None:
    """Test 36: Verify identical recent alert (within 15 min) is suppressed."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=5)

    prev_alert = _make_alert(timestamp=t0, status=AlertStatus.DISPATCHED)
    curr_alert = _make_alert(timestamp=t1, status=AlertStatus.CREATED)

    assert suppression.should_suppress(curr_alert, prev_alert) is True


def test_37_different_site_not_suppressed() -> None:
    """Test 37: Verify alerts from different sites are not suppressed."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    prev_alert = _make_alert(site_id="SITE_01", timestamp=t0)
    curr_alert = _make_alert(site_id="SITE_02", timestamp=t0 + timedelta(minutes=5))

    assert suppression.should_suppress(curr_alert, prev_alert) is False


def test_38_different_state_not_suppressed() -> None:
    """Test 38: Verify alerts with differing state levels are not suppressed."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    prev_alert = _make_alert(state=StateLevel.S2, severity=AlertSeverity.WARNING, timestamp=t0)
    curr_alert = _make_alert(state=StateLevel.S3, severity=AlertSeverity.WARNING, timestamp=t0 + timedelta(minutes=5))

    assert suppression.should_suppress(curr_alert, prev_alert) is False


def test_39_different_severity_not_suppressed() -> None:
    """Test 39: Verify alerts with differing severities are not suppressed."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    prev_alert = _make_alert(severity=AlertSeverity.INFO, timestamp=t0)
    curr_alert = _make_alert(severity=AlertSeverity.WARNING, timestamp=t0 + timedelta(minutes=5))

    assert suppression.should_suppress(curr_alert, prev_alert) is False


def test_40_old_alert_not_suppressed() -> None:
    """Test 40: Verify alerts older than 15 minutes are not suppressed."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    prev_alert = _make_alert(timestamp=t0)
    curr_alert = _make_alert(timestamp=t0 + timedelta(minutes=16))

    assert suppression.should_suppress(curr_alert, prev_alert) is False


def test_41_non_dispatched_previous_alert_not_suppressed() -> None:
    """Test 41: Verify a previous alert that was not DISPATCHED does not suppress."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    prev_alert_created = _make_alert(timestamp=t0, status=AlertStatus.CREATED)
    curr_alert = _make_alert(timestamp=t0 + timedelta(minutes=5))

    assert suppression.should_suppress(curr_alert, prev_alert_created) is False

    prev_alert_failed = _make_alert(timestamp=t0, status=AlertStatus.FAILED)
    assert suppression.should_suppress(curr_alert, prev_alert_failed) is False


def test_42_no_previous_alert_not_suppressed() -> None:
    """Test 42: Verify None previous alert returns False."""
    suppression = AlertSuppression()
    curr_alert = _make_alert()
    assert suppression.should_suppress(curr_alert, None) is False


def test_43_suppression_reason_deterministic() -> None:
    """Test 43: Verify suppression reason provides clear deterministic explanation."""
    suppression = AlertSuppression()
    t0 = datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc)
    prev_alert = _make_alert(timestamp=t0, status=AlertStatus.DISPATCHED)
    curr_alert = _make_alert(timestamp=t0 + timedelta(minutes=5))

    reason = suppression.get_suppression_reason(curr_alert, prev_alert)
    assert reason is not None
    assert "Suppressed duplicate WARNING notification for site 'SITE_01'" in reason
    assert "5.0 minutes ago" in reason

    assert suppression.get_suppression_reason(curr_alert, None) is None
