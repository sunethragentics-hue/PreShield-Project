"""Deterministic state evaluation rules for Landslide hazard monitoring.

Evaluates synthetic slope stability evidence across rainfall, soil_moisture,
ground_tilt, and ground_displacement.

Prototype Disclaimer:
Demonstration rules only. S0–S5 are synthetic software state levels, NOT
real-world warning levels, landslide probabilities, or emergency evacuation orders.
The system does NOT claim landslide prediction capability.
"""

from engine.disaster.evidence import DisasterEvidenceSnapshot
from engine.state.models import StateLevel


def evaluate_landslide_state(evidence: DisasterEvidenceSnapshot) -> tuple[StateLevel, str]:
    """Evaluate synthetic landslide hazard state level based on multi-sensor evidence.

    Returns:
        tuple[StateLevel, str]: Evaluated state level and primary analytical rationale.
    """
    anom_count = evidence.anomaly_count
    anom_params = len(evidence.anomalous_parameters)
    rising_params = len(evidence.rising_parameters)
    coverage = evidence.coverage_ratio

    if coverage < 0.25:
        return StateLevel.S0, "Insufficient sensor evidence coverage for synthetic landslide state evaluation."

    if anom_count == 0 and rising_params == 0:
        return StateLevel.S0, "Synthetic slope stability telemetry is consistent with normal baseline conditions across all channels."

    if (anom_params >= 4 and anom_count >= 6) or (anom_params >= 3 and rising_params >= 4 and anom_count >= 4):
        return StateLevel.S5, f"Synthetic landslide prototype evidence demonstrates multi-sensor escalation across all {anom_params} monitored channels including ground displacement and slope tilt."

    if anom_params >= 3 or (anom_count >= 4 and rising_params >= 3):
        return StateLevel.S4, f"Synthetic landslide prototype evidence shows elevated anomaly concentration across {anom_params} channels ({', '.join(p.value for p in evidence.anomalous_parameters)})."

    if (anom_params >= 2 and rising_params >= 3) or anom_params >= 3:
        return StateLevel.S3, f"Synthetic landslide prototype evidence indicates concurrent divergence across soil moisture and geotechnical displacement channels."

    if anom_params >= 2 or rising_params >= 2:
        return StateLevel.S2, f"Synthetic landslide prototype evidence shows multiple parameter divergence ({', '.join(p.value for p in evidence.anomalous_parameters or evidence.rising_parameters)})."

    return StateLevel.S1, f"Synthetic landslide prototype evidence indicates early parameter trend deviation in {', '.join(p.value for p in evidence.anomalous_parameters or evidence.rising_parameters)}."
