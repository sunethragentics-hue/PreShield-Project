"""Notification deduplication and alert suppression engine.

Architectural Rules:
- Notification deduplication only; this is NOT hazard or risk suppression.
- Pure business logic operating strictly on AlertEvent pairs.
- Zero database or network dependencies.
"""

from datetime import timedelta
from typing import Final

from engine.alerts.models import AlertEvent, AlertStatus

# Default deduplication interval (15 minutes)
DEFAULT_SUPPRESSION_WINDOW: Final[timedelta] = timedelta(minutes=15)


class AlertSuppression:
    """Deterministic notification deduplication mechanism.

    Architectural Boundary:
    This component performs notification event deduplication to prevent operator alert fatigue.
    It is NOT hazard suppression, risk dampening, or disaster mitigation.
    """

    def __init__(self, suppression_window: timedelta | None = None) -> None:
        """Initialize suppression engine with optional window duration (default 15 minutes)."""
        self.suppression_window = suppression_window or DEFAULT_SUPPRESSION_WINDOW

    def should_suppress(
        self,
        alert: AlertEvent,
        previous_alert: AlertEvent | None,
    ) -> bool:
        """Evaluate whether an alert notification should be suppressed (deduplicated).

        Suppression Rule:
        Suppress only when:
        1. previous_alert is not None
        2. alert.site_id == previous_alert.site_id (same site)
        3. alert.state == previous_alert.state (same hazard state)
        4. alert.severity == previous_alert.severity (same alert severity)
        5. previous_alert.status == AlertStatus.DISPATCHED (previous alert was dispatched)
        6. Time elapsed between alerts is within the suppression window (<= 15 minutes)

        Otherwise returns False.
        """
        if previous_alert is None:
            return False

        if alert.site_id != previous_alert.site_id:
            return False

        if alert.state != previous_alert.state:
            return False

        if alert.severity != previous_alert.severity:
            return False

        if previous_alert.status != AlertStatus.DISPATCHED:
            return False

        time_delta = abs(alert.timestamp - previous_alert.timestamp)
        if time_delta > self.suppression_window:
            return False

        return True

    def get_suppression_reason(
        self,
        alert: AlertEvent,
        previous_alert: AlertEvent | None,
    ) -> str | None:
        """Return a deterministic human-readable suppression explanation if suppressed, else None."""
        if not self.should_suppress(alert, previous_alert):
            return None

        assert previous_alert is not None
        elapsed_seconds = abs((alert.timestamp - previous_alert.timestamp).total_seconds())
        elapsed_minutes = elapsed_seconds / 60.0

        return (
            f"Suppressed duplicate {alert.severity.value} notification for site '{alert.site_id}' "
            f"in state {alert.state.value}: an identical alert was already dispatched "
            f"{elapsed_minutes:.1f} minutes ago (within the {self.suppression_window.total_seconds() / 60.0:.0f}-minute deduplication window)."
        )
