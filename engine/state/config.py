"""Configurable synthetic prototype thresholds for state classification."""

from pydantic import BaseModel, ConfigDict, Field


class StateConfig(BaseModel):
    """Immutable configuration object holding prototype state classification thresholds.

    Architectural Rule:
    These parameters are synthetic prototype values calibrated for software testing
    and deterministic verification. They are NOT real-world flood thresholds.
    """

    minimum_coverage_for_state: float = Field(
        default=0.6667,
        ge=0.0,
        le=1.0,
        description="Minimum sensor coverage ratio (len(available)/3) for standard state evaluation.",
    )
    anomaly_ratio_s1: float = Field(
        default=0.25,
        ge=0.0,
        le=1.0,
        description="Anomaly ratio threshold for S1 early deviation evidence.",
    )
    anomaly_ratio_s2: float = Field(
        default=0.50,
        ge=0.0,
        le=1.0,
        description="Anomaly ratio threshold for S2 multiple indicator worsening.",
    )
    anomaly_ratio_s3: float = Field(
        default=0.75,
        ge=0.0,
        le=1.0,
        description="Anomaly ratio threshold for S3 strong multi-sensor worsening.",
    )
    rising_parameter_count_s2: int = Field(
        default=2,
        ge=1,
        le=3,
        description="Minimum count of rising parameters required for S2 worsening.",
    )
    rising_parameter_count_s3: int = Field(
        default=3,
        ge=1,
        le=3,
        description="Minimum count of rising parameters required for S3 worsening.",
    )
    strong_rising_rainfall: float = Field(
        default=0.10,
        ge=0.0,
        description="Strong rising rate of change threshold for rainfall (mm/hr/min).",
    )
    strong_rising_water_level: float = Field(
        default=0.01,
        ge=0.0,
        description="Strong rising rate of change threshold for water level (m/min).",
    )
    strong_rising_soil_moisture: float = Field(
        default=0.05,
        ge=0.0,
        description="Strong rising rate of change threshold for soil moisture (%/min).",
    )

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )
