"""`EPIC-049C` — the verdict is the decision's §5 table, row by row (review rounds 1 and 2).

Each case is one row (or one edge of a row) of the table, typed from the decision independently
of the function. The properties at the end hold for every state and status: unread never acts,
absence of an open-list entry and a cancel's `already_gone` are not inputs at all."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
    HeldEntryTiming,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_verdict import (
    HeldEntryAction,
    HeldEntryEvidence,
    duplicate_refused,
    held_entry_verdict,
    no_such_order,
    status_read,
    stream_event,
    unread,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

S = HeldEntryState
A = HeldEntryAction
O = OrderStatus
SENT = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
TIMING = HeldEntryTiming()
ZERO = Decimal(0)
QTY = Decimal("0.0100")
HALF = Decimal("0.0050")


def _record(state: S, **changes: object) -> HeldEntryRecord:
    values: dict[str, object] = {
        "client_order_id": "SEW-abc-0000000001",
        "episode_ids": ("SEW-abc-0000000001",),
        "price": Decimal("1346.00"),
        "quantity": QTY,
        "sent_at": SENT,
        "state": state,
    }
    values.update(changes)
    return HeldEntryRecord(**values)  # type: ignore[arg-type]


def _at(seconds: float) -> datetime:
    return SENT + timedelta(seconds=seconds)


# (name, record, evidence, seconds after sent_at, expected action)
_ROWS: list[tuple[str, HeldEntryRecord, HeldEntryEvidence, float, A]] = [
    # --- SENDING: the answer to the send was lost
    (
        "sending, read NEW: adopt, never resend",
        _record(S.SENDING),
        status_read(O.NEW, ZERO),
        1,
        A.ADOPT_RESTING,
    ),
    (
        "sending, read partial: adopt it",
        _record(S.SENDING),
        status_read(O.PARTIALLY_FILLED, HALF),
        1,
        A.ADOPT_PARTIAL,
    ),
    (
        "sending, read FILLED: it filled before it was acknowledged",
        _record(S.SENDING),
        status_read(O.FILLED, QTY),
        1,
        A.FILL,
    ),
    (
        "sending, none inside the window: wait, never resend",
        _record(S.SENDING),
        no_such_order(),
        9.9,
        A.WAIT_FOR_WINDOW,
    ),
    (
        "sending, none at the window's edge: first read after it",
        _record(S.SENDING),
        no_such_order(),
        10,
        A.READ_AGAIN,
    ),
    (
        "sending, none after the window, second read: resend the same id",
        _record(S.SENDING, none_reads_after_window=1),
        no_such_order(),
        11,
        A.RESEND_SAME_ID,
    ),
    (
        "sending, none, resends spent: fall back",
        _record(S.SENDING, none_reads_after_window=1, resends=2),
        no_such_order(),
        11,
        A.FALL_BACK,
    ),
    (
        "sending, a duplicate answer: the first order stands",
        _record(S.SENDING),
        duplicate_refused(),
        3,
        A.ADOPT_FIRST_ORDER,
    ),
    (
        "sending, the order ended 3 s after the send: the 60 s gap counts from sent_at",
        _record(S.SENDING),
        status_read(O.EXPIRED, ZERO),
        3,
        A.FALL_BACK,
    ),
    (
        "sending, the order ended 61 s after the send: replaced",
        _record(S.SENDING),
        status_read(O.EXPIRED, ZERO),
        61,
        A.REPLACE,
    ),
    (
        "sending, CANCELED nothing executed: not asked by the bot, never replaced",
        _record(S.SENDING),
        status_read(O.CANCELED, ZERO),
        3,
        A.FALL_BACK_NOT_REPLACED,
    ),
    (
        "sending, none, one resend made: resend again",
        _record(S.SENDING, none_reads_after_window=1, resends=1),
        no_such_order(),
        11,
        A.RESEND_SAME_ID,
    ),
    # --- RESTING
    ("resting, NEW: keep", _record(S.RESTING), status_read(O.NEW, ZERO), 50, A.KEEP),
    (
        "resting, stream NEW: keep",
        _record(S.RESTING),
        stream_event(O.NEW, ZERO),
        50,
        A.KEEP,
    ),
    (
        "resting, partial: book it",
        _record(S.RESTING),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.BOOK_PARTIAL,
    ),
    (
        "resting, FILLED: the fill",
        _record(S.RESTING),
        status_read(O.FILLED, QTY),
        50,
        A.FILL,
    ),
    (
        "resting, CANCELED nothing executed, the bot did not ask: never replaced (D20)",
        _record(S.RESTING),
        status_read(O.CANCELED, ZERO),
        50,
        A.FALL_BACK_NOT_REPLACED,
    ),
    (
        "resting, EXPIRED: replace within the bound",
        _record(S.RESTING, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        61,
        A.REPLACE,
    ),
    (
        "resting, REJECTED: replace within the bound (D20)",
        _record(S.RESTING, placed_at=SENT),
        status_read(O.REJECTED, ZERO),
        61,
        A.REPLACE,
    ),
    (
        "resting, EXPIRED inside the 60 s gap: fall back",
        _record(S.RESTING, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        59,
        A.FALL_BACK,
    ),
    (
        "resting, EXPIRED, two replacements made: fall back",
        _record(S.RESTING, replacements=2, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        200,
        A.FALL_BACK,
    ),
    (
        "resting, none: read the trades and the holding first",
        _record(S.RESTING),
        no_such_order(),
        5000,
        A.READ_TRADES_FIRST,
    ),
    (
        "resting, none after the trades showed nothing: cancel by id and read again",
        _record(S.RESTING, reconstruction_tried=True),
        no_such_order(),
        5000,
        A.CANCEL_AND_REREAD,
    ),
    (
        "partial, none: the same road, trades first",
        _record(S.PARTIAL, executed=HALF),
        no_such_order(),
        5000,
        A.READ_TRADES_FIRST,
    ),
    (
        "ending after a vanished order, still none: halt, entry unknown",
        _record(S.ENDING, reconstruction_tried=True),
        no_such_order(),
        5000,
        A.HALT_ENTRY_UNKNOWN,
    ),
    (
        "resting, EXPIRED exactly 60 s after the placement: replaced",
        _record(S.RESTING, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        60,
        A.REPLACE,
    ),
    (
        "resting, EXPIRED, one replacement made: still replaced",
        _record(S.RESTING, replacements=1, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        200,
        A.REPLACE,
    ),
    # --- PARTIAL
    (
        "partial, the same quantity again: keep",
        _record(S.PARTIAL, executed=HALF),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.KEEP,
    ),
    (
        "partial, more executed: book it",
        _record(S.PARTIAL, executed=HALF),
        status_read(O.PARTIALLY_FILLED, Decimal("0.0080")),
        50,
        A.BOOK_PARTIAL,
    ),
    (
        "partial, FILLED: the fill",
        _record(S.PARTIAL, executed=HALF),
        status_read(O.FILLED, QTY),
        50,
        A.FILL,
    ),
    (
        "partial, CANCELED with a quantity executed: hold what filled",
        _record(S.PARTIAL, executed=HALF),
        status_read(O.CANCELED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    (
        "partial, EXPIRED with a quantity executed: hold what filled",
        _record(S.PARTIAL, executed=HALF),
        status_read(O.EXPIRED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    (
        "resting, ended with a quantity the record had not seen: hold what filled",
        _record(S.RESTING),
        status_read(O.CANCELED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    # --- ENDING: the bot cancelled
    (
        "ending, CANCELED nothing executed: ended by the bot's own cancel",
        _record(S.ENDING),
        status_read(O.CANCELED, ZERO),
        50,
        A.END_NOTHING_FILLED,
    ),
    (
        "ending, none: proven by the read, nothing filled",
        _record(S.ENDING),
        no_such_order(),
        50,
        A.END_NOTHING_FILLED,
    ),
    (
        "ending, FILLED: a cancel racing a fill is a fill (R6)",
        _record(S.ENDING),
        status_read(O.FILLED, QTY),
        50,
        A.FILL,
    ),
    (
        "ending, CANCELED but a quantity executed: hold what filled",
        _record(S.ENDING),
        status_read(O.CANCELED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    (
        "ending, the order still open: ask for the cancel again",
        _record(S.ENDING),
        status_read(O.NEW, ZERO),
        50,
        A.RETRY_CANCEL,
    ),
    (
        "ending, the open order grew: book it",
        _record(S.ENDING),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.BOOK_PARTIAL,
    ),
    (
        "ending, still partly filled, nothing new: ask for the cancel again",
        _record(S.ENDING, executed=HALF),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.RETRY_CANCEL,
    ),
    (
        "ending, EXPIRED nothing executed: ended",
        _record(S.ENDING),
        status_read(O.EXPIRED, ZERO),
        50,
        A.END_NOTHING_FILLED,
    ),
    (
        "ending, REJECTED nothing executed: ended",
        _record(S.ENDING),
        status_read(O.REJECTED, ZERO),
        50,
        A.END_NOTHING_FILLED,
    ),
    # What an unread answer does (D9c, D23)
    ("unread, first: keep", _record(S.RESTING), unread(), 50, A.KEEP),
    (
        "unread, the 5th in a row: keep",
        _record(S.RESTING, unread_reads=4),
        unread(),
        50,
        A.KEEP,
    ),
    (
        "unread, the 6th in a row: alert once",
        _record(S.RESTING, unread_reads=5),
        unread(),
        50,
        A.ALERT_UNREAD,
    ),
    (
        "unread, a retry after the 6th still unread: alert again",
        _record(S.RESTING, unread_reads=9),
        unread(),
        50,
        A.ALERT_UNREAD,
    ),
    ("unread while sending: keep", _record(S.SENDING), unread(), 50, A.KEEP),
    # --- not understood
    (
        "an UNKNOWN status acts on nothing",
        _record(S.RESTING),
        status_read(O.UNKNOWN, ZERO),
        50,
        A.KEEP,
    ),
    (
        "a duplicate answer outside SENDING is nothing",
        _record(S.RESTING),
        duplicate_refused(),
        50,
        A.KEEP,
    ),
]


@pytest.mark.parametrize(
    ("record", "evidence", "seconds", "expected"),
    [pytest.param(*row[1:], id=row[0]) for row in _ROWS],
)
def test_every_row_of_the_table(
    record: HeldEntryRecord, evidence: HeldEntryEvidence, seconds: float, expected: A
) -> None:
    assert held_entry_verdict(record, evidence, _at(seconds), TIMING) is expected


def _read(status: OrderStatus | None) -> HeldEntryEvidence:
    """The evidence a status read gives, with the quantity that status implies."""
    if status is None:
        return no_such_order()
    return status_read(
        status, QTY if status in (O.FILLED, O.PARTIALLY_FILLED) else ZERO
    )


@pytest.mark.parametrize("state", [S.FILLED, S.ENDED])
@pytest.mark.parametrize("status", [None, O.NEW, O.FILLED, O.CANCELED, O.EXPIRED])
def test_a_terminal_record_is_never_acted_on_again(
    state: S, status: OrderStatus | None
) -> None:
    record = _record(state)
    assert held_entry_verdict(record, _read(status), _at(500), TIMING) is A.KEEP


_ACTS = {
    A.ADOPT_RESTING,
    A.ADOPT_PARTIAL,
    A.ADOPT_FIRST_ORDER,
    A.BOOK_PARTIAL,
    A.FILL,
    A.HOLD_WHAT_FILLED,
    A.RESEND_SAME_ID,
    A.REPLACE,
    A.FALL_BACK,
    A.FALL_BACK_NOT_REPLACED,
    A.RETRY_CANCEL,
    A.END_NOTHING_FILLED,
    A.HALT_ENTRY_UNKNOWN,
}


@pytest.mark.parametrize("state", [S.SENDING, S.RESTING, S.PARTIAL, S.ENDING])
@pytest.mark.parametrize("streak", [0, 3, 5, 6, 40])
def test_unread_never_places_cancels_replaces_fills_or_falls_back(
    state: S, streak: int
) -> None:
    record = _record(state, unread_reads=streak)
    action = held_entry_verdict(record, unread(), _at(10_000), TIMING)
    assert action in {A.KEEP, A.ALERT_UNREAD}
    assert action not in _ACTS


@pytest.mark.parametrize("seconds", [0, 1, 5, 9.99])
def test_no_resend_before_the_window_whatever_the_reads(seconds: float) -> None:
    record = _record(S.SENDING, none_reads_after_window=5)
    action = held_entry_verdict(record, no_such_order(), _at(seconds), TIMING)
    assert action is A.WAIT_FOR_WINDOW


@pytest.mark.parametrize("status", [O.CANCELED, O.EXPIRED, O.FILLED])
def test_an_ended_orders_id_is_never_resent(status: OrderStatus) -> None:
    record = _record(S.SENDING, none_reads_after_window=5)
    action = held_entry_verdict(
        record, status_read(status, QTY if status is O.FILLED else 0), _at(500), TIMING
    )
    assert action is not A.RESEND_SAME_ID


@pytest.mark.parametrize(
    ("status", "executed"),
    [
        (O.PARTIALLY_FILLED, ZERO),
        (O.FILLED, ZERO),
        (O.NEW, HALF),
    ],
)
def test_evidence_that_contradicts_itself_is_refused(
    status: OrderStatus, executed: Decimal
) -> None:
    """A caller that omits the quantity cannot turn a partial fill into a replacement."""
    with pytest.raises(ValueError):
        status_read(status, executed)


def test_a_partly_filled_order_that_expires_is_held_not_replaced() -> None:
    record = _record(S.RESTING, placed_at=SENT)
    action = held_entry_verdict(record, status_read(O.EXPIRED, HALF), _at(500), TIMING)
    assert action is A.HOLD_WHAT_FILLED


def test_a_partly_filled_order_that_the_stream_says_expired_is_held_not_replaced() -> (
    None
):
    record = _record(S.RESTING, placed_at=SENT)
    action = held_entry_verdict(record, stream_event(O.EXPIRED, HALF), _at(99), TIMING)
    assert action is A.HOLD_WHAT_FILLED
