"""Deterministic state evaluation rules for Earthquake hazard monitoring.

Evaluates synthetic seismic ground motion evidence across ground_acceleration,
seismic_vibration, and ground_displacement.

Prototype Disclaimer:
Demonstration rules only. S0–S5 are synthetic software state levels, NOT
real-world warning levels, Richter magnitudes, or earthquake predictions.
The system does NOT claim earthquake prediction capability.
"""

from engine.disaster.evidence import DisasterEvidenceSnapshot
from engine.state.models import StateLevel


def evaluate_earthquake_state(evidence: DisasterEvidenceSnapshot) -> tuple[StateLevel, str]:
    """Evaluate synthetic earthquake hazard state level based on multi-sensor evidence.

    Returns:
        tuple[StateLevel, str]: Evaluated state level and primary analytical rationale.
    """
    anom_count = evidence.anomaly_count
    anom_params = len(evidence.anomalous_parameters)
    rising_params = len(evidence.rising_parameters)
    coverage = evidence.coverage_ratio

    if coverage < 0.33:
        return StateLevel.S0, "Insufficient sensor evidence coverage for synthetic earthquake state evaluation."

    if anom_count == 0 and rising_params == 0:
        return StateLevel.S0, "Synthetic seismic motion telemetry is consistent with nominal baseline conditions across all channels."

    if anom_params >= 3 and anom_count >= 5:
        return StateLevel.S5, f"Synthetic seismic prototype evidence demonstrates acute multi-channel motion excitation across all {anom_params} channels ({', '.join(p.value for p in evidence.anomalous_parameters)})."

    if anom_params >= 3 or (anom_count >= 4 and rising_params >= 2):
        return StateLevel.S4, f"Synthetic seismic prototype evidence shows high motion anomaly concentration across {anom_params} channels including ground displacement."

    if anom_params >= 2 and rising_params >= 2:
        return StateLevel.S3, f"Synthetic seismic prototype evidence indicates concurrent ground acceleration and vibration velocity anomalies."

    if anom_params >= 2 or rising_params >= 2:
        return StateLevel.S2, f"Synthetic seismic prototype evidence shows multi-sensor ground motion deviation across {anom_params} channels."

    return StateLevel.S1, f"Synthetic seismic prototype evidence indicates localized ground motion vibration deviation."
