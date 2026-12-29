"""Deterministic Disaster Profile Registry.

Defines deterministic static profiles for Flood, Landslide, and Earthquake
disaster types and canonical engineering units for multi-disaster parameters.

Architectural Rules:
- Pure deterministic registry with zero database, framework, or network calls.
- Immutable DisasterProfile instances.
- Zero risk indices, probability thresholds, or emergency logic.
"""

from typing import Final

from backend.app.models.observation import ParameterType
from engine.disaster.models import DisasterProfile, DisasterType

# Canonical engineering measurement units for multi-disaster parameters
DISASTER_PARAMETER_UNITS: Final[dict[ParameterType, str]] = {
    ParameterType.RAINFALL: "mm/hr",
    ParameterType.WATER_LEVEL: "m",
    ParameterType.SOIL_MOISTURE: "%",
    ParameterType.GROUND_TILT: "deg",
    ParameterType.GROUND_DISPLACEMENT: "mm",
    ParameterType.GROUND_ACCELERATION: "g",
    ParameterType.SEISMIC_VIBRATION: "mm/s",
}

FLOOD_PROFILE: Final[DisasterProfile] = DisasterProfile(
    disaster_type=DisasterType.FLOOD,
    supported_parameters=[
        ParameterType.RAINFALL,
        ParameterType.WATER_LEVEL,
        ParameterType.SOIL_MOISTURE,
    ],
    description="Riverine and pluvial flood hazard monitoring profile tracking precipitation, surface water level, and soil saturation.",
)

LANDSLIDE_PROFILE: Final[DisasterProfile] = DisasterProfile(
    disaster_type=DisasterType.LANDSLIDE,
    supported_parameters=[
        ParameterType.RAINFALL,
        ParameterType.SOIL_MOISTURE,
        ParameterType.GROUND_TILT,
        ParameterType.GROUND_DISPLACEMENT,
    ],
    description="Slope instability and landslide hazard monitoring profile tracking rainfall, soil saturation, slope tilt, and ground displacement.",
)

EARTHQUAKE_PROFILE: Final[DisasterProfile] = DisasterProfile(
    disaster_type=DisasterType.EARTHQUAKE,
    supported_parameters=[
        ParameterType.GROUND_ACCELERATION,
        ParameterType.SEISMIC_VIBRATION,
        ParameterType.GROUND_DISPLACEMENT,
    ],
    description="Synthetic seismic motion monitoring profile tracking ground acceleration, vibration velocity, and surface displacement.",
)

_REGISTRY: Final[dict[DisasterType, DisasterProfile]] = {
    DisasterType.FLOOD: FLOOD_PROFILE,
    DisasterType.LANDSLIDE: LANDSLIDE_PROFILE,
    DisasterType.EARTHQUAKE: EARTHQUAKE_PROFILE,
}


def get_disaster_profile(disaster_type: DisasterType | str) -> DisasterProfile:
    """Retrieve the deterministic DisasterProfile for the requested disaster type.

    Args:
        disaster_type: DisasterType enum member or case-insensitive string (e.g., 'FLOOD').

    Returns:
        Immutable DisasterProfile matching the requested disaster type.

    Raises:
        ValueError: If disaster_type is not a recognized DisasterType.
    """
    if isinstance(disaster_type, str):
        try:
            normalized = DisasterType(disaster_type.upper().strip())
        except ValueError:
            valid = [dt.value for dt in DisasterType]
            raise ValueError(f"Unknown disaster type '{disaster_type}'. Supported types: {valid}")
    elif isinstance(disaster_type, DisasterType):
        normalized = disaster_type
    else:
        raise ValueError(f"Invalid disaster_type argument type: {type(disaster_type)}")

    if normalized not in _REGISTRY:
        raise ValueError(f"No profile registered for disaster type '{normalized}'")

    return _REGISTRY[normalized]
