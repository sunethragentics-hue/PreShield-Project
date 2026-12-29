"""Deterministic state transition validation and state machine graph rules."""

from typing import Final
from engine.state.models import StateLevel


class StateTransitionError(Exception):
    """Raised when an invalid or disallowed state machine transition is attempted."""

    pass


# Deterministic state transition graph: each state can maintain itself or transition
# strictly to adjacent higher or lower states (one step escalation or de-escalation).
ALLOWED_TRANSITIONS: Final[dict[StateLevel, frozenset[StateLevel]]] = {
    StateLevel.S0: frozenset({StateLevel.S0, StateLevel.S1}),
    StateLevel.S1: frozenset({StateLevel.S0, StateLevel.S1, StateLevel.S2}),
    StateLevel.S2: frozenset({StateLevel.S1, StateLevel.S2, StateLevel.S3}),
    StateLevel.S3: frozenset({StateLevel.S2, StateLevel.S3, StateLevel.S4}),
    StateLevel.S4: frozenset({StateLevel.S3, StateLevel.S4, StateLevel.S5}),
    StateLevel.S5: frozenset({StateLevel.S4, StateLevel.S5}),
}


class StateTransitionValidator:
    """Validates transitions between hazard state levels against the allowed state machine graph."""

    @classmethod
    def is_allowed(cls, previous_state: StateLevel | None, new_state: StateLevel) -> bool:
        """Check whether a transition from previous_state to new_state is allowed.

        Args:
            previous_state: The prior state level, or None if initial classification.
            new_state: The proposed target state level.

        Returns:
            True if the transition is permitted, False otherwise.
        """
        if previous_state is None:
            # Initial state classification is always permitted
            return True

        allowed = ALLOWED_TRANSITIONS.get(previous_state, frozenset())
        return new_state in allowed

    @classmethod
    def validate(cls, previous_state: StateLevel | None, new_state: StateLevel) -> None:
        """Validate transition from previous_state to new_state; raise StateTransitionError if invalid.

        Args:
            previous_state: The prior state level, or None if initial classification.
            new_state: The proposed target state level.

        Raises:
            StateTransitionError: If the proposed transition violates allowed graph rules.
        """
        if not cls.is_allowed(previous_state, new_state):
            prev_label = previous_state.value if previous_state else "None"
            allowed_labels = sorted(s.value for s in ALLOWED_TRANSITIONS.get(previous_state, frozenset()))
            raise StateTransitionError(
                f"Disallowed state transition from '{prev_label}' to '{new_state.value}'. "
                f"Allowed target states from '{prev_label}': {allowed_labels}"
            )
