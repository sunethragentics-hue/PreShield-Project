"""Simulation scenario packages and registry for PRE-SHIELD."""

from typing import Any
from simulator.scenarios.base import BaseScenario
from simulator.scenarios.conflicting_evidence import ConflictingEvidenceScenario
from simulator.scenarios.developing_flood import DevelopingFloodScenario
from simulator.scenarios.early_anomaly import EarlyAnomalyScenario
from simulator.scenarios.normal import NormalScenario
from simulator.scenarios.rapid_escalation import RapidEscalationScenario
from simulator.scenarios.recovery import RecoveryScenario
from simulator.scenarios.sensor_failure import SensorFailureScenario

# Central Registry of all available synthetic flood telemetry scenarios
SCENARIOS: dict[str, type[BaseScenario]] = {
    "normal": NormalScenario,
    "early_anomaly": EarlyAnomalyScenario,
    "developing_flood": DevelopingFloodScenario,
    "rapid_escalation": RapidEscalationScenario,
    "recovery": RecoveryScenario,
    "sensor_failure": SensorFailureScenario,
    "conflicting_evidence": ConflictingEvidenceScenario,
}


def get_scenario(name: str, **kwargs: Any) -> BaseScenario:
    """Instantiate a simulation scenario by registry name.

    Args:
        name: Identifier matching one of the registered scenarios.
        **kwargs: Configuration and initialization parameters passed to the scenario.

    Returns:
        Configured BaseScenario instance.

    Raises:
        ValueError: If scenario name is not registered.
    """
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario '{name}'. Available scenarios: {list(SCENARIOS.keys())}")
    return SCENARIOS[name](**kwargs)


__all__ = [
    "BaseScenario",
    "NormalScenario",
    "EarlyAnomalyScenario",
    "DevelopingFloodScenario",
    "RapidEscalationScenario",
    "RecoveryScenario",
    "SensorFailureScenario",
    "ConflictingEvidenceScenario",
    "SCENARIOS",
    "get_scenario",
]
