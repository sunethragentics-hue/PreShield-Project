"""Pure analytical multi-sensor evidence aggregation engine.

Aggregates temporal features across the three canonical physical hazard parameters
(rainfall, water_level, soil_moisture) into an integrated EvidenceSnapshot.

Architectural Rules:
- Pure computational module with zero database, network, framework, or simulator dependencies.
- Operates strictly on Canonical Observation, TemporalFeature, and AnomalyAssessment models.
- Conflicting sensor patterns remain purely descriptive; produces NO conflict scores,
  disaster state (S0-S5) classifications, flood risks, or alert recommendations.
"""

from datetime import datetime, timezone
from typing import Final

from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.observation import Observation, ParameterType
from engine.anomaly.models import AnomalyAssessment
from engine.features.models import TemporalFeature
from engine.features.temporal import TemporalFeatureBuilder

# Canonical parameter evaluation order
CANONICAL_PARAMETERS: Final[list[ParameterType]] = [
    ParameterType.RAINFALL,
    ParameterType.WATER_LEVEL,
    ParameterType.SOIL_MOISTURE,
]


class EvidenceSnapshot(BaseModel):
    """Integrated multi-sensor evidence snapshot for a site at a given moment in time.

    Architectural Boundary:
    Preserves multi-parameter telemetry context. Does NOT evaluate risk, hazard state,
    disaster escalation, or action windows.
    """

    site_id: str = Field(..., min_length=1, description="Monitoring site code.")
    timestamp: datetime = Field(..., description="UTC evaluation timestamp.")
    rainfall_feature: TemporalFeature | None = Field(
        default=None,
        description="Temporal feature metrics for rainfall, or None if sensor data is unavailable.",
    )
    water_level_feature: TemporalFeature | None = Field(
        default=None,
        description="Temporal feature metrics for water level, or None if sensor data is unavailable.",
    )
    soil_moisture_feature: TemporalFeature | None = Field(
        default=None,
        description="Temporal feature metrics for soil moisture, or None if sensor data is unavailable.",
    )
    available_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of parameters having valid observation samples, in canonical order.",
    )
    missing_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of parameters lacking valid observation samples, in canonical order.",
    )
    coverage_ratio: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of supported parameters available (len(available_parameters) / 3).",
    )
    anomaly_count: int = Field(
        default=0,
        ge=0,
        description="Total count of anomalous valid observations across all available parameters.",
    )
    anomalous_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of available parameters exhibiting at least one anomalous observation.",
    )
    computed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the evidence snapshot was synthesized.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class EvidenceAggregator:
    """Pure analytical aggregator synthesizing multi-sensor temporal evidence."""

    def __init__(self, feature_builder: TemporalFeatureBuilder | None = None) -> None:
        """Initialize the evidence aggregator.

        Args:
            feature_builder: Optional TemporalFeatureBuilder instance.
        """
        self.feature_builder = feature_builder or TemporalFeatureBuilder()

    def aggregate(
        self,
        observations: list[Observation],
        anomaly_assessments: list[AnomalyAssessment] | None,
        site_id: str,
        timestamp: datetime,
        start_time: datetime | None = None,
    ) -> EvidenceSnapshot:
        """Aggregate multi-sensor temporal features into an integrated EvidenceSnapshot.

        Args:
            observations: Collection of Canonical Observation instances.
            anomaly_assessments: Optional list of AnomalyAssessment instances.
            site_id: Monitoring site identifier.
            timestamp: Target evaluation timestamp (end of temporal window).
            start_time: Optional start timestamp for the evaluation window. If omitted,
                        uses the earliest observation timestamp for the site up to `timestamp`.

        Returns:
            EvidenceSnapshot detailing available features, coverage, and anomalies.
        """
        now = datetime.now(timezone.utc)

        # Determine effective window start time if not provided
        if start_time is None:
            site_timestamps = [
                obs.timestamp
                for obs in observations
                if obs.site_id == site_id and obs.timestamp <= timestamp
            ]
            window_start = min(site_timestamps) if site_timestamps else timestamp
        else:
            window_start = start_time

        available_parameters: list[ParameterType] = []
        missing_parameters: list[ParameterType] = []
        anomalous_parameters: list[ParameterType] = []

        rainfall_feature: TemporalFeature | None = None
        water_level_feature: TemporalFeature | None = None
        soil_moisture_feature: TemporalFeature | None = None

        feature_map: dict[ParameterType, TemporalFeature | None] = {}

        # Evaluate each canonical parameter in fixed order: rainfall, water_level, soil_moisture
        for param in CANONICAL_PARAMETERS:
            feature = self.feature_builder.build(
                observations=observations,
                anomaly_assessments=anomaly_assessments,
                site_id=site_id,
                parameter=param,
                start_time=window_start,
                end_time=timestamp,
            )

            if feature.sample_count == 0:
                feature_map[param] = None
                missing_parameters.append(param)
            else:
                feature_map[param] = feature
                available_parameters.append(param)
                if feature.anomaly_count > 0:
                    anomalous_parameters.append(param)

        rainfall_feature = feature_map[ParameterType.RAINFALL]
        water_level_feature = feature_map[ParameterType.WATER_LEVEL]
        soil_moisture_feature = feature_map[ParameterType.SOIL_MOISTURE]

        coverage_ratio = len(available_parameters) / float(len(CANONICAL_PARAMETERS))
        total_anomalies = sum(
            f.anomaly_count
            for f in [rainfall_feature, water_level_feature, soil_moisture_feature]
            if f is not None
        )

        return EvidenceSnapshot(
            site_id=site_id,
            timestamp=timestamp,
            rainfall_feature=rainfall_feature,
            water_level_feature=water_level_feature,
            soil_moisture_feature=soil_moisture_feature,
            available_parameters=available_parameters,
            missing_parameters=missing_parameters,
            coverage_ratio=coverage_ratio,
            anomaly_count=total_anomalies,
            anomalous_parameters=anomalous_parameters,
            computed_at=now,
        )
