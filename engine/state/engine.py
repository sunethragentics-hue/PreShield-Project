"""Pure analytical state transition engine orchestrating classification and validation."""

from datetime import datetime, timezone
from engine.anomaly.models import AnomalyAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.state.classifier import StateClassifier
from engine.state.config import StateConfig
from engine.state.models import StateAssessment, StateLevel
from engine.state.transitions import StateTransitionValidator


class StateEngine:
    """State transition engine coordinating hazard classification and state graph validation.

    Architectural Boundary:
    Operates strictly in-memory. Zero database writes, alert dispatches, or probability models.
    """

    def __init__(
        self,
        classifier: StateClassifier | None = None,
        validator: type[StateTransitionValidator] | None = None,
        config: StateConfig | None = None,
    ) -> None:
        """Initialize StateEngine with classifier, transition validator, and configuration.

        Args:
            classifier: Optional custom StateClassifier instance.
            validator: StateTransitionValidator class or subtype.
            config: Optional StateConfig instance.
        """
        self.config = config or StateConfig()
        self.classifier = classifier or StateClassifier(config=self.config)
        self.validator = validator or StateTransitionValidator

    def evaluate(
        self,
        evidence_snapshot: EvidenceSnapshot,
        anomaly_assessments: list[AnomalyAssessment] | None = None,
        previous_state: StateLevel | None = None,
    ) -> StateAssessment:
        """Evaluate multi-sensor evidence snapshot, classify candidate state, and validate transition.

        Args:
            evidence_snapshot: EvidenceSnapshot containing multi-sensor telemetry features.
            anomaly_assessments: Optional list of supporting AnomalyAssessment instances.
            previous_state: The prior hazard state level, or None if initial evaluation.

        Returns:
            StateAssessment with assigned state, change flag, and supporting reasons.

        Raises:
            StateTransitionError: If the transition from previous_state violates state machine rules.
        """
        now = datetime.now(timezone.utc)

        # 1. Deterministic classification of candidate state level
        candidate_state, reasons = self.classifier.classify(
            evidence=evidence_snapshot,
            anomaly_assessments=anomaly_assessments,
        )

        # 2. Validate transition against state machine rules
        self.validator.validate(previous_state=previous_state, new_state=candidate_state)

        # 3. Determine state change flag
        state_changed = (previous_state != candidate_state) if previous_state is not None else True

        return StateAssessment(
            site_id=evidence_snapshot.site_id,
            timestamp=evidence_snapshot.timestamp,
            state=candidate_state,
            previous_state=previous_state,
            state_changed=state_changed,
            evidence_coverage=evidence_snapshot.coverage_ratio,
            anomaly_count=evidence_snapshot.anomaly_count,
            anomalous_parameters=evidence_snapshot.anomalous_parameters,
            supporting_reasons=reasons,
            evaluated_at=now,
        )
