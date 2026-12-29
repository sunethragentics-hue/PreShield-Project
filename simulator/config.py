"""Configuration settings for the PRE-SHIELD Virtual Sensor Simulator."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import os


@dataclass(frozen=True)
class SimulatorConfig:
    """Simulation run and virtual sensor deployment configuration."""

    site_id: str = "SITE-001"
    source_id: str = "SIM"

    # Virtual Sensor Identifiers
    rainfall_sensor_id: str = "RAIN-001"
    water_level_sensor_id: str = "WATER-001"
    soil_moisture_sensor_id: str = "SOIL-001"

    # Engineering Units
    rainfall_unit: str = "mm/hr"
    water_level_unit: str = "m"
    soil_moisture_unit: str = "%"

    # Baseline Quality and Reliability Indices
    quality_score: float = 0.98
    reliability_score: float = 0.95

    # Monitoring Site Coordinates (WGS84)
    latitude: float = 12.9716
    longitude: float = 77.5946

    # Simulation Clock
    start_time: datetime = field(
        default_factory=lambda: datetime(2026, 9, 1, 0, 0, 0, tzinfo=timezone.utc)
    )
    time_step_seconds: int = 60

    # Default Pseudo-random Seed
    seed: int = 42

    # Backend API Configuration
    api_base_url: str = field(
        default_factory=lambda: os.getenv("PRE_SHIELD_API_URL", "http://127.0.0.1:8000")
    )
    api_timeout: float = field(
        default_factory=lambda: float(os.getenv("PRE_SHIELD_API_TIMEOUT", "10.0"))
    )
