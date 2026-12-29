"""Disaster state evaluation rules registry."""

from engine.disaster.evidence import DisasterEvidenceSnapshot
from engine.disaster.models import DisasterType
from engine.disaster.rules.earthquake import evaluate_earthquake_state
from engine.disaster.rules.flood import evaluate_flood_state
from engine.disaster.rules.landslide import evaluate_landslide_state
from engine.state.models import StateLevel


def evaluate_disaster_state(
    disaster_type: DisasterType, evidence: DisasterEvidenceSnapshot
) -> tuple[StateLevel, str]:
    """Route evidence to the disaster-specific deterministic evaluation rule."""
    if disaster_type == DisasterType.FLOOD:
        return evaluate_flood_state(evidence)
    elif disaster_type == DisasterType.LANDSLIDE:
        return evaluate_landslide_state(evidence)
    elif disaster_type == DisasterType.EARTHQUAKE:
        return evaluate_earthquake_state(evidence)
    else:
        raise ValueError(f"Unsupported disaster type: {disaster_type}")


__all__ = [
    "evaluate_disaster_state",
    "evaluate_flood_state",
    "evaluate_landslide_state",
    "evaluate_earthquake_state",
]
