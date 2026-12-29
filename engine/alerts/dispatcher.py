"""Notification delivery abstractions and orchestration engine.

Architectural Rules:
- Local and in-memory delivery adapters ONLY.
- ZERO external notification providers (no Twilio, SendGrid, AWS SNS, etc.).
- ZERO network client imports (no requests, httpx, sockets).
- Deterministic channel ordering: CONSOLE -> EMAIL -> SMS.
- Resilient execution: one failing channel does not abort orchestration.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone

from engine.alerts.models import (
    AlertEvent,
    AlertStatus,
    NotificationAttempt,
    NotificationChannel,
    NotificationResult,
)
from engine.alerts.policy import NotificationPolicy

# Deterministic channel processing order
CHANNEL_DISPATCH_ORDER: list[NotificationChannel] = [
    NotificationChannel.CONSOLE,
    NotificationChannel.EMAIL,
    NotificationChannel.SMS,
]


class NotificationDispatcher(ABC):
    """Abstract base class for notification delivery dispatchers."""

    @abstractmethod
    def dispatch(
        self,
        alert: AlertEvent,
        channel: NotificationChannel,
        recipient: str | None = None,
    ) -> NotificationAttempt:
        """Dispatch an alert event to a specific channel."""
        pass


class ConsoleNotificationDispatcher(NotificationDispatcher):
    """Local console delivery dispatcher.

    Outputs formatted alert summary to stdout without network or database interaction.
    """

    def dispatch(
        self,
        alert: AlertEvent,
        channel: NotificationChannel,
        recipient: str | None = None,
    ) -> NotificationAttempt:
        """Deliver alert to console and record successful attempt."""
        now = datetime.now(timezone.utc)
        target = recipient or "console-operator"

        # Standard console log representation
        print(f"[{now.isoformat()}] [{channel.value}] [{alert.severity.value}] {alert.title} -> {target}: {alert.message}")

        return NotificationAttempt(
            alert_id=alert.alert_id,
            channel=NotificationChannel.CONSOLE,
            status=AlertStatus.DISPATCHED,
            attempted_at=now,
            recipient=target,
            error_message=None,
        )


class InMemoryNotificationDispatcher(NotificationDispatcher):
    """In-memory notification delivery dispatcher for unit testing and local simulation.

    Stores all dispatched notification attempts in an internal list with zero external side effects.
    """

    def __init__(self) -> None:
        """Initialize in-memory dispatcher with empty attempt history."""
        self.attempts: list[NotificationAttempt] = []

    def dispatch(
        self,
        alert: AlertEvent,
        channel: NotificationChannel,
        recipient: str | None = None,
    ) -> NotificationAttempt:
        """Record a simulated dispatch in memory."""
        now = datetime.now(timezone.utc)
        target = recipient or f"simulated-{channel.value.lower()}-recipient"

        attempt = NotificationAttempt(
            alert_id=alert.alert_id,
            channel=channel,
            status=AlertStatus.DISPATCHED,
            attempted_at=now,
            recipient=target,
            error_message=None,
        )
        self.attempts.append(attempt)
        return attempt

    def clear(self) -> None:
        """Clear recorded delivery attempts."""
        self.attempts.clear()


class NotificationOrchestrator:
    """Orchestrates multi-channel notification dispatching for AlertEvent objects."""

    def __init__(
        self,
        policy: NotificationPolicy | None = None,
        dispatchers: dict[NotificationChannel, NotificationDispatcher] | None = None,
    ) -> None:
        """Initialize notification orchestrator with policy and channel dispatchers."""
        self.policy = policy or NotificationPolicy()
        if dispatchers is not None:
            self.dispatchers = dict(dispatchers)
        else:
            in_memory = InMemoryNotificationDispatcher()
            self.dispatchers = {
                NotificationChannel.CONSOLE: ConsoleNotificationDispatcher(),
                NotificationChannel.EMAIL: in_memory,
                NotificationChannel.SMS: in_memory,
            }

    def dispatch_alert(
        self,
        alert: AlertEvent,
        recipients: dict[NotificationChannel, str] | None = None,
    ) -> NotificationResult:
        """Dispatch alert across applicable notification channels in deterministic order.

        Args:
            alert: AlertEvent to dispatch.
            recipients: Optional dictionary mapping NotificationChannel to recipient string.

        Returns:
            NotificationResult aggregating attempts across all selected channels.
        """
        recipients_map = recipients or {}

        # 1. Determine applicable channels via policy
        selected_channels = self.policy.select_channels(alert)

        # 2. Filter and sequence in deterministic order: CONSOLE -> EMAIL -> SMS
        active_channels = [ch for ch in CHANNEL_DISPATCH_ORDER if ch in selected_channels]

        attempts: list[NotificationAttempt] = []
        successful_channels: list[NotificationChannel] = []
        failed_channels: list[NotificationChannel] = []

        # 3. Dispatch each channel with exception resilience
        for channel in active_channels:
            dispatcher = self.dispatchers.get(channel)
            recipient = recipients_map.get(channel)
            now = datetime.now(timezone.utc)

            if dispatcher is None:
                attempt = NotificationAttempt(
                    alert_id=alert.alert_id,
                    channel=channel,
                    status=AlertStatus.FAILED,
                    attempted_at=now,
                    recipient=recipient,
                    error_message=f"No dispatcher configured for channel '{channel.value}'.",
                )
                attempts.append(attempt)
                failed_channels.append(channel)
                continue

            try:
                attempt = dispatcher.dispatch(alert, channel, recipient)
                attempts.append(attempt)
                if attempt.status == AlertStatus.DISPATCHED:
                    successful_channels.append(channel)
                else:
                    failed_channels.append(channel)
            except Exception as exc:
                # Never crash orchestration on channel error
                attempt = NotificationAttempt(
                    alert_id=alert.alert_id,
                    channel=channel,
                    status=AlertStatus.FAILED,
                    attempted_at=now,
                    recipient=recipient,
                    error_message=str(exc),
                )
                attempts.append(attempt)
                failed_channels.append(channel)

        # 4. Determine overall status
        if not active_channels:
            overall_status = AlertStatus.FAILED
        elif len(successful_channels) > 0:
            overall_status = AlertStatus.DISPATCHED
        else:
            overall_status = AlertStatus.FAILED

        return NotificationResult(
            alert_id=alert.alert_id,
            attempts=attempts,
            successful_channels=successful_channels,
            failed_channels=failed_channels,
            overall_status=overall_status,
        )
