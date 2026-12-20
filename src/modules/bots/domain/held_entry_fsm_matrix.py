"""`EPIC-049C` — one held entry's lifecycle, declared in one place (decision D7–D13, §5).

A held entry is an order the bot asked the exchange to keep for it. Its record is saved before
the order is sent, and every change of its state is a row of `HELD_ENTRY_TRANSITIONS`; nothing
else sets it (`code/quality.md` §3, FSM cohesion). The states:

  · `SENDING` — the record is saved and the order is sent; the exchange has not been heard;
  · `RESTING` — the exchange holds it (`NEW`);
  · `PARTIAL` — part of it has filled and the rest rests (D19: it is removed only when it has
    filled completely);
  · `ENDING` — the bot asked for a cancel and has not yet read the status that proves it ended;
  · `FILLED` and `ENDED` — terminal. `ENDED` also covers an order that ended with a quantity
    executed: the record's `executed` says so, the state does not.

The events:

  · `acknowledged` — the exchange holds the order, nothing executed;
  · `partially_filled` — the executed quantity grew (it also grows while a cancel is pending);
  · `filled` — the order filled completely, whatever state the bot thought it was in (a cancel
    racing a fill, R6: the fill wins, the cancel's `-2011` proves nothing);
  · `cancel_asked` — the bot asks for a cancel (a retry from `ENDING` is the same event);
  · `order_ended` — the exchange ended it without filling it whole (`CANCELED`, `EXPIRED`,
    `REJECTED`), or a status read after the bot's own cancel proved it is gone.

`FILLED` and `ENDED` are terminal: a replacement is a **new** record with a new client id
(decision D7), never a move out of them.
"""

from __future__ import annotations

from enum import Enum


class HeldEntryState(str, Enum):
    """Where one held entry is. The values are what the store writes."""

    SENDING = "sending"
    RESTING = "resting"
    PARTIAL = "partial"
    ENDING = "ending"
    FILLED = "filled"
    ENDED = "ended"


class HeldEntryEvent(str, Enum):
    """What can happen to a held entry (the columns of the table)."""

    ACKNOWLEDGED = "acknowledged"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCEL_ASKED = "cancel_asked"
    ORDER_ENDED = "order_ended"


class InvalidHeldEntryTransitionError(ValueError):
    """The table declares no transition for this state and event."""

    def __init__(self, state: HeldEntryState, event: HeldEntryEvent) -> None:
        super().__init__(f"A held entry in {state.value} cannot take {event.value!r}")
        self.state = state
        self.event = event


_S = HeldEntryState
_E = HeldEntryEvent

#: (current state, event) -> next state. Decision D7–D13 and §5, row by row.
HELD_ENTRY_TRANSITIONS: dict[tuple[HeldEntryState, HeldEntryEvent], HeldEntryState] = {
    # --- SENDING --- (the answer may be lost: any of these may be the first thing heard)
    (_S.SENDING, _E.ACKNOWLEDGED): _S.RESTING,
    (_S.SENDING, _E.PARTIALLY_FILLED): _S.PARTIAL,
    (_S.SENDING, _E.FILLED): _S.FILLED,
    (_S.SENDING, _E.CANCEL_ASKED): _S.ENDING,
    (_S.SENDING, _E.ORDER_ENDED): _S.ENDED,
    # --- RESTING ---
    (_S.RESTING, _E.PARTIALLY_FILLED): _S.PARTIAL,
    (_S.RESTING, _E.FILLED): _S.FILLED,
    (_S.RESTING, _E.CANCEL_ASKED): _S.ENDING,
    (_S.RESTING, _E.ORDER_ENDED): _S.ENDED,
    # --- PARTIAL --- (the rest keeps resting until it fills or the bot is stopped, D19)
    (_S.PARTIAL, _E.PARTIALLY_FILLED): _S.PARTIAL,
    (_S.PARTIAL, _E.FILLED): _S.FILLED,
    (_S.PARTIAL, _E.CANCEL_ASKED): _S.ENDING,
    (_S.PARTIAL, _E.ORDER_ENDED): _S.ENDED,
    # --- ENDING --- (a cancel is pending: a fill may still win the race, R6)
    (_S.ENDING, _E.PARTIALLY_FILLED): _S.ENDING,
    (_S.ENDING, _E.FILLED): _S.FILLED,
    (_S.ENDING, _E.CANCEL_ASKED): _S.ENDING,
    (_S.ENDING, _E.ORDER_ENDED): _S.ENDED,
}

#: The states a held entry never leaves.
TERMINAL_STATES: frozenset[HeldEntryState] = frozenset({_S.FILLED, _S.ENDED})


def next_held_entry_state(
    state: HeldEntryState, event: HeldEntryEvent
) -> HeldEntryState:
    """The table's cell for `(state, event)`.

    @raise InvalidHeldEntryTransitionError The table declares no such transition.
    """
    try:
        return HELD_ENTRY_TRANSITIONS[(state, event)]
    except KeyError:
        raise InvalidHeldEntryTransitionError(state, event) from None


def is_terminal(state: HeldEntryState) -> bool:
    """Whether the entry is over: `FILLED` or `ENDED`."""
    return state in TERMINAL_STATES
