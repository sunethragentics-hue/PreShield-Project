"""PRE-SHIELD Alert and Notification Orchestration Module.

Provides structured alert generation, deterministic severity mapping, notification policy routing,
deduplication suppression, and local dispatch orchestration.
"""

from engine.alerts.builder import AlertBuilder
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
    NotificationResult,
)
from engine.alerts.policy import NotificationPolicy
from engine.alerts.service import AlertService
from engine.alerts.suppression import AlertSuppression

__all__ = [
    "AlertSeverity",
    "AlertStatus",
    "NotificationChannel",
    "AlertEvent",
    "NotificationAttempt",
    "NotificationResult",
    "AlertBuilder",
    "NotificationPolicy",
    "AlertSuppression",
    "NotificationDispatcher",
    "ConsoleNotificationDispatcher",
    "InMemoryNotificationDispatcher",
    "NotificationOrchestrator",
    "AlertService",
]
