"""Pure analytical builder for PRE-SHIELD AlertEvent objects.

Architectural Rules:
- Translates existing upstream analytical outputs into structured AlertEvent objects.
- Performs ZERO new analytical calculations (no anomaly scores, no trends, no risk, no probabilities).
- Pure Python/Pydantic; zero database, framework, or network dependencies.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID

from backend.app.models.observation import ParameterType
from engine.alerts.models import AlertEvent, AlertSeverity, AlertStatus, NotificationChannel
from engine.alerts.policy import NotificationPolicy
from engine.decision.models import AWEAssessment, RAIAssessment
from engine.explanation.models import DecisionExplanation
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TrendDirection
from engine.state.models import StateAssessment, StateLevel

# Deterministic State -> Severity synthetic mapping
# PROTOTYPE NOTICE:
# These mappings are software prototype conventions for demonstration and pipeline testing.
# They are NOT real-world emergency classifications or official flood warning definitions.
STATE_SEVERITY_MAP: dict[StateLevel, AlertSeverity] = {
    StateLevel.S0: AlertSeverity.INFO,
    StateLevel.S1: AlertSeverity.INFO,
    StateLevel.S2: AlertSeverity.WARNING,
    StateLevel.S3: AlertSeverity.WARNING,
    StateLevel.S4: AlertSeverity.CRITICAL,
    StateLevel.S5: AlertSeverity.CRITICAL,
}


class AlertBuilder:
    """Builder that constructs AlertEvent instances from upstream analytical results.

    Prototype Disclaimer:
    This builder produces software prototype alerts for pipeline validation. It does NOT
    produce real-world disaster warnings, flood predictions, or emergency response instructions.
    """

    def __init__(self, policy: NotificationPolicy | None = None) -> None:
        """Initialize AlertBuilder with an optional NotificationPolicy."""
        self.policy = policy or NotificationPolicy()

    def build(
        self,
        state_assessment: StateAssessment,
        evidence_snapshot: EvidenceSnapshot,
        explanation: DecisionExplanation | None = None,
        rai_assessment: RAIAssessment | None = None,
        awe_assessment: AWEAssessment | None = None,
    ) -> AlertEvent:
        """Translate upstream analytical outputs into an AlertEvent.

        Args:
            state_assessment: Evaluated StateAssessment from Phase 4C StateEngine.
            evidence_snapshot: Multi-sensor EvidenceSnapshot from Phase 4B EvidenceAggregator.
            explanation: Optional DecisionExplanation from Phase 4E DecisionExplanationBuilder.
            rai_assessment: Optional RAIAssessment from Phase 4D RAICalculator.
            awe_assessment: Optional AWEAssessment from Phase 4D AWEEstimator.

        Returns:
            Immutable AlertEvent instance.
        """
        now = datetime.now(timezone.utc)

        # 1. State and Severity Mapping
        state = state_assessment.state
        severity = STATE_SEVERITY_MAP.get(state, AlertSeverity.INFO)

        # 2. Title Generation
        title = f"PRE-SHIELD State {state.value}"

        # 3. Evidence and Parameter Extraction (from existing outputs, zero recalculation)
        evidence_coverage = evidence_snapshot.coverage_ratio
        anomaly_count = evidence_snapshot.anomaly_count
        anomalous_parameters = list(evidence_snapshot.anomalous_parameters)

        # Rising parameters extraction
        if explanation is not None and explanation.rising_parameters is not None:
            rising_parameters = list(explanation.rising_parameters)
        else:
            rising_parameters = []
            canonical_features = [
                (ParameterType.RAINFALL, evidence_snapshot.rainfall_feature),
                (ParameterType.WATER_LEVEL, evidence_snapshot.water_level_feature),
                (ParameterType.SOIL_MOISTURE, evidence_snapshot.soil_moisture_feature),
            ]
            for param, feature in canonical_features:
                if feature is not None and feature.trend_direction == TrendDirection.RISING:
                    rising_parameters.append(param)

        # 4. Rationale extraction (prioritizing ExplanationEngine, then StateAssessment)
        if explanation is not None and explanation.primary_rationale:
            primary_rationale = explanation.primary_rationale
        elif getattr(state_assessment, "primary_rationale", None):
            primary_rationale = state_assessment.primary_rationale
        elif state_assessment.supporting_reasons:
            if len(state_assessment.supporting_reasons) == 1:
                primary_rationale = state_assessment.supporting_reasons[0]
            else:
                primary_rationale = "; ".join(state_assessment.supporting_reasons)
        else:
            primary_rationale = f"PRE-SHIELD state evaluated as {state.value}."

        # 5. Explanation ID (copied from DecisionExplanation for traceability)
        explanation_id: UUID | None = (
            explanation.explanation_id if explanation is not None else None
        )

        # 6. RAI extraction (copy existing values, zero recalculation)
        if rai_assessment is not None:
            rai_score = rai_assessment.rai_score
            rai_confidence = rai_assessment.confidence
        elif explanation is not None and explanation.rai_score is not None:
            rai_score = explanation.rai_score
            rai_confidence = explanation.rai_confidence
        else:
            rai_score = None
            rai_confidence = None

        # 7. AWE extraction (copy existing values, zero recalculation)
        if awe_assessment is not None:
            awe_status = (
                awe_assessment.status.value
                if isinstance(awe_assessment.status, Enum)
                else str(awe_assessment.status)
            )
            awe_estimated_minutes = awe_assessment.estimated_window_minutes
        elif explanation is not None and explanation.awe_status is not None:
            awe_status = explanation.awe_status
            awe_estimated_minutes = explanation.awe_estimated_minutes
        else:
            awe_status = None
            awe_estimated_minutes = None

        # 8. Message Generation (descriptive synthesis from existing fields)
        message_parts = [
            f"Site '{state_assessment.site_id}' evaluated at hazard state {state.value} ({severity.value})."
        ]
        if state_assessment.previous_state is not None:
            message_parts.append(
                f"Transition: {state_assessment.previous_state.value} -> {state.value}."
            )
        message_parts.append(
            f"Coverage: {evidence_coverage:.2f}, Anomaly Count: {anomaly_count}."
        )
        if anomalous_parameters:
            message_parts.append(
                f"Anomalous Channels: {', '.join(p.value for p in anomalous_parameters)}."
            )
        if rising_parameters:
            message_parts.append(
                f"Rising Channels: {', '.join(p.value for p in rising_parameters)}."
            )
        if rai_score is not None:
            message_parts.append(f"RAI: {rai_score:.4f}.")
        if awe_estimated_minutes is not None:
            message_parts.append(f"AWE: {awe_estimated_minutes:.1f} min ({awe_status}).")
        message_parts.append(f"Rationale: {primary_rationale}")

        message = " ".join(message_parts)

        # 9. Channel selection via policy
        channels = self.policy.select_channels_for_severity(severity)

        disaster_type = getattr(explanation, "disaster_type", getattr(state_assessment, "disaster_type", "FLOOD"))
        if hasattr(disaster_type, "value"):
            disaster_type = disaster_type.value

        return AlertEvent(
            site_id=state_assessment.site_id,
            disaster_type=str(disaster_type),
            timestamp=state_assessment.timestamp,
            state=state,
            severity=severity,
            status=AlertStatus.CREATED,
            title=title,
            message=message,
            primary_rationale=primary_rationale,
            evidence_coverage=evidence_coverage,
            anomaly_count=anomaly_count,
            anomalous_parameters=anomalous_parameters,
            rising_parameters=rising_parameters,
            rai_score=rai_score,
            rai_confidence=rai_confidence,
            awe_status=awe_status,
            awe_estimated_minutes=awe_estimated_minutes,
            explanation_id=explanation_id,
            created_at=now,
            notification_channels=channels,
        )
