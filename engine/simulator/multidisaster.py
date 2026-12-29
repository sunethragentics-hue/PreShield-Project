"""Engine simulator module facade."""

from simulator.multidisaster import (
    simulate_earthquake,
    simulate_flood,
    simulate_landslide,
)

__all__ = [
    "simulate_flood",
    "simulate_landslide",
    "simulate_earthquake",
]
