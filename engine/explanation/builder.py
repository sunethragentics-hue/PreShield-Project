"""Pure analytical builder for Decision Explanation and Evidence Traceability.

Architectural Rules:
- Summarizes and explains already-computed pipeline results; performs NO new calculations.
- Zero database dependencies, external network calls, alerts, or emergency actions.
- Source-agnostic and deterministic.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID

from backend.app.models.observation import ParameterType
from engine.decision.models import AWEAssessment, RAIAssessment
from engine.explanation.models import DecisionExplanation, EvidenceTrace, ExplanationFactor
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TrendDirection
from engine.state.models import StateAssessment, StateLevel


class DecisionExplanationBuilder:
    """Builder for constructing explainable, traceable decision records from pipeline outputs.

    Prototype Disclaimer:
    Explains synthetic prototype decisions for software validation. It does NOT
    produce real-world disaster warnings, flood predictions, or emergency recommendations.
    """

    def __init__(self) -> None:
        """Initialize builder with zero external dependencies."""
        pass

    def build(
        self,
        state_assessment: StateAssessment,
        evidence_snapshot: EvidenceSnapshot,
        rai_assessment: RAIAssessment | None = None,
        awe_assessment: AWEAssessment | None = None,
        observation_ids: list[UUID] | None = None,
        disaster_type: str = "FLOOD",
    ) -> DecisionExplanation:
        """Extract and assemble structured explanation from analytical outputs.

        Args:
            state_assessment: Evaluated StateAssessment from Phase 4C StateEngine.
            evidence_snapshot: Multi-sensor EvidenceSnapshot from Phase 4B EvidenceAggregator.
            rai_assessment: Optional evaluated RAIAssessment from Phase 4D RAICalculator.
            awe_assessment: Optional evaluated AWEAssessment from Phase 4D AWEEstimator.
            observation_ids: Optional contributing canonical observation UUIDs for traceability.

        Returns:
            Immutable DecisionExplanation record.
        """
        now = datetime.now(timezone.utc)

        # 1. State extraction
        site_id = state_assessment.site_id
        timestamp = state_assessment.timestamp
        state = state_assessment.state
        previous_state = state_assessment.previous_state
        state_changed = state_assessment.state_changed

        # 2. Evidence extraction
        evidence_coverage = evidence_snapshot.coverage_ratio
        anomaly_count = evidence_snapshot.anomaly_count
        anomalous_parameters = list(evidence_snapshot.anomalous_parameters)

        # 3. Extract temporal trends from existing features
        rising_parameters: list[ParameterType] = []
        falling_parameters: list[ParameterType] = []
        stable_parameters: list[ParameterType] = []

        canonical_feature_pairs = [
            (ParameterType.RAINFALL, evidence_snapshot.rainfall_feature),
            (ParameterType.WATER_LEVEL, evidence_snapshot.water_level_feature),
            (ParameterType.SOIL_MOISTURE, evidence_snapshot.soil_moisture_feature),
        ]

        for param, feature in canonical_feature_pairs:
            if feature is not None:
                if feature.trend_direction == TrendDirection.RISING:
                    rising_parameters.append(param)
                elif feature.trend_direction == TrendDirection.FALLING:
                    falling_parameters.append(param)
                elif feature.trend_direction == TrendDirection.STABLE:
                    stable_parameters.append(param)

        # 4. RAI extraction (copy existing values, no recalculation)
        rai_score = rai_assessment.rai_score if rai_assessment is not None else None
        rai_confidence = rai_assessment.confidence if rai_assessment is not None else None

        # 5. AWE extraction (copy existing values, no recalculation)
        if awe_assessment is not None:
            awe_status = (
                awe_assessment.status.value
                if isinstance(awe_assessment.status, Enum)
                else str(awe_assessment.status)
            )
            awe_estimated_minutes = awe_assessment.estimated_window_minutes
        else:
            awe_status = None
            awe_estimated_minutes = None

        # 6. Primary rationale preservation / synthesis
        if state_assessment.supporting_reasons:
            if len(state_assessment.supporting_reasons) == 1:
                primary_rationale = state_assessment.supporting_reasons[0]
            else:
                primary_rationale = "; ".join(state_assessment.supporting_reasons)
        else:
            if state == StateLevel.S0:
                primary_rationale = (
                    "All monitored telemetry channels exhibit normal, stable, or receding baseline behavior."
                )
            elif state_changed:
                if previous_state is not None:
                    primary_rationale = (
                        f"State transitioned from {previous_state.value} to {state.value} "
                        "based on the existing multi-sensor evidence assessment."
                    )
                else:
                    primary_rationale = (
                        f"Initial state evaluated as {state.value} "
                        "based on the existing multi-sensor evidence assessment."
                    )
            else:
                primary_rationale = (
                    f"State remained {state.value} because the existing evidence "
                    "assessment did not satisfy a state transition condition."
                )

        # 7. Explanation factors generation
        factors: list[ExplanationFactor] = []

        # Factor 1: Evidence Coverage
        coverage_desc = (
            "All three canonical telemetry parameters are available."
            if evidence_coverage == 1.0
            else f"{len(evidence_snapshot.available_parameters)} of 3 canonical telemetry parameters are available."
        )
        factors.append(
            ExplanationFactor(
                factor="evidence_coverage",
                value=f"{evidence_coverage:.2f}",
                description=coverage_desc,
            )
        )

        # Factor 2: State Transition
        if previous_state is not None:
            transition_str = f"{previous_state.value} -> {state.value}"
            if state_changed:
                transition_desc = (
                    f"Existing state assessment records a transition from "
                    f"{previous_state.value} to {state.value}."
                )
            else:
                transition_desc = (
                    f"Existing state assessment records state remaining at {state.value}."
                )
        else:
            transition_str = f"Initial -> {state.value}"
            transition_desc = (
                f"Existing state assessment records initial evaluation into state {state.value}."
            )

        factors.append(
            ExplanationFactor(
                factor="state_transition",
                value=transition_str,
                description=transition_desc,
            )
        )

        # Factor 3: Anomaly Channels
        anomaly_str = (
            ", ".join(p.value for p in anomalous_parameters)
            if anomalous_parameters
            else "none"
        )
        anomaly_desc = (
            f"Existing anomaly assessments identify {anomaly_str} as anomalous "
            f"({anomaly_count} total anomalous samples)."
            if anomalous_parameters
            else "No anomalous parameters identified in existing anomaly assessments."
        )
        factors.append(
            ExplanationFactor(
                factor="anomaly_channels",
                value=anomaly_str,
                description=anomaly_desc,
            )
        )

        # Factor 4: Rising Channels
        rising_str = (
            ", ".join(p.value for p in rising_parameters)
            if rising_parameters
            else "none"
        )
        rising_desc = (
            f"Existing temporal features identify rising behavior in {rising_str}."
            if rising_parameters
            else "No parameters currently exhibit a rising trend."
        )
        factors.append(
            ExplanationFactor(
                factor="rising_channels",
                value=rising_str,
                description=rising_desc,
            )
        )

        # Factor 5: Falling Channels (if present)
        if falling_parameters:
            falling_str = ", ".join(p.value for p in falling_parameters)
            factors.append(
                ExplanationFactor(
                    factor="falling_channels",
                    value=falling_str,
                    description=f"Existing temporal features identify falling behavior in {falling_str}.",
                )
            )

        # Factor 6: Stable Channels (if present)
        if stable_parameters:
            stable_str = ", ".join(p.value for p in stable_parameters)
            factors.append(
                ExplanationFactor(
                    factor="stable_channels",
                    value=stable_str,
                    description=f"Existing temporal features identify stable behavior in {stable_str}.",
                )
            )

        # Factor 7+: Parameter-specific trend factors
        for param, feature in canonical_feature_pairs:
            if feature is not None:
                param_label = param.value.replace("_", " ").capitalize()
                factors.append(
                    ExplanationFactor(
                        factor=f"{param.value}_trend",
                        value=feature.trend_direction.value,
                        description=f"{param_label} values show a {feature.trend_direction.value.lower()} temporal trend.",
                    )
                )

        # Factor: RAI (if present)
        if rai_assessment is not None:
            factors.append(
                ExplanationFactor(
                    factor="rai_score",
                    value=f"{rai_assessment.rai_score:.4f}",
                    description=(
                        f"Existing synthetic prototype RAI score is {rai_assessment.rai_score:.4f} "
                        f"with confidence {rai_assessment.confidence:.2f}."
                    ),
                )
            )

        # Factor: AWE (if present)
        if awe_assessment is not None:
            factors.append(
                ExplanationFactor(
                    factor="awe_status",
                    value=awe_status or "NONE",
                    description=f"Existing synthetic Action Window Estimation status is {awe_status}.",
                )
            )
            if awe_assessment.estimated_window_minutes is not None:
                factors.append(
                    ExplanationFactor(
                        factor="awe_window",
                        value=f"{awe_assessment.estimated_window_minutes:.2f} min",
                        description=(
                            f"Existing synthetic action window estimated duration is "
                            f"{awe_assessment.estimated_window_minutes:.2f} minutes."
                        ),
                    )
                )

        # 8. Evidence trace
        trace = EvidenceTrace(
            observation_ids=list(observation_ids) if observation_ids is not None else [],
            parameters=list(evidence_snapshot.available_parameters),
            anomaly_count=anomaly_count,
            coverage_ratio=evidence_coverage,
        )

        return DecisionExplanation(
            site_id=site_id,
            disaster_type=disaster_type,
            timestamp=timestamp,
            state=state,
            previous_state=previous_state,
            state_changed=state_changed,
            evidence_coverage=evidence_coverage,
            anomaly_count=anomaly_count,
            anomalous_parameters=anomalous_parameters,
            rising_parameters=rising_parameters,
            falling_parameters=falling_parameters,
            stable_parameters=stable_parameters,
            rai_score=rai_score,
            rai_confidence=rai_confidence,
            awe_status=awe_status,
            awe_estimated_minutes=awe_estimated_minutes,
            primary_rationale=primary_rationale,
            factors=factors,
            trace=trace,
            created_at=now,
        )
