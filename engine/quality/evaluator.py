"""Pure analytical data quality evaluator for Canonical Observations."""

from datetime import datetime, timezone
import math
from typing import Final
from backend.app.models.observation import Observation, ParameterType
from engine.quality.models import QualityAssessment, QualityStatus

# Canonical parameter-to-expected-unit mapping
VALID_PARAMETER_UNITS: Final[dict[ParameterType, str]] = {
    ParameterType.RAINFALL: "mm/hr",
    ParameterType.WATER_LEVEL: "m",
    ParameterType.SOIL_MOISTURE: "%",
    ParameterType.GROUND_TILT: "deg",
    ParameterType.GROUND_DISPLACEMENT: "mm",
    ParameterType.GROUND_ACCELERATION: "g",
    ParameterType.SEISMIC_VIBRATION: "mm/s",
}

# Quality score thresholds for VALID vs DEGRADED status
VALID_SCORE_THRESHOLD: Final[float] = 0.80


class QualityEvaluator:
    """Pure analytical evaluator determining technical data hygiene of observations.

    Architectural Rules:
    - Pure computational module with zero database or network dependencies.
    - Operates strictly on Canonical Observation models.
    - Evaluates technical hygiene only; produces NO hazard or risk classifications.
    - Zero simulator-specific logic or branches.
    """

    @classmethod
    def evaluate(cls, observation: Observation) -> QualityAssessment:
        """Evaluate a single observation against structural and quality hygiene rules.

        Args:
            observation: Canonical Observation instance.

        Returns:
            QualityAssessment detailing status (VALID, DEGRADED, INVALID) and findings.
        """
        invalid_reasons: list[str] = []
        degraded_reasons: list[str] = []

        # Rule A: quality_score in [0.0, 1.0]
        if not (0.0 <= observation.quality_score <= 1.0) or not math.isfinite(observation.quality_score):
            invalid_reasons.append(
                f"quality_score {observation.quality_score} out of bounds [0.0, 1.0]"
            )

        # Rule B: reliability_score in [0.0, 1.0]
        if not (0.0 <= observation.reliability_score <= 1.0) or not math.isfinite(observation.reliability_score):
            invalid_reasons.append(
                f"reliability_score {observation.reliability_score} out of bounds [0.0, 1.0]"
            )

        # Rule C: value must be finite
        if not math.isfinite(observation.value):
            invalid_reasons.append(f"value {observation.value} is non-finite (NaN or Inf)")

        # Rule D: timestamp must be a valid datetime
        if not isinstance(observation.timestamp, datetime):
            invalid_reasons.append("timestamp must be a valid datetime instance")

        # Rule E & F: Supported parameter and parameter-unit consistency
        expected_unit = VALID_PARAMETER_UNITS.get(observation.parameter)
        if expected_unit is None:
            invalid_reasons.append(f"Unsupported parameter '{observation.parameter}'")
        elif observation.unit != expected_unit:
            invalid_reasons.append(
                f"Unit mismatch for parameter '{observation.parameter.value}': "
                f"expected '{expected_unit}', got '{observation.unit}'"
            )

        # Rule G: Coordinate bounds if present
        if observation.latitude is not None:
            if not math.isfinite(observation.latitude) or not (-90.0 <= observation.latitude <= 90.0):
                invalid_reasons.append(f"latitude {observation.latitude} out of bounds [-90.0, 90.0]")

        if observation.longitude is not None:
            if not math.isfinite(observation.longitude) or not (-180.0 <= observation.longitude <= 180.0):
                invalid_reasons.append(f"longitude {observation.longitude} out of bounds [-180.0, 180.0]")

        # Rule H: sensor_id may be None for aggregate stations (explicitly accepted)

        # Check for structural invalidity
        if invalid_reasons:
            return QualityAssessment(
                observation_id=observation.observation_id,
                status=QualityStatus.INVALID,
                reasons=invalid_reasons,
                evaluated_at=datetime.now(timezone.utc),
            )

        # Check for degraded quality/reliability threshold (< 0.80)
        if observation.quality_score < VALID_SCORE_THRESHOLD:
            degraded_reasons.append(
                f"quality_score {observation.quality_score:.2f} is below valid threshold ({VALID_SCORE_THRESHOLD:.2f})"
            )
        if observation.reliability_score < VALID_SCORE_THRESHOLD:
            degraded_reasons.append(
                f"reliability_score {observation.reliability_score:.2f} is below valid threshold ({VALID_SCORE_THRESHOLD:.2f})"
            )

        if degraded_reasons:
            return QualityAssessment(
                observation_id=observation.observation_id,
                status=QualityStatus.DEGRADED,
                reasons=degraded_reasons,
                evaluated_at=datetime.now(timezone.utc),
            )

        # All structural and quality criteria met
        return QualityAssessment(
            observation_id=observation.observation_id,
            status=QualityStatus.VALID,
            reasons=[],
            evaluated_at=datetime.now(timezone.utc),
        )

    @classmethod
    def evaluate_batch(cls, observations: list[Observation]) -> list[QualityAssessment]:
        """Evaluate a batch of canonical observations.

        Args:
            observations: List of Canonical Observation instances.

        Returns:
            List of QualityAssessment objects corresponding to each observation.
        """
        return [cls.evaluate(obs) for obs in observations]

    @classmethod
    def filter_valid(cls, observations: list[Observation]) -> list[Observation]:
        """Filter a collection of observations, returning only those meeting VALID criteria.

        Args:
            observations: List of Canonical Observation instances.

        Returns:
            Sub-list containing only observations evaluated as QualityStatus.VALID.
        """
        valid_observations: list[Observation] = []
        for obs in observations:
            assessment = cls.evaluate(obs)
            if assessment.status == QualityStatus.VALID:
                valid_observations.append(obs)
        return valid_observations
