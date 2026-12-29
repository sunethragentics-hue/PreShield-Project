"""Unit tests for deterministic hazard state machine transitions (engine/state/transitions.py).

Covers:
1. S0 -> S0 allowed
2. S0 -> S1 allowed
3. S0 -> S2 rejected
4. S1 -> S2 allowed
5. S1 -> S3 rejected
6. S2 -> S3 allowed
7. S2 -> S4 rejected
8. S3 -> S4 allowed
9. S3 -> S5 rejected
10. S4 -> S5 allowed
11. S5 -> S5 allowed
12. S5 -> S4 allowed
13. Invalid transition raises StateTransitionError
14. Initial state with previous_state=None works
15. Transition validation is deterministic
"""

import pytest
from engine.state.models import StateLevel
from engine.state.transitions import StateTransitionError, StateTransitionValidator


def test_1_s0_to_s0_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S0, StateLevel.S0) is True
    StateTransitionValidator.validate(StateLevel.S0, StateLevel.S0)


def test_2_s0_to_s1_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S0, StateLevel.S1) is True
    StateTransitionValidator.validate(StateLevel.S0, StateLevel.S1)


def test_3_s0_to_s2_rejected():
    assert StateTransitionValidator.is_allowed(StateLevel.S0, StateLevel.S2) is False
    with pytest.raises(StateTransitionError):
        StateTransitionValidator.validate(StateLevel.S0, StateLevel.S2)


def test_4_s1_to_s2_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S1, StateLevel.S2) is True
    StateTransitionValidator.validate(StateLevel.S1, StateLevel.S2)


def test_5_s1_to_s3_rejected():
    assert StateTransitionValidator.is_allowed(StateLevel.S1, StateLevel.S3) is False
    with pytest.raises(StateTransitionError):
        StateTransitionValidator.validate(StateLevel.S1, StateLevel.S3)


def test_6_s2_to_s3_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S2, StateLevel.S3) is True
    StateTransitionValidator.validate(StateLevel.S2, StateLevel.S3)


def test_7_s2_to_s4_rejected():
    assert StateTransitionValidator.is_allowed(StateLevel.S2, StateLevel.S4) is False
    with pytest.raises(StateTransitionError):
        StateTransitionValidator.validate(StateLevel.S2, StateLevel.S4)


def test_8_s3_to_s4_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S3, StateLevel.S4) is True
    StateTransitionValidator.validate(StateLevel.S3, StateLevel.S4)


def test_9_s3_to_s5_rejected():
    assert StateTransitionValidator.is_allowed(StateLevel.S3, StateLevel.S5) is False
    with pytest.raises(StateTransitionError):
        StateTransitionValidator.validate(StateLevel.S3, StateLevel.S5)


def test_10_s4_to_s5_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S4, StateLevel.S5) is True
    StateTransitionValidator.validate(StateLevel.S4, StateLevel.S5)


def test_11_s5_to_s5_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S5, StateLevel.S5) is True
    StateTransitionValidator.validate(StateLevel.S5, StateLevel.S5)


def test_12_s5_to_s4_allowed():
    assert StateTransitionValidator.is_allowed(StateLevel.S5, StateLevel.S4) is True
    StateTransitionValidator.validate(StateLevel.S5, StateLevel.S4)


def test_13_invalid_transition_raises_error():
    with pytest.raises(StateTransitionError) as exc_info:
        StateTransitionValidator.validate(StateLevel.S0, StateLevel.S5)
    assert "Disallowed state transition" in str(exc_info.value)
    assert "S0" in str(exc_info.value)
    assert "S5" in str(exc_info.value)


def test_14_initial_state_none_always_allowed():
    for target in StateLevel:
        assert StateTransitionValidator.is_allowed(None, target) is True
        StateTransitionValidator.validate(None, target)


def test_15_transition_validation_is_deterministic():
    for _ in range(5):
        assert StateTransitionValidator.is_allowed(StateLevel.S2, StateLevel.S3) is True
        assert StateTransitionValidator.is_allowed(StateLevel.S2, StateLevel.S5) is False
