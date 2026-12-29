"""Deterministic state evaluation rules for Flood hazard monitoring.

Evaluates synthetic flood evidence across rainfall, water_level, and soil_moisture.

Prototype Disclaimer:
Demonstration rules only. S0–S5 are synthetic software state levels, NOT
real-world warning levels, flood probabilities, or emergency evacuation orders.
"""

from engine.disaster.evidence import DisasterEvidenceSnapshot
from engine.state.models import StateLevel


def evaluate_flood_state(evidence: DisasterEvidenceSnapshot) -> tuple[StateLevel, str]:
    """Evaluate synthetic flood hazard state level based on multi-sensor evidence.

    Returns:
        tuple[StateLevel, str]: Evaluated state level and primary analytical rationale.
    """
    anom_count = evidence.anomaly_count
    anom_params = len(evidence.anomalous_parameters)
    rising_params = len(evidence.rising_parameters)
    coverage = evidence.coverage_ratio

    if coverage < 0.33:
        return StateLevel.S0, "Insufficient sensor evidence coverage for synthetic flood state evaluation."

    if anom_count == 0 and rising_params == 0:
        return StateLevel.S0, "Synthetic flood telemetry is consistent with normal baseline conditions across all channels."

    if anom_count >= 6 and anom_params >= 3:
        return StateLevel.S5, f"Synthetic flood prototype evidence demonstrates widespread multi-sensor anomalies across all {anom_params} monitored channels."

    if anom_count >= 4 and anom_params >= 2:
        return StateLevel.S4, f"Synthetic flood prototype evidence shows high anomaly concentration across {anom_params} channels ({', '.join(p.value for p in evidence.anomalous_parameters)})."

    if anom_params >= 3 or (rising_params >= 3 and anom_count >= 2):
        return StateLevel.S3, f"Synthetic flood prototype evidence indicates concurrent escalation across all 3 parameters ({', '.join(p.value for p in evidence.available_parameters)})."

    if anom_params >= 2 or (rising_params >= 2 and anom_count >= 1):
        return StateLevel.S2, f"Synthetic flood prototype evidence shows multi-parameter divergence across {anom_params} channels with {rising_params} rising parameters."

    return StateLevel.S1, f"Synthetic flood prototype evidence indicates early parameter deviation ({', '.join(p.value for p in evidence.anomalous_parameters or evidence.rising_parameters)})."
