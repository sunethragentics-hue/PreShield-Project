"""Baseline proposal builder for controlled continuous learning.

Architectural Rules:
- Assembles candidate observations into a deterministic BaselineUpdateProposal.
- Filters by site and parameter; sorts chronologically.
- Enforces learning eligibility (rejects degraded, invalid, anomalous, or out-of-order data).
- Leaves proposal in PROPOSED status for independent approval validation.
"""

from datetime import datetime, timezone
from uuid import UUID

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment
from engine.baseline.models import BaselineProfile
from engine.learning.eligibility import LearningEligibilityEvaluator
from engine.learning.incremental import IncrementalBaselineCalculator
from engine.learning.models import (
    BaselineStatistics,
    BaselineUpdateProposal,
    BaselineVersion,
    LearningEligibility,
)


class BaselineProposalBuilder:
    """Constructs auditable baseline update proposals from candidate observations."""

    def __init__(
        self,
        evaluator: LearningEligibilityEvaluator | None = None,
        calculator: IncrementalBaselineCalculator | None = None,
    ) -> None:
        """Initialize builder with eligibility evaluator and incremental calculator."""
        self.evaluator = evaluator or LearningEligibilityEvaluator()
        self.calculator = calculator or IncrementalBaselineCalculator()

    def build(
        self,
        existing_baseline: BaselineProfile | BaselineVersion | BaselineStatistics | None,
        observations: list[Observation],
        anomaly_assessments: list[AnomalyAssessment] | None,
        site_id: str,
        parameter: ParameterType,
    ) -> BaselineUpdateProposal:
        """Evaluate candidate observations and generate a baseline update proposal.

        Args:
            existing_baseline: Current baseline distribution (Profile, Version, or Statistics), or None.
            observations: List of candidate Canonical Observations.
            anomaly_assessments: Optional anomaly detection assessments for candidate observations.
            site_id: Target monitoring site code.
            parameter: Target hazard parameter.

        Returns:
            BaselineUpdateProposal with status PROPOSED (if eligible data exists) or REJECTED.
        """
        now = datetime.now(timezone.utc)

        # 1. Extract previous statistics
        if isinstance(existing_baseline, BaselineVersion):
            prev_stats = existing_baseline.statistics
        elif isinstance(existing_baseline, BaselineProfile):
            prev_stats = BaselineStatistics(
                sample_count=existing_baseline.sample_count,
                mean=existing_baseline.mean,
                standard_deviation=existing_baseline.standard_deviation,
                minimum=existing_baseline.minimum,
                maximum=existing_baseline.maximum,
            )
        elif isinstance(existing_baseline, BaselineStatistics):
            prev_stats = existing_baseline
        else:
            prev_stats = BaselineStatistics(
                sample_count=0,
                mean=0.0,
                standard_deviation=0.0,
                minimum=0.0,
                maximum=0.0,
            )

        # 2. Filter observations by site and parameter
        matched_observations = [
            obs for obs in observations
            if obs.site_id == site_id and obs.parameter == parameter
        ]

        # 3. Sort chronologically
        matched_observations.sort(key=lambda o: o.timestamp)

        # 4. Map anomaly assessments by observation_id
        anomaly_map: dict[UUID, AnomalyAssessment] = {}
        if anomaly_assessments:
            for assessment in anomaly_assessments:
                anomaly_map[assessment.observation_id] = assessment

        # 5. Evaluate eligibility for each observation
        eligible_values: list[float] = []
        eligible_ids: list[UUID] = []
        last_timestamp: datetime | None = None

        for obs in matched_observations:
            decision = self.evaluator.evaluate(
                observation=obs,
                anomaly_assessment=anomaly_map.get(obs.observation_id),
                expected_site_id=site_id,
                expected_parameter=parameter,
                previous_timestamp=last_timestamp,
            )

            if decision.decision == LearningEligibility.ELIGIBLE:
                eligible_values.append(obs.value)
                eligible_ids.append(obs.observation_id)
                last_timestamp = obs.timestamp

        # 6. Reject if zero observations were eligible
        if not eligible_values:
            return BaselineUpdateProposal(
                site_id=site_id,
                parameter=parameter,
                previous_sample_count=prev_stats.sample_count,
                added_sample_count=0,
                proposed_sample_count=prev_stats.sample_count,
                previous_statistics=prev_stats,
                proposed_statistics=prev_stats,
                source_observation_ids=[],
                created_at=now,
                status="REJECTED",
                rejection_reasons=["Zero eligible observations available for baseline update."],
            )

        # 7. Compute proposed statistics incrementally
        proposed_stats = self.calculator.update(
            existing_statistics=prev_stats,
            new_values=eligible_values,
        )

        return BaselineUpdateProposal(
            site_id=site_id,
            parameter=parameter,
            previous_sample_count=prev_stats.sample_count,
            added_sample_count=len(eligible_values),
            proposed_sample_count=proposed_stats.sample_count,
            previous_statistics=prev_stats,
            proposed_statistics=proposed_stats,
            source_observation_ids=eligible_ids,
            created_at=now,
            status="PROPOSED",
            rejection_reasons=[],
        )
