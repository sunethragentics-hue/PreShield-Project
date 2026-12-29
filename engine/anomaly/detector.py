"""Pure analytical baseline deviation and anomaly detection engine.

This module evaluates canonical observations against established historical baseline
profiles using statistical deviation (z-score).

Architectural Rules:
- Pure computational module with zero database, network, framework, or simulator dependencies.
- Operates strictly on Canonical Observation and BaselineProfile models.
- Emits mathematical deviations against a synthetic prototype threshold (default z = 2.0).
- Zero flood prediction, hazard state (S0-S5), confidence scoring, or risk assessment logic.
"""

from datetime import datetime, timezone
import math
from typing import Final

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.baseline.models import BaselineProfile
from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityStatus

# Default synthetic prototype threshold (NOT a real-world flood threshold)
DEFAULT_ANOMALY_Z_THRESHOLD: Final[float] = 2.0


class AnomalyDetector:
    """Pure analytical detector determining statistical departure from historical baselines.

    Important Prototype Boundary:
    The z-score threshold used in this engine is a synthetic prototype parameter and
    is NOT a real-world flood threshold. This module measures statistical deviation
    only and does not forecast floods, disaster states, or action windows.
    """

    def __init__(self, anomaly_z_threshold: float = DEFAULT_ANOMALY_Z_THRESHOLD) -> None:
        """Initialize detector with a configurable synthetic anomaly threshold.

        Args:
            anomaly_z_threshold: Absolute z-score cutoff for ANOMALOUS classification.
        """
        if anomaly_z_threshold <= 0.0 or not math.isfinite(anomaly_z_threshold):
            raise ValueError("anomaly_z_threshold must be a positive finite float")
        self.anomaly_z_threshold = anomaly_z_threshold

    def detect(
        self,
        observation: Observation,
        baseline: BaselineProfile | None,
    ) -> AnomalyAssessment:
        """Evaluate an observation against a baseline profile.

        Args:
            observation: Canonical Observation instance.
            baseline: BaselineProfile for the corresponding site and parameter, or None.

        Returns:
            AnomalyAssessment indicating statistical status and deviation metrics.
        """
        now = datetime.now(timezone.utc)

        # 1. Quality evaluation gate: ensure observation is technically valid
        quality = QualityEvaluator.evaluate(observation)
        if quality.status == QualityStatus.INVALID:
            reasons = [f"Observation failed data quality check: {r}" for r in quality.reasons]
            if not reasons:
                reasons = ["Observation structurally invalid for analytical comparison."]
            return AnomalyAssessment(
                observation_id=observation.observation_id,
                site_id=observation.site_id,
                parameter=observation.parameter,
                status=AnomalyStatus.INSUFFICIENT_QUALITY,
                value=observation.value,
                evaluated_at=now,
                reasons=reasons,
            )

        if quality.status == QualityStatus.DEGRADED:
            reasons = [f"Observation has degraded quality/reliability: {r}" for r in quality.reasons]
            return AnomalyAssessment(
                observation_id=observation.observation_id,
                site_id=observation.site_id,
                parameter=observation.parameter,
                status=AnomalyStatus.INSUFFICIENT_QUALITY,
                value=observation.value,
                evaluated_at=now,
                reasons=reasons,
            )

        # 2. Baseline validation gate
        if baseline is None:
            return AnomalyAssessment(
                observation_id=observation.observation_id,
                site_id=observation.site_id,
                parameter=observation.parameter,
                status=AnomalyStatus.INSUFFICIENT_BASELINE,
                value=observation.value,
                evaluated_at=now,
                reasons=["No matching baseline profile provided for comparison."],
            )

        # Verify site matching
        if observation.site_id != baseline.site_id:
            return AnomalyAssessment(
                observation_id=observation.observation_id,
                site_id=observation.site_id,
                parameter=observation.parameter,
                status=AnomalyStatus.INSUFFICIENT_BASELINE,
                value=observation.value,
                baseline_mean=baseline.mean,
                baseline_standard_deviation=baseline.standard_deviation,
                evaluated_at=now,
                reasons=[
                    f"Site mismatch: observation site '{observation.site_id}' != "
                    f"baseline site '{baseline.site_id}'."
                ],
            )

        # Verify parameter matching
        if observation.parameter != baseline.parameter:
            return AnomalyAssessment(
                observation_id=observation.observation_id,
                site_id=observation.site_id,
                parameter=observation.parameter,
                status=AnomalyStatus.INSUFFICIENT_BASELINE,
                value=observation.value,
                baseline_mean=baseline.mean,
                baseline_standard_deviation=baseline.standard_deviation,
                evaluated_at=now,
                reasons=[
                    f"Parameter mismatch: observation parameter '{observation.parameter.value}' != "
                    f"baseline parameter '{baseline.parameter.value}'."
                ],
            )

        # Validate statistical viability of baseline profile
        baseline_errors: list[str] = []
        if baseline.sample_count <= 0:
            baseline_errors.append("Baseline sample count must be greater than 0.")
        if not math.isfinite(baseline.mean):
            baseline_errors.append("Baseline mean is non-finite.")
        if not math.isfinite(baseline.standard_deviation) or baseline.standard_deviation < 0.0:
            baseline_errors.append("Baseline standard deviation is non-finite or negative.")
        if not math.isfinite(baseline.minimum) or not math.isfinite(baseline.maximum):
            baseline_errors.append("Baseline minimum or maximum value is non-finite.")

        if baseline_errors:
            return AnomalyAssessment(
                observation_id=observation.observation_id,
                site_id=observation.site_id,
                parameter=observation.parameter,
                status=AnomalyStatus.INSUFFICIENT_BASELINE,
                value=observation.value,
                baseline_mean=baseline.mean if math.isfinite(baseline.mean) else None,
                baseline_standard_deviation=baseline.standard_deviation
                if math.isfinite(baseline.standard_deviation)
                else None,
                evaluated_at=now,
                reasons=baseline_errors,
            )

        # 3. Statistical deviation calculation
        deviation = observation.value - baseline.mean
        reasons: list[str] = []

        # Zero standard deviation handling
        if baseline.standard_deviation == 0.0:
            if observation.value == baseline.mean:
                status = AnomalyStatus.NORMAL
                z_score = 0.0
                reasons.append(
                    "Baseline standard deviation is zero; observation exactly equals baseline mean."
                )
            else:
                status = AnomalyStatus.ANOMALOUS
                z_score = None
                reasons.append(
                    f"Baseline standard deviation is zero; observation value {observation.value} "
                    f"deviates ({deviation:+.4f}) from zero-variance baseline mean {baseline.mean}."
                )
        else:
            # Non-zero standard deviation: calculate standardized z-score
            z_score = deviation / baseline.standard_deviation
            abs_z = abs(z_score)

            if abs_z >= self.anomaly_z_threshold:
                status = AnomalyStatus.ANOMALOUS
                reasons.append(
                    f"Absolute z-score {abs_z:.4f} meets or exceeds synthetic prototype "
                    f"threshold {self.anomaly_z_threshold:.4f} (deviation: {deviation:+.4f})."
                )
            else:
                status = AnomalyStatus.NORMAL
                reasons.append(
                    f"Absolute z-score {abs_z:.4f} is within synthetic prototype "
                    f"threshold {self.anomaly_z_threshold:.4f} (deviation: {deviation:+.4f})."
                )

        return AnomalyAssessment(
            observation_id=observation.observation_id,
            site_id=observation.site_id,
            parameter=observation.parameter,
            status=status,
            value=observation.value,
            baseline_mean=baseline.mean,
            baseline_standard_deviation=baseline.standard_deviation,
            deviation=deviation,
            z_score=z_score,
            evaluated_at=now,
            reasons=reasons,
        )

    def detect_batch(
        self,
        observations: list[Observation],
        baselines: list[BaselineProfile],
    ) -> list[AnomalyAssessment]:
        """Evaluate a collection of observations against a collection of baseline profiles.

        Matches each observation to its corresponding baseline by (site_id, parameter)
        regardless of array order.

        Args:
            observations: List of Canonical Observation instances.
            baselines: List of BaselineProfile instances.

        Returns:
            List of AnomalyAssessment instances corresponding to the input observations.
        """
        # Index baselines by (site_id, parameter)
        baseline_map: dict[tuple[str, ParameterType], BaselineProfile] = {
            (b.site_id, b.parameter): b for b in baselines
        }

        assessments: list[AnomalyAssessment] = []
        for obs in observations:
            matched_baseline = baseline_map.get((obs.site_id, obs.parameter))
            assessments.append(self.detect(obs, matched_baseline))

        return assessments
