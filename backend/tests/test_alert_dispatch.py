"""Unit and integration tests for Phase 6 notification dispatch orchestration."""

from datetime import datetime, timezone
import socket
from typing import Any
import pytest
from sqlalchemy import text

from backend.app.database.session import SessionLocal
from engine.alerts.dispatcher import (
    ConsoleNotificationDispatcher,
    InMemoryNotificationDispatcher,
    NotificationDispatcher,
    NotificationOrchestrator,
)
from engine.alerts.models import (
    AlertEvent,
    AlertSeverity,
    AlertStatus,
    NotificationAttempt,
    NotificationChannel,
)
from engine.state.models import StateLevel


def _make_alert(
    severity: AlertSeverity = AlertSeverity.CRITICAL,
    status: AlertStatus = AlertStatus.CREATED,
) -> AlertEvent:
    return AlertEvent(
        site_id="SITE_TEST",
        timestamp=datetime(2026, 9, 17, 12, 0, 0, tzinfo=timezone.utc),
        state=StateLevel.S5 if severity == AlertSeverity.CRITICAL else StateLevel.S3,
        severity=severity,
        status=status,
        title="Test Alert",
        message="Test alert message",
        primary_rationale="Test rationale",
        evidence_coverage=1.0,
        anomaly_count=3,
        notification_channels=[
            NotificationChannel.CONSOLE,
            NotificationChannel.EMAIL,
            NotificationChannel.SMS,
        ] if severity == AlertSeverity.CRITICAL else [
            NotificationChannel.CONSOLE,
            NotificationChannel.EMAIL,
        ],
    )


class FailingDispatcher(NotificationDispatcher):
    """Dispatcher that raises an intentional exception."""

    def dispatch(
        self,
        alert: AlertEvent,
        channel: NotificationChannel,
        recipient: str | None = None,
    ) -> NotificationAttempt:
        raise RuntimeError(f"Simulated failure delivering to {channel.value}")


def test_44_console_dispatch_succeeds(capsys: Any) -> None:
    """Test 44: Verify ConsoleNotificationDispatcher outputs message and returns DISPATCHED attempt."""
    dispatcher = ConsoleNotificationDispatcher()
    alert = _make_alert(AlertSeverity.INFO)
    attempt = dispatcher.dispatch(alert, NotificationChannel.CONSOLE, recipient="admin@test.local")

    captured = capsys.readouterr()
    assert "PRE-SHIELD" in captured.out or "Test Alert" in captured.out
    assert attempt.status == AlertStatus.DISPATCHED
    assert attempt.channel == NotificationChannel.CONSOLE
    assert attempt.recipient == "admin@test.local"


def test_45_in_memory_dispatch_succeeds() -> None:
    """Test 45: Verify InMemoryNotificationDispatcher records attempts internally."""
    dispatcher = InMemoryNotificationDispatcher()
    alert = _make_alert(AlertSeverity.WARNING)
    attempt = dispatcher.dispatch(alert, NotificationChannel.EMAIL, recipient="test@domain.com")

    assert attempt.status == AlertStatus.DISPATCHED
    assert attempt.channel == NotificationChannel.EMAIL
    assert len(dispatcher.attempts) == 1
    assert dispatcher.attempts[0] == attempt


def test_46_multiple_channels_dispatched() -> None:
    """Test 46: Verify critical alert triggers CONSOLE, EMAIL, and SMS in sequence."""
    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
            NotificationChannel.EMAIL: in_memory,
            NotificationChannel.SMS: in_memory,
        }
    )
    alert = _make_alert(AlertSeverity.CRITICAL)
    result = orchestrator.dispatch_alert(alert)

    assert len(result.attempts) == 3
    assert result.successful_channels == [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
        NotificationChannel.SMS,
    ]
    assert result.failed_channels == []
    assert result.overall_status == AlertStatus.DISPATCHED


