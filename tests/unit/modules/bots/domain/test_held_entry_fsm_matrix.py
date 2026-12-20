"""`EPIC-049C` — the held entry's lifecycle is decision D7-D13, cell by cell.

`_EXPECTED` is typed from the decision independently of the matrix, so a cell changed in one and
not the other fails here; every undeclared pair is walked too."""

from __future__ import annotations

import itertools

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HELD_ENTRY_TRANSITIONS,
    HeldEntryEvent,
    HeldEntryState,
    InvalidHeldEntryTransitionError,
    is_terminal,
    next_held_entry_state,
)

S = HeldEntryState
E = HeldEntryEvent

_EXPECTED: dict[tuple[S, E], S] = {
    (S.SENDING, E.ACKNOWLEDGED): S.RESTING,
    (S.SENDING, E.PARTIALLY_FILLED): S.PARTIAL,
    (S.SENDING, E.FILLED): S.FILLED,
    (S.SENDING, E.CANCEL_ASKED): S.ENDING,
    (S.SENDING, E.ORDER_ENDED): S.ENDED,
    (S.RESTING, E.PARTIALLY_FILLED): S.PARTIAL,
    (S.RESTING, E.FILLED): S.FILLED,
    (S.RESTING, E.CANCEL_ASKED): S.ENDING,
    (S.RESTING, E.ORDER_ENDED): S.ENDED,
    (S.PARTIAL, E.PARTIALLY_FILLED): S.PARTIAL,
    (S.PARTIAL, E.FILLED): S.FILLED,
    (S.PARTIAL, E.CANCEL_ASKED): S.ENDING,
    (S.PARTIAL, E.ORDER_ENDED): S.ENDED,
    (S.ENDING, E.PARTIALLY_FILLED): S.ENDING,
    (S.ENDING, E.FILLED): S.FILLED,
    (S.ENDING, E.CANCEL_ASKED): S.ENDING,
    (S.ENDING, E.ORDER_ENDED): S.ENDED,
}


def test_the_table_is_exactly_the_decision() -> None:
    assert HELD_ENTRY_TRANSITIONS == _EXPECTED


@pytest.mark.parametrize(("state", "event"), sorted(_EXPECTED, key=str))
def test_every_declared_cell_answers_its_target(state: S, event: E) -> None:
    assert next_held_entry_state(state, event) is _EXPECTED[(state, event)]


@pytest.mark.parametrize(
    ("state", "event"),
    [pair for pair in itertools.product(S, E) if pair not in _EXPECTED],
)
def test_every_undeclared_pair_raises_naming_both(state: S, event: E) -> None:
    with pytest.raises(InvalidHeldEntryTransitionError) as raised:
        next_held_entry_state(state, event)
    assert state.value in str(raised.value) and event.value in str(raised.value)


def test_a_terminal_state_has_no_way_out() -> None:
    for state in (S.FILLED, S.ENDED):
        assert is_terminal(state)
        assert not any(origin is state for origin, _ in HELD_ENTRY_TRANSITIONS)


def test_the_states_a_bot_still_waits_in_are_not_terminal() -> None:
    assert not any(
        is_terminal(state) for state in (S.SENDING, S.RESTING, S.PARTIAL, S.ENDING)
    )
