"""Pure analytical Risk/Action Intelligence (RAI) calculation engine.

Calculates a synthetic prototype RAI score and confidence indicator from Phase 4C StateAssessment
and Phase 4B EvidenceSnapshot.

Architectural Rules:
- Pure computational module with zero database, network, framework, or simulator dependencies.
- Deterministic, explainable, and transparent scoring based on explicit mathematical formulas.
- Operates strictly on StateAssessment and EvidenceSnapshot models.
- Synthetic prototype parameters for software testing only; NOT real-world flood risk scores.
"""

from datetime import datetime, timezone
from typing import Final
from uuid import uuid4

from engine.decision.models import RAIAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TrendDirection
from engine.state.models import StateAssessment, StateLevel

# Deterministic integer state level mapping (S0-S5)
STATE_MAP: Final[dict[StateLevel, int]] = {
    StateLevel.S0: 0,
    StateLevel.S1: 1,
    StateLevel.S2: 2,
    StateLevel.S3: 3,
    StateLevel.S4: 4,
    StateLevel.S5: 5,
}


class RAICalculator:
    """Pure analytical calculator for synthetic prototype Risk/Action Intelligence (RAI) score.

    Prototype Disclaimer:
    This calculator produces a synthetic prototype score designed for software testing and
    decision workflow validation. It does NOT predict real-world flood risk, disaster probability,
    or emergency conditions.
    """

    def calculate(
        self,
        state_assessment: StateAssessment,
        evidence: EvidenceSnapshot,
    ) -> RAIAssessment:
        """Calculate synthetic RAI score and confidence indicator from evidence and state context.

        Args:
            state_assessment: Hazard state assessment evaluated by Phase 4C StateEngine.
            evidence: Multi-sensor evidence snapshot synthesized by Phase 4B EvidenceAggregator.

        Returns:
            RAIAssessment containing calculated score, confidence, component counts, and rationale.
        """
        now = datetime.now(timezone.utc)
        reasons: list[str] = []

        # 1. State component
        state_number = STATE_MAP.get(state_assessment.state, 0)
        state_component = float(state_number) / 5.0

        # 2. Coverage component
        coverage_component = evidence.coverage_ratio

        # 3. Anomaly component
        anomaly_component = min(float(evidence.anomaly_count) / 10.0, 1.0)

        # 4. Trend component (rising parameters among available features)
        available_features = [
            f for f in [evidence.rainfall_feature, evidence.water_level_feature, evidence.soil_moisture_feature]
            if f is not None
        ]
        rising_parameter_count = sum(
            1 for f in available_features if f.trend_direction == TrendDirection.RISING
        )
        trend_component = float(rising_parameter_count) / 3.0

        # 5. Synthesize RAI score
        # rai_score = 0.25 * coverage + 0.30 * anomaly + 0.25 * trend + 0.20 * state
        rai_score = (
            0.25 * coverage_component
            + 0.30 * anomaly_component
            + 0.25 * trend_component
            + 0.20 * state_component
        )
        # Clamp to [0.0, 1.0] without internal rounding
        rai_score = max(0.0, min(1.0, rai_score))

        # 6. Anomaly ratio across available features
        total_feature_anomalies = sum(f.anomaly_count for f in available_features)
        total_feature_samples = sum(f.sample_count for f in available_features)
        if total_feature_samples > 0:
            anomaly_ratio = float(total_feature_anomalies) / float(total_feature_samples)
        else:
            anomaly_ratio = 0.0
        anomaly_ratio = max(0.0, min(1.0, anomaly_ratio))

        # 7. Anomalous parameter count from evidence
        anomalous_parameter_count = len(evidence.anomalous_parameters)

        # 8. Confidence indicator
        # quality_factor: proportion of available features with sample_count >= 2 and valid trend
        if available_features:
            valid_count = sum(
                1 for f in available_features
                if f.sample_count >= 2 and f.trend_direction != TrendDirection.INSUFFICIENT_DATA
            )
            quality_factor = float(valid_count) / float(len(available_features))
        else:
            quality_factor = 0.0

        confidence = 0.5 * evidence.coverage_ratio + 0.5 * quality_factor
        confidence = max(0.0, min(1.0, confidence))

        # 9. Descriptive, transparent analytical reasons
        reasons.append(
            f"Evidence coverage: {coverage_component:.2f} ({len(evidence.available_parameters)}/3 parameters available)."
        )
        reasons.append(
            f"Anomaly contribution: {evidence.anomaly_count} total anomalous observation(s) across "
            f"{anomalous_parameter_count} channel(s) (component: {anomaly_component:.2f})."
        )
        reasons.append(
            f"Trend contribution: {rising_parameter_count}/3 parameter(s) exhibiting RISING trend "
            f"(component: {trend_component:.2f})."
        )
        reasons.append(
            f"State contribution: {state_assessment.state.value} (state level {state_number}/5, "
            f"component: {state_component:.2f})."
        )
        reasons.append(
            f"Evaluated synthetic prototype RAI score: {rai_score:.4f}."
        )
        reasons.append(
            f"Synthetic prototype confidence indicator: {confidence:.2f} (quality factor: {quality_factor:.2f})."
        )

        return RAIAssessment(
            assessment_id=uuid4(),
            site_id=state_assessment.site_id,
            state=state_assessment.state,
            evidence_coverage=evidence.coverage_ratio,
            anomaly_ratio=anomaly_ratio,
            rising_parameter_count=rising_parameter_count,
            anomalous_parameter_count=anomalous_parameter_count,
            rai_score=rai_score,
            confidence=confidence,
            computed_at=now,
            reasons=reasons,
        )
