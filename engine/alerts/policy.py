"""Notification routing policy and dispatch decision engine.

Architectural Rules:
- Pure business logic operating strictly on AlertEvent / AlertSeverity.
- Zero database or network dependencies.
- Synthetic prototype routing rules for software demonstration only.
"""

from typing import Final

from engine.alerts.models import AlertEvent, AlertSeverity, AlertStatus, NotificationChannel

# Deterministic severity-to-channels mapping
DEFAULT_SEVERITY_CHANNELS: Final[dict[AlertSeverity, list[NotificationChannel]]] = {
    AlertSeverity.INFO: [
        NotificationChannel.CONSOLE,
    ],
    AlertSeverity.WARNING: [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
    ],
    AlertSeverity.CRITICAL: [
        NotificationChannel.CONSOLE,
        NotificationChannel.EMAIL,
        NotificationChannel.SMS,
    ],
}


class NotificationPolicy:
    """Deterministic routing policy for PRE-SHIELD alerts.

    Prototype Disclaimer:
    These are synthetic prototype routing rules for software testing. They do NOT
    represent official emergency communication policies, public broadcast standards,
    or real-world disaster alerting protocols.
    """

    def __init__(
        self,
        severity_channel_map: dict[AlertSeverity, list[NotificationChannel]] | None = None,
    ) -> None:
        """Initialize notification policy with optional custom severity-to-channels map."""
        self._severity_channel_map = severity_channel_map or DEFAULT_SEVERITY_CHANNELS

    def select_channels_for_severity(self, severity: AlertSeverity) -> list[NotificationChannel]:
        """Select notification channels for a given severity level in deterministic order."""
        return list(self._severity_channel_map.get(severity, [NotificationChannel.CONSOLE]))

    def select_channels(self, alert: AlertEvent) -> list[NotificationChannel]:
        """Select notification channels for an AlertEvent based on its severity."""
        return self.select_channels_for_severity(alert.severity)

    def should_dispatch(self, alert: AlertEvent) -> bool:
        """Determine whether an AlertEvent is eligible for dispatch.

        Rules:
        - CREATED: True (eligible for first dispatch)
        - SUPPRESSED: False (deduplicated / suppressed)
        - DISPATCHED: False (already dispatched)
        - FAILED: False (previously failed terminal state)
        """
        return alert.status == AlertStatus.CREATED
