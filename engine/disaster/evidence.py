"""Pure analytical multi-sensor disaster evidence aggregation engine.

Aggregates temporal features across disaster-specific monitored parameters into
an immutable DisasterEvidenceSnapshot.

Architectural Rules:
- Pure computational module with zero database, network, framework, or simulator dependencies.
- Operates strictly on existing Canonical Observation, TemporalFeature, and AnomalyAssessment models.
- Does NOT recalculate anomalies.
- Does NOT calculate risk scores, hazard scores, or probabilities.
- Frozen Pydantic models with extra="forbid".
"""

from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.observation import ParameterType
from engine.disaster.models import DisasterType
from engine.disaster.profiles import get_disaster_profile
from engine.features.models import TemporalFeature, TrendDirection


class DisasterEvidenceSnapshot(BaseModel):
    """Multi-sensor evidence snapshot tailored to a specific disaster monitoring profile.

    Architectural Boundary:
    Preserves multi-parameter telemetry context. Does NOT evaluate risk, hazard state,
    disaster escalation, or action windows.
    """

    disaster_type: DisasterType = Field(
        ...,
        description="Hazard disaster type evaluated (FLOOD, LANDSLIDE, EARTHQUAKE).",
    )
    site_id: str = Field(
        ...,
        min_length=1,
        description="Monitoring site code.",
    )
    timestamp: datetime = Field(
        ...,
        description="UTC evaluation timestamp representing the observation window boundary.",
    )
    available_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of parameters having valid observation samples, in profile order.",
    )
    missing_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of profile parameters lacking valid observation samples.",
    )
    coverage_ratio: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Fraction of supported profile parameters available (len(available) / len(supported)).",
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
    rising_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of available parameters exhibiting a RISING temporal trend.",
    )
    falling_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of available parameters exhibiting a FALLING temporal trend.",
    )
    stable_parameters: list[ParameterType] = Field(
        default_factory=list,
        description="List of available parameters exhibiting a STABLE temporal trend.",
    )
    features: dict[str, TemporalFeature] = Field(
        default_factory=dict,
        description="Dictionary mapping parameter string to its extracted TemporalFeature.",
    )
    computed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the evidence snapshot was synthesized.",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


def build_disaster_evidence(
    disaster_type: DisasterType,
    site_id: str,
    timestamp: datetime,
    features_by_param: dict[ParameterType, TemporalFeature],
) -> DisasterEvidenceSnapshot:
    """Aggregate precomputed TemporalFeature instances for a disaster profile into an evidence snapshot.

    Args:
        disaster_type: Target DisasterType.
        site_id: Monitoring site identifier.
        timestamp: Evaluation timestamp (UTC).
        features_by_param: Mapping of ParameterType to evaluated TemporalFeature.

    Returns:
        Immutable DisasterEvidenceSnapshot aggregating profile evidence.
    """
    profile = get_disaster_profile(disaster_type)
    supported = profile.supported_parameters

    available: list[ParameterType] = []
    missing: list[ParameterType] = []
    anomalous: list[ParameterType] = []
    rising: list[ParameterType] = []
    falling: list[ParameterType] = []
    stable: list[ParameterType] = []
    total_anomalies = 0

    features_dict: dict[str, TemporalFeature] = {}

    for param in supported:
        if param in features_by_param and features_by_param[param].sample_count > 0:
            feat = features_by_param[param]
            available.append(param)
            features_dict[param.value] = feat

            total_anomalies += feat.anomaly_count
            if feat.anomaly_count > 0:
                anomalous.append(param)

            if feat.trend_direction == TrendDirection.RISING:
                rising.append(param)
            elif feat.trend_direction == TrendDirection.FALLING:
                falling.append(param)
            elif feat.trend_direction == TrendDirection.STABLE:
                stable.append(param)
        else:
            missing.append(param)

    coverage = len(available) / len(supported) if supported else 0.0

    return DisasterEvidenceSnapshot(
        disaster_type=disaster_type,
        site_id=site_id,
        timestamp=timestamp,
        available_parameters=available,
        missing_parameters=missing,
        coverage_ratio=round(coverage, 4),
        anomaly_count=total_anomalies,
        anomalous_parameters=anomalous,
        rising_parameters=rising,
        falling_parameters=falling,
        stable_parameters=stable,
        features=features_dict,
    )
