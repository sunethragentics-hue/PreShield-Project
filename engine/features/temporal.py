"""Pure analytical temporal feature extraction engine.

Computes statistical trend direction, rate of change, and anomaly ratios
over a specified observation time window.

Architectural Rules:
- Pure computational engine with zero database, network, framework, or simulator dependencies.
- Operates strictly on Canonical Observation and AnomalyAssessment models.
- Uses QualityEvaluator to filter strictly to QualityStatus.VALID observations.
- Excludes DEGRADED and INVALID telemetry from feature calculations.
"""

from datetime import datetime, timezone
import math
from typing import Final

from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment, AnomalyStatus
from engine.features.models import TemporalFeature, TrendDirection
from engine.quality.evaluator import QualityEvaluator
from engine.quality.models import QualityStatus

DEFAULT_TREND_TOLERANCE: Final[float] = 0.01


class TemporalFeatureBuilder:
    """Pure analytical builder extracting temporal metrics and trend directions."""

    def __init__(self, trend_tolerance: float = DEFAULT_TREND_TOLERANCE) -> None:
        """Initialize the temporal feature builder.

        Args:
            trend_tolerance: Threshold magnitude below which change is classified as STABLE.
        """
        if trend_tolerance < 0.0 or not math.isfinite(trend_tolerance):
            raise ValueError("trend_tolerance must be a non-negative finite float")
        self.trend_tolerance = trend_tolerance

    def build(
        self,
        observations: list[Observation],
        anomaly_assessments: list[AnomalyAssessment] | None,
        site_id: str,
        parameter: ParameterType,
        start_time: datetime,
        end_time: datetime,
    ) -> TemporalFeature:
        """Extract temporal features from observations within a defined time window.

        Args:
            observations: Collection of Canonical Observation instances.
            anomaly_assessments: Optional list of AnomalyAssessment instances.
            site_id: Monitoring site identifier.
            parameter: Target hazard parameter type.
            start_time: Window start timestamp (inclusive, UTC).
            end_time: Window end timestamp (inclusive, UTC).

        Returns:
            TemporalFeature containing descriptive statistical and trend metrics.
        """
        now = datetime.now(timezone.utc)

        # 1. Filter observations by site, parameter, and time window
        candidate_obs: list[Observation] = []
        for obs in observations:
            if obs.site_id == site_id and obs.parameter == parameter:
                if start_time <= obs.timestamp <= end_time:
                    candidate_obs.append(obs)

        # 2. Quality gate: retain strictly QualityStatus.VALID observations
        valid_obs: list[Observation] = []
        for obs in candidate_obs:
            assessment = QualityEvaluator.evaluate(obs)
            if assessment.status == QualityStatus.VALID:
                valid_obs.append(obs)

        # 3. Chronological sorting by timestamp ascending
        valid_obs.sort(key=lambda o: o.timestamp)
        sample_count = len(valid_obs)

        # 4. Anomaly integration: match by observation_id on valid observations
        anomalous_ids = {
            a.observation_id
            for a in (anomaly_assessments or [])
            if a.status == AnomalyStatus.ANOMALOUS
        }
        anomaly_count = sum(1 for obs in valid_obs if obs.observation_id in anomalous_ids)

        # 5. Handle empty dataset (sample_count == 0)
        if sample_count == 0:
            return TemporalFeature(
                site_id=site_id,
                parameter=parameter,
                window_start=start_time,
                window_end=end_time,
                sample_count=0,
                latest_value=None,
                first_value=None,
                mean=None,
                minimum=None,
                maximum=None,
                absolute_change=None,
                rate_of_change=None,
                trend_direction=TrendDirection.INSUFFICIENT_DATA,
                anomaly_count=0,
                anomaly_ratio=0.0,
                computed_at=now,
            )

        # 6. Handle single-observation dataset (sample_count == 1)
        if sample_count == 1:
            val = valid_obs[0].value
            return TemporalFeature(
                site_id=site_id,
                parameter=parameter,
                window_start=start_time,
                window_end=end_time,
                sample_count=1,
                latest_value=val,
                first_value=val,
                mean=val,
                minimum=val,
                maximum=val,
                absolute_change=None,
                rate_of_change=None,
                trend_direction=TrendDirection.INSUFFICIENT_DATA,
                anomaly_count=anomaly_count,
                anomaly_ratio=float(anomaly_count),
                computed_at=now,
            )

        # 7. Multi-sample calculation (sample_count >= 2)
        values = [obs.value for obs in valid_obs]
        first_value = values[0]
        latest_value = values[-1]
        mean_val = sum(values) / sample_count
        min_val = min(values)
        max_val = max(values)
        change = latest_value - first_value
        absolute_change = change

        # Trend direction classification using trend_tolerance
        if change > self.trend_tolerance:
            trend_direction = TrendDirection.RISING
        elif change < -self.trend_tolerance:
            trend_direction = TrendDirection.FALLING
        else:
            trend_direction = TrendDirection.STABLE

        # Rate of change per minute
        elapsed_seconds = (valid_obs[-1].timestamp - valid_obs[0].timestamp).total_seconds()
        elapsed_minutes = elapsed_seconds / 60.0
        if elapsed_minutes <= 0.0:
            rate_of_change = None
        else:
            rate_of_change = change / elapsed_minutes

        anomaly_ratio = anomaly_count / sample_count

        return TemporalFeature(
            site_id=site_id,
            parameter=parameter,
            window_start=start_time,
            window_end=end_time,
            sample_count=sample_count,
            latest_value=latest_value,
            first_value=first_value,
            mean=mean_val,
            minimum=min_val,
            maximum=max_val,
            absolute_change=absolute_change,
            rate_of_change=rate_of_change,
            trend_direction=trend_direction,
            anomaly_count=anomaly_count,
            anomaly_ratio=anomaly_ratio,
            computed_at=now,
        )

    def build_batch(
        self,
        observations: list[Observation],
        anomaly_assessments: list[AnomalyAssessment] | None,
        site_id: str,
        parameters: list[ParameterType],
        start_time: datetime,
        end_time: datetime,
    ) -> list[TemporalFeature]:
        """Extract temporal features for multiple parameters over the same time window.

        Args:
            observations: Collection of Canonical Observation instances.
            anomaly_assessments: Optional list of AnomalyAssessment instances.
            site_id: Monitoring site identifier.
            parameters: List of ParameterType to evaluate.
            start_time: Window start timestamp (inclusive, UTC).
            end_time: Window end timestamp (inclusive, UTC).

        Returns:
            List of TemporalFeature instances corresponding to requested parameters.
        """
        return [
            self.build(
                observations=observations,
                anomaly_assessments=anomaly_assessments,
                site_id=site_id,
                parameter=param,
                start_time=start_time,
                end_time=end_time,
            )
            for param in parameters
        ]