def test_47_failed_channel_does_not_crash_orchestration() -> None:
    """Test 47: Verify a failing channel records a FAILED attempt and allows subsequent channels to proceed."""
    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
            NotificationChannel.EMAIL: FailingDispatcher(),
            NotificationChannel.SMS: in_memory,
        }
    )
    alert = _make_alert(AlertSeverity.CRITICAL)
    result = orchestrator.dispatch_alert(alert)

    assert len(result.attempts) == 3
    assert result.successful_channels == [
        NotificationChannel.CONSOLE,
        NotificationChannel.SMS,
    ]
    assert result.failed_channels == [NotificationChannel.EMAIL]
    assert result.overall_status == AlertStatus.DISPATCHED

    email_attempt = [a for a in result.attempts if a.channel == NotificationChannel.EMAIL][0]
    assert email_attempt.status == AlertStatus.FAILED
    assert "Simulated failure" in (email_attempt.error_message or "")


def test_48_successful_channel_tracking() -> None:
    """Test 48: Verify successful channels list reflects only dispatches with DISPATCHED status."""
    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
            NotificationChannel.EMAIL: in_memory,
        }
    )
    alert = _make_alert(AlertSeverity.WARNING)
    result = orchestrator.dispatch_alert(alert)
    assert result.successful_channels == [NotificationChannel.CONSOLE, NotificationChannel.EMAIL]


def test_49_failed_channel_tracking() -> None:
    """Test 49: Verify all-failing dispatchers result in full failed_channels list."""
    failing = FailingDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: failing,
            NotificationChannel.EMAIL: failing,
            NotificationChannel.SMS: failing,
        }
    )
    alert = _make_alert(AlertSeverity.CRITICAL)
    result = orchestrator.dispatch_alert(alert)
    assert result.failed_channels == [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
        NotificationChannel.SMS,
    ]
    assert result.successful_channels == []
    assert result.overall_status == AlertStatus.FAILED


def test_50_result_status_correctness() -> None:
    """Test 50: Verify overall status deduction across edge cases."""
    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
        }
    )
    alert = _make_alert(AlertSeverity.INFO)
    result = orchestrator.dispatch_alert(alert)
    assert result.overall_status == AlertStatus.DISPATCHED


def test_51_no_http_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test 51: Verify notification dispatching never initiates network socket connections."""
    def guarded_connect(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("Network socket connect called during notification dispatching!")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)

    in_memory = InMemoryNotificationDispatcher()
    orchestrator = NotificationOrchestrator(
        dispatchers={
            NotificationChannel.CONSOLE: in_memory,
            NotificationChannel.EMAIL: in_memory,
            NotificationChannel.SMS: in_memory,
        }
    )
    alert = _make_alert(AlertSeverity.CRITICAL)
    orchestrator.dispatch_alert(alert)


def test_52_no_database_writes() -> None:
    """Test 52: Verify notification dispatching performs zero database writes."""
    db = SessionLocal()
    try:
        count_obs_before = db.execute(text("SELECT COUNT(*) FROM observations")).scalar() or 0
        count_base_before = db.execute(text("SELECT COUNT(*) FROM baseline_profiles")).scalar() or 0

        in_memory = InMemoryNotificationDispatcher()
        orchestrator = NotificationOrchestrator(
            dispatchers={
                NotificationChannel.CONSOLE: in_memory,
                NotificationChannel.EMAIL: in_memory,
                NotificationChannel.SMS: in_memory,
            }
        )
        alert = _make_alert(AlertSeverity.CRITICAL)
        orchestrator.dispatch_alert(alert)

        count_obs_after = db.execute(text("SELECT COUNT(*) FROM observations")).scalar() or 0
        count_base_after = db.execute(text("SELECT COUNT(*) FROM baseline_profiles")).scalar() or 0

        assert count_obs_after == count_obs_before
        assert count_base_after == count_base_before
    finally:
        db.close()
