"""Pure analytical Action Window Estimation (AWE) engine.

Estimates a synthetic prototype action window from Phase 4C StateAssessment,
Phase 4B EvidenceSnapshot, and Phase 4D RAIAssessment.

Architectural Rules:
- Pure computational module with zero database, network, framework, or simulator dependencies.
- Deterministic, explainable, and transparent window estimation based on explicit state rules.
- Synthetic prototype parameters for software testing only; NOT real-world evacuation times
  or flood arrival predictions.
"""

from datetime import datetime, timezone
from typing import Final
from uuid import uuid4

from engine.decision.models import AWEAssessment, AWEStatus, RAIAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.state.models import StateAssessment, StateLevel

# Synthetic prototype base action windows in minutes
BASE_WINDOWS: Final[dict[StateLevel, float]] = {
    StateLevel.S1: 120.0,
    StateLevel.S2: 90.0,
    StateLevel.S3: 60.0,
    StateLevel.S4: 30.0,
    StateLevel.S5: 15.0,
}


class AWEEstimator:
    """Pure analytical estimator for synthetic prototype Action Window Estimation (AWE).

    Prototype Disclaimer:
    This window is a synthetic prototype calculation for software state validation.
    It is NOT an evacuation order, flood arrival time, or emergency response window.
    """

    def estimate(
        self,
        state_assessment: StateAssessment,
        evidence: EvidenceSnapshot,
        rai: RAIAssessment,
    ) -> AWEAssessment:
        """Estimate synthetic action window duration based on state level and RAI score.

        Args:
            state_assessment: StateAssessment evaluated by the Phase 4C StateEngine.
            evidence: EvidenceSnapshot synthesized by Phase 4B EvidenceAggregator.
            rai: RAIAssessment computed by RAICalculator.

        Returns:
            AWEAssessment containing estimated window, confidence, status, and rationale.
        """
        now = datetime.now(timezone.utc)
        reasons: list[str] = []

        # 1. Check for insufficient evidence
        if evidence.coverage_ratio == 0.0 or len(evidence.available_parameters) == 0:
            reasons.append(
                "Zero evidence coverage available in telemetry snapshot; cannot estimate synthetic action window."
            )
            return AWEAssessment(
                assessment_id=uuid4(),
                site_id=state_assessment.site_id,
                state=state_assessment.state,
                rai_score=rai.rai_score,
                estimated_window_minutes=None,
                confidence=rai.confidence,
                status=AWEStatus.INSUFFICIENT_EVIDENCE,
                computed_at=now,
                reasons=reasons,
            )

        # 2. Check for baseline state S0
        if state_assessment.state == StateLevel.S0:
            reasons.append(
                "Baseline state S0 indicates normal conditions; synthetic action window is not applicable."
            )
            return AWEAssessment(
                assessment_id=uuid4(),
                site_id=state_assessment.site_id,
                state=state_assessment.state,
                rai_score=rai.rai_score,
                estimated_window_minutes=None,
                confidence=rai.confidence,
                status=AWEStatus.NOT_APPLICABLE,
                computed_at=now,
                reasons=reasons,
            )

        # 3. For S1 through S5: calculate synthetic action window
        base_window = BASE_WINDOWS.get(state_assessment.state, 60.0)
        # Higher synthetic RAI score results in a shorter synthetic window
        estimated_window = base_window * (1.0 - 0.5 * rai.rai_score)

        # Clamp to [1.0, base_window]
        estimated_window = max(1.0, min(base_window, estimated_window))

        reasons.append(
            f"Synthetic prototype action window evaluated for state {state_assessment.state.value} "
            f"with base window {base_window:.0f} minutes."
        )
        reasons.append(
            f"Synthetic RAI score ({rai.rai_score:.4f}) adjusted action window to {estimated_window:.2f} minutes."
        )
        reasons.append(
            f"Synthetic prototype confidence indicator: {rai.confidence:.2f}."
        )

        return AWEAssessment(
            assessment_id=uuid4(),
            site_id=state_assessment.site_id,
            state=state_assessment.state,
            rai_score=rai.rai_score,
            estimated_window_minutes=estimated_window,
            confidence=rai.confidence,
            status=AWEStatus.ESTIMATED,
            computed_at=now,
            reasons=reasons,
        )
