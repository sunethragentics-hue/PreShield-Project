"""Pure analytical hazard state classifier (S0-S5).

Deterministically classifies multi-sensor evidence snapshots into prototype state levels.

Architectural Rules:
- Pure computational module with zero database, network, framework, or simulator dependencies.
- Operates strictly on EvidenceSnapshot and AnomalyAssessment data.
- Rule-based, explainable, and deterministic.
- Zero flood prediction, hazard probability, alert level, action window, or RAI/AWE logic.
"""

from typing import Final
from backend.app.models.observation import ParameterType
from engine.anomaly.models import AnomalyAssessment
from engine.features.evidence import EvidenceSnapshot
from engine.features.models import TrendDirection
from engine.state.config import StateConfig
from engine.state.models import StateLevel


class StateClassifier:
    """Classifies multi-sensor telemetry evidence into deterministic hazard states S0 through S5.

    Prototype Disclaimer:
    These classifications are synthetic prototype states designed for software state machine
    validation. They are NOT real-world flood emergency classifications or disaster predictions.
    """

    def __init__(self, config: StateConfig | None = None) -> None:
        """Initialize classifier with configurable prototype thresholds.

        Args:
            config: Optional StateConfig instance. Defaults to standard prototype values.
        """
        self.config = config or StateConfig()

    def classify(
        self,
        evidence: EvidenceSnapshot,
        anomaly_assessments: list[AnomalyAssessment] | None = None,
    ) -> tuple[StateLevel, list[str]]:
        """Classify multi-sensor evidence snapshot into a candidate hazard state level (S0-S5).

        Args:
            evidence: EvidenceSnapshot containing temporal features and parameter coverage.
            anomaly_assessments: Optional supporting anomaly assessments.

        Returns:
            Tuple of (StateLevel, supporting_reasons).
        """
        reasons: list[str] = []

        # 1. Inspect evidence coverage
        low_coverage = evidence.coverage_ratio < self.config.minimum_coverage_for_state
        if low_coverage:
            reasons.append(
                f"Evidence coverage ({evidence.coverage_ratio:.2f}) is below minimum threshold "
                f"({self.config.minimum_coverage_for_state:.2f}); assessment is constrained by partial observability."
            )

        # 2. Extract feature trends and counts
        available_features = [
            f for f in [evidence.rainfall_feature, evidence.water_level_feature, evidence.soil_moisture_feature]
            if f is not None
        ]

        rising_features = [f for f in available_features if f.trend_direction == TrendDirection.RISING]
        rising_count = len(rising_features)
        anomalous_count = len(evidence.anomalous_parameters)
        total_anomalies = evidence.anomaly_count

        total_samples = sum(f.sample_count for f in available_features)
        aggregate_anomaly_ratio = (
            float(total_anomalies) / float(total_samples) if total_samples > 0 else 0.0
        )

        # Inspect specific parameter rates
        rain_feat = evidence.rainfall_feature
        water_feat = evidence.water_level_feature
        soil_feat = evidence.soil_moisture_feature

        rain_strong = (
            rain_feat is not None
            and rain_feat.rate_of_change is not None
            and rain_feat.rate_of_change >= self.config.strong_rising_rainfall
        )
        water_strong = (
            water_feat is not None
            and water_feat.rate_of_change is not None
            and water_feat.rate_of_change >= self.config.strong_rising_water_level
        )
        soil_strong = (
            soil_feat is not None
            and soil_feat.rate_of_change is not None
            and soil_feat.rate_of_change >= self.config.strong_rising_soil_moisture
        )

        # 3. Deterministic State Rules Evaluation (from highest S5 to baseline S0)

        # Rule for S5: Strongest synthetic prototype evidence state
        # Requires all 3 parameters available, all 3 anomalous, all 3 rising, with strong rising rates
        if (
            not low_coverage
            and evidence.coverage_ratio == 1.0
            and anomalous_count == 3
            and rising_count == 3
            and (water_strong or rain_strong)
        ):
            reasons.append(
                "Synthetic prototype state representing strongest multi-sensor evidence across all channels: "
                "rainfall, water level, and soil moisture are all anomalous, rising, with elevated rates of change."
            )
            return StateLevel.S5, reasons

        # Rule for S4: Severe synthetic multi-sensor evidence
        # Requires all 3 parameters anomalous OR 2+ anomalous with all 3 rising and strong rising rates
        if (
            not low_coverage
            and (
                anomalous_count == 3
                or (anomalous_count >= 2 and rising_count >= 3 and (water_strong or rain_strong))
                or (aggregate_anomaly_ratio >= self.config.anomaly_ratio_s3 and rising_count >= 2 and (water_strong or rain_strong))
            )
        ):
            reasons.append(
                "Synthetic prototype state representing severe multi-sensor evidence and sustained worsening trends: "
                f"{anomalous_count} anomalous channels, {rising_count} rising channels, anomaly ratio {aggregate_anomaly_ratio:.2f}."
            )
            return StateLevel.S4, reasons

        # Rule for S3: Strong multi-sensor worsening evidence
        # Requires all 3 channels rising with multiple anomalies, or 2+ anomalous with strong rates, or high anomaly ratio
        if (
            (rising_count >= self.config.rising_parameter_count_s3 and anomalous_count >= 2)
            or (anomalous_count >= 2 and rising_count >= 2 and (water_strong or rain_strong))
            or (aggregate_anomaly_ratio >= self.config.anomaly_ratio_s3 and rising_count >= 2)
        ):
            reasons.append(
                f"Strong multi-sensor worsening evidence: {rising_count} channels rising, "
                f"{anomalous_count} anomalous channels, aggregate anomaly ratio {aggregate_anomaly_ratio:.2f}."
            )
            return StateLevel.S3, reasons

        # Rule for S2: Multiple supporting indicators
        # Requires multiple rising parameters OR multiple anomalous parameters OR moderate anomaly ratio
        if (
            rising_count >= self.config.rising_parameter_count_s2
            or anomalous_count >= 2
            or aggregate_anomaly_ratio >= self.config.anomaly_ratio_s2
        ):
            reasons.append(
                f"Multiple supporting indicators: {rising_count} channels rising, "
                f"{anomalous_count} anomalous channels ({[p.value for p in evidence.anomalous_parameters]})."
            )
            return StateLevel.S2, reasons

        # Rule for S1: Early deviation evidence
        # Requires at least one anomalous parameter OR emerging rising trend OR early anomaly ratio
        if (
            anomalous_count >= 1
            or total_anomalies >= 1
            or rising_count >= 1
            or aggregate_anomaly_ratio >= self.config.anomaly_ratio_s1
        ):
            reasons.append(
                f"Early deviation evidence detected: {anomalous_count} anomalous channel(s), "
                f"{rising_count} rising channel(s), {total_anomalies} anomalous sample(s)."
            )
            return StateLevel.S1, reasons

        # Rule for S0: Normal baseline state
        reasons.append("All monitored telemetry channels exhibit normal, stable, or receding baseline behavior.")
        return StateLevel.S0, reasons
