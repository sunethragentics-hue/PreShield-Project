"""Learning eligibility evaluator for continuous adaptive baselines.

Architectural Rules:
- Conservative learning gatekeeper.
- Rejects INVALID and DEGRADED observations.
- Rejects ANOMALOUS observations and those lacking normality verification.
- Pure Python/Pydantic; zero database or network dependencies.
"""

from datetime import datetime, timezone

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.learning.models import LearningDecision, LearningEligibility
from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityStatus


class LearningEligibilityEvaluator:
    """Evaluates whether an observation satisfies conservative baseline learning criteria."""

    def __init__(self, allow_quality_only: bool = False) -> None:
        """Initialize eligibility evaluator.

        Args:
            allow_quality_only: If True, allows valid observations without anomaly assessments
                                to be learned. Defaults to False (strict normality enforcement).
        """
        self.allow_quality_only = allow_quality_only

    def evaluate(
        self,
        observation: Observation,
        anomaly_assessment: AnomalyAssessment | None = None,
        expected_site_id: str | None = None,
        expected_parameter: ParameterType | None = None,
        previous_timestamp: datetime | None = None,
    ) -> LearningDecision:
        """Evaluate an observation for baseline learning eligibility.

        Args:
            observation: Candidate Canonical Observation.
            anomaly_assessment: Optional evaluated AnomalyAssessment for this observation.
            expected_site_id: Optional expected monitoring site identifier.
            expected_parameter: Optional expected hazard parameter.
            previous_timestamp: Optional latest learned observation timestamp for sequencing.

        Returns:
            LearningDecision detailing ELIGIBLE or specific REJECTED_* status.
        """
        now = datetime.now(timezone.utc)
        obs_id = observation.observation_id
        site_id = observation.site_id
        param = observation.parameter

        # 1. Quality Check
        quality = QualityEvaluator.evaluate(observation)
        if quality.status == QualityStatus.INVALID:
            reasons = "; ".join(quality.reasons) if quality.reasons else "Structural or value invalidity"
            return LearningDecision(
                observation_id=obs_id,
                site_id=site_id,
                parameter=param,
                decision=LearningEligibility.REJECTED_QUALITY,
                reason=f"Observation failed data quality check (INVALID): {reasons}",
                evaluated_at=now,
            )

        if quality.status == QualityStatus.DEGRADED:
            reasons = "; ".join(quality.reasons) if quality.reasons else "Quality score below 0.80"
            return LearningDecision(
                observation_id=obs_id,
                site_id=site_id,
                parameter=param,
                decision=LearningEligibility.REJECTED_QUALITY,
                reason=f"Observation data quality degraded: {reasons}",
                evaluated_at=now,
            )

        # 2. Parameter Match Check
        if expected_parameter is not None and param != expected_parameter:
            return LearningDecision(
                observation_id=obs_id,
                site_id=site_id,
                parameter=param,
                decision=LearningEligibility.REJECTED_PARAMETER,
                reason=f"Parameter mismatch: expected {expected_parameter.value}, got {param.value}",
                evaluated_at=now,
            )

        # 3. Site Match Check
        if expected_site_id is not None and site_id != expected_site_id:
            return LearningDecision(
                observation_id=obs_id,
                site_id=site_id,
                parameter=param,
                decision=LearningEligibility.REJECTED_SITE,
                reason=f"Site mismatch: expected '{expected_site_id}', got '{site_id}'",
                evaluated_at=now,
            )

        # 4. Chronological Sequencing Check
        if previous_timestamp is not None and observation.timestamp <= previous_timestamp:
            return LearningDecision(
                observation_id=obs_id,
                site_id=site_id,
                parameter=param,
                decision=LearningEligibility.REJECTED_TIMESTAMP,
                reason=(
                    f"Observation timestamp ({observation.timestamp.isoformat()}) "
                    f"does not advance beyond previous timestamp ({previous_timestamp.isoformat()})"
                ),
                evaluated_at=now,
            )

        # 5. Anomaly / Normality Verification Check
        if anomaly_assessment is not None:
            if anomaly_assessment.status == AnomalyStatus.ANOMALOUS:
                return LearningDecision(
                    observation_id=obs_id,
                    site_id=site_id,
                    parameter=param,
                    decision=LearningEligibility.REJECTED_ANOMALY,
                    reason=(
                        f"Observation classified as ANOMALOUS (deviation {anomaly_assessment.deviation}); "
                        "excluded from baseline learning to prevent baseline drift."
                    ),
                    evaluated_at=now,
                )
            if anomaly_assessment.status == AnomalyStatus.INSUFFICIENT_QUALITY:
                return LearningDecision(
                    observation_id=obs_id,
                    site_id=site_id,
                    parameter=param,
                    decision=LearningEligibility.REJECTED_QUALITY,
                    reason="Anomaly evaluation indicated insufficient data quality.",
                    evaluated_at=now,
                )
            if anomaly_assessment.status == AnomalyStatus.INSUFFICIENT_BASELINE:
                return LearningDecision(
                    observation_id=obs_id,
                    site_id=site_id,
                    parameter=param,
                    decision=LearningEligibility.REJECTED_ANOMALY,
                    reason="Anomaly evaluation could not establish normality due to insufficient baseline.",
                    evaluated_at=now,
                )
            # NORMAL status passes
        else:
            if not self.allow_quality_only:
                return LearningDecision(
                    observation_id=obs_id,
                    site_id=site_id,
                    parameter=param,
                    decision=LearningEligibility.REJECTED_ANOMALY,
                    reason="Missing anomaly assessment; normality verification required for baseline learning.",
                    evaluated_at=now,
                )

        # 6. Eligible
        return LearningDecision(
            observation_id=obs_id,
            site_id=site_id,
            parameter=param,
            decision=LearningEligibility.ELIGIBLE,
            reason="Observation is valid, verified normal, and satisfies all learning criteria.",
            evaluated_at=now,
        )
