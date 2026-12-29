"""High-level orchestration service for PRE-SHIELD alerts and notifications.

Architectural Rules:
- Coordinates builder, policy, suppression, and dispatching.
- Performs zero database persistence and zero external network calls.
- Pure Python service.
"""

from engine.alerts.builder import AlertBuilder
from engine.alerts.dispatcher import NotificationOrchestrator
from engine.alerts.models import AlertEvent, AlertStatus, NotificationChannel, NotificationResult
from engine.alerts.policy import NotificationPolicy
from engine.alerts.suppression import AlertSuppression
from engine.decision.models import AWEAssessment, RAIAssessment
from engine.explanation.models import DecisionExplanation
from engine.features.evidence import EvidenceSnapshot
from engine.state.models import StateAssessment


class AlertService:
    """Service coordinating alert construction, deduplication, and notification dispatching."""

    def __init__(
        self,
        builder: AlertBuilder | None = None,
        policy: NotificationPolicy | None = None,
        suppression: AlertSuppression | None = None,
        orchestrator: NotificationOrchestrator | None = None,
    ) -> None:
        """Initialize AlertService with analytical and orchestration components."""
        self.policy = policy or NotificationPolicy()
        self.builder = builder or AlertBuilder(policy=self.policy)
        self.suppression = suppression or AlertSuppression()
        self.orchestrator = orchestrator or NotificationOrchestrator(policy=self.policy)

    def create_alert(
        self,
        state_assessment: StateAssessment,
        evidence_snapshot: EvidenceSnapshot,
        explanation: DecisionExplanation | None = None,
        rai_assessment: RAIAssessment | None = None,
        awe_assessment: AWEAssessment | None = None,
        previous_alert: AlertEvent | None = None,
    ) -> AlertEvent:
        """Build and evaluate an AlertEvent, applying deduplication / suppression rules.

        Args:
            state_assessment: Evaluated hazard state assessment from Phase 4C.
            evidence_snapshot: Multi-sensor evidence snapshot from Phase 4B.
            explanation: Optional decision explanation from Phase 4E.
            rai_assessment: Optional RAI score assessment from Phase 4D.
            awe_assessment: Optional AWE action window assessment from Phase 4D.
            previous_alert: Optional previously evaluated alert for deduplication.

        Returns:
            AlertEvent with status CREATED (if active) or SUPPRESSED (if deduplicated).
        """
        # 1. Construct preliminary alert event
        preliminary_alert = self.builder.build(
            state_assessment=state_assessment,
            evidence_snapshot=evidence_snapshot,
            explanation=explanation,
            rai_assessment=rai_assessment,
            awe_assessment=awe_assessment,
        )

        # 2. Check notification deduplication
        is_suppressed = self.suppression.should_suppress(
            alert=preliminary_alert,
            previous_alert=previous_alert,
        )

        # 3. Determine status
        if is_suppressed:
            # Construct immutable alert with SUPPRESSED status
            dump = preliminary_alert.model_dump()
            dump["status"] = AlertStatus.SUPPRESSED
            return AlertEvent(**dump)

        return preliminary_alert

    def process_alert(
        self,
        alert: AlertEvent,
        recipients: dict[NotificationChannel, str] | None = None,
    ) -> NotificationResult:
        """Dispatch an AlertEvent if eligible, or return suppression result.

        Args:
            alert: AlertEvent to dispatch.
            recipients: Optional channel-to-recipient mapping.

        Returns:
            NotificationResult representing the dispatch outcome.
        """
        # If alert was suppressed during creation, return SUPPRESSED result without dispatch
        if alert.status == AlertStatus.SUPPRESSED:
            return NotificationResult(
                alert_id=alert.alert_id,
                attempts=[],
                successful_channels=[],
                failed_channels=[],
                overall_status=AlertStatus.SUPPRESSED,
            )

        # Check dispatch eligibility via policy
        if not self.policy.should_dispatch(alert):
            return NotificationResult(
                alert_id=alert.alert_id,
                attempts=[],
                successful_channels=[],
                failed_channels=[],
                overall_status=alert.status,
            )

        # Dispatch via orchestrator
        return self.orchestrator.dispatch_alert(alert=alert, recipients=recipients)
