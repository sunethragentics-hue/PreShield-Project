"""Validation layer for PRE-SHIELD scenario replay results.

Phase 10: Validates that scenario replay results conform to deterministic
expectations, preserve zero intelligence fields, and match expected state trajectories.

Architectural Rule:
The validator must NOT calculate state. It only inspects and verifies
already-computed pipeline outputs.
"""

from typing import Final
from engine.replay.models import ReplayResult
from engine.state.models import StateLevel

# Prohibited intelligence field names
FORBIDDEN_INTELLIGENCE_FIELDS: Final[set[str]] = {
    "risk_score",
    "flood_probability",
    "hazard_score",
    "probability",
    "emergency_order",
    "evacuation_command",
    "evacuation_order",
}


class ReplayValidator:
    """Validator verifying replay execution results and state trajectories."""

    @classmethod
    def validate_no_intelligence_fields(cls, result: ReplayResult) -> bool:
        """Verify that ReplayResult does not contain any fabricated intelligence fields.

        Args:
            result: ReplayResult instance to inspect.

        Returns:
            True if zero forbidden fields exist on the result model, False otherwise.
        """
        result_fields = set(result.model_fields.keys())
        return len(result_fields.intersection(FORBIDDEN_INTELLIGENCE_FIELDS)) == 0

    @classmethod
    def validate_state_trajectory(
        cls,
        observed_states: list[StateLevel | str],
        expected_states: list[StateLevel | str | None],
    ) -> bool:
        """Compare observed state transitions against expected state levels.

        Args:
            observed_states: List of StateLevels or state strings produced by the pipeline.
            expected_states: List of expected StateLevels or state strings (None indicates unconstrained step).

        Returns:
            True if all non-None expected states match observed states exactly.
        """
        if len(observed_states) != len(expected_states):
            return False

        for obs, exp in zip(observed_states, expected_states):
            if exp is not None:
                obs_val = obs.value if isinstance(obs, StateLevel) else str(obs)
                exp_val = exp.value if isinstance(exp, StateLevel) else str(exp)
                if obs_val != exp_val:
                    return False
        return True

    @classmethod
    def get_validation_errors(cls, result: ReplayResult) -> list[str]:
        """Collect list of validation errors for a ReplayResult.

        Args:
            result: ReplayResult instance to inspect.

        Returns:
            List of error messages describing any invariant violations.
        """
        errors: list[str] = []
        if not cls.validate_no_intelligence_fields(result):
            errors.append("Result contains forbidden intelligence fields.")
        if result.total_steps == 0:
            errors.append("Replay has zero total steps.")
        if result.failed_steps > 0:
            errors.append(f"Replay encountered {result.failed_steps} failed steps.")
        if result.successful_steps != result.total_steps:
            errors.append(
                f"Successful steps ({result.successful_steps}) does not match total steps ({result.total_steps})."
            )
        if len(result.states_observed) != result.successful_steps:
            errors.append(
                f"Observed states count ({len(result.states_observed)}) does not match successful steps ({result.successful_steps})."
            )
        return errors

    @classmethod
    def validate_result(cls, result: ReplayResult) -> bool:
        """Validate an overall ReplayResult for completeness and error-free execution.

        Args:
            result: ReplayResult instance to validate.

        Returns:
            True if the replay executed without failed steps and passes field hygiene.
        """
        return len(cls.get_validation_errors(result)) == 0
