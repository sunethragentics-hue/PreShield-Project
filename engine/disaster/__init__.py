"""PRE-SHIELD Multi-Disaster Architecture Layer.

Provides disaster type foundations, deterministic profiles, multi-sensor
evidence aggregation, state assessment rules, and prototype scenario simulation
for Flood, Landslide, and Earthquake hazard monitoring.

Prototype Disclaimer:
Software verification prototype using synthetic sensor telemetry.
Does NOT provide real-world disaster prediction, earthquake prediction,
landslide prediction, or emergency management decisions.
"""

from engine.disaster.models import DisasterProfile, DisasterType
from engine.disaster.profiles import (
    EARTHQUAKE_PROFILE,
    FLOOD_PROFILE,
    LANDSLIDE_PROFILE,
    get_disaster_profile,
)

__all__ = [
    "DisasterType",
    "DisasterProfile",
    "FLOOD_PROFILE",
    "LANDSLIDE_PROFILE",
    "EARTHQUAKE_PROFILE",
    "get_disaster_profile",
]
