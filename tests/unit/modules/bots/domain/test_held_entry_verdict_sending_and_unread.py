"""`EPIC-049C` — the verdict table, the rows of a send whose answer was lost, and of an answer that
could not be read (decision §5, D7, D9c, D23; review rounds 1 and 2). Each case is one row or one edge
of a row, typed from the decision independently of the function."""

from __future__ import annotations

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_verdict import (
    HeldEntryEvidence,
    duplicate_refused,
    held_entry_verdict,
    no_such_order,
    status_read,
    unread,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

from .held_entry_verdict_builders import (
    HALF,
    QTY,
    TIMING,
    ZERO,
    A,
    O,
    S,
    at_seconds,
    make_record,
)

# (name, record, evidence, seconds after sent_at, expected action)
_ROWS: list[tuple[str, HeldEntryRecord, HeldEntryEvidence, float, A]] = [
    # --- SENDING: the answer to the send was lost
    (
        "sending, read NEW: adopt, never resend",
        make_record(S.SENDING),
        status_read(O.NEW, ZERO),
        1,
        A.ADOPT_RESTING,
    ),
    (
        "sending, read partial: adopt it",
        make_record(S.SENDING),
        status_read(O.PARTIALLY_FILLED, HALF),
        1,
        A.ADOPT_PARTIAL,
    ),
    (
        "sending, read FILLED: it filled before it was acknowledged",
        make_record(S.SENDING),
        status_read(O.FILLED, QTY),
        1,
        A.FILL,
    ),
    (
        "sending, none inside the window: wait, never resend",
        make_record(S.SENDING),
        no_such_order(),
        9.9,
        A.WAIT_FOR_WINDOW,
    ),
    (
        "sending, none at the window's edge: first read after it",
        make_record(S.SENDING),
        no_such_order(),
        10,
        A.READ_AGAIN,
    ),
    (
        "sending, none after the window, second read: resend the same id",
        make_record(S.SENDING, none_reads_after_window=1),
        no_such_order(),
        11,
        A.RESEND_SAME_ID,
    ),
    (
        "sending, none, resends spent: fall back",
        make_record(S.SENDING, none_reads_after_window=1, resends=2),
        no_such_order(),
        11,
        A.FALL_BACK,
    ),
    (
        "sending, a duplicate answer: the first order stands",
        make_record(S.SENDING),
        duplicate_refused(),
        3,
        A.ADOPT_FIRST_ORDER,
    ),
    (
        "sending, the order ended 3 s after the send: the 60 s gap counts from sent_at",
        make_record(S.SENDING),
        status_read(O.EXPIRED, ZERO),
        3,
        A.FALL_BACK,
    ),
    (
        "sending, the order ended 61 s after the send: replaced",
        make_record(S.SENDING),
        status_read(O.EXPIRED, ZERO),
        61,
        A.REPLACE,
    ),
    (
        "sending, CANCELED nothing executed: not asked by the bot, never replaced",
        make_record(S.SENDING),
        status_read(O.CANCELED, ZERO),
        3,
        A.FALL_BACK_NOT_REPLACED,
    ),
    (
        "sending, none, one resend made: resend again",
        make_record(S.SENDING, none_reads_after_window=1, resends=1),
        no_such_order(),
        11,
        A.RESEND_SAME_ID,
    ),
    # What an unread answer does (D9c, D23)
    ("unread, first: keep", make_record(S.RESTING), unread(), 50, A.KEEP),
    (
        "unread, the 5th in a row: keep",
        make_record(S.RESTING, unread_reads=4),
        unread(),
        50,
        A.KEEP,
    ),
    (
        "unread, the 6th in a row: alert once",
        make_record(S.RESTING, unread_reads=5),
        unread(),
        50,
        A.ALERT_UNREAD,
    ),
    (
        "unread, a retry after the 6th still unread: alert again",
        make_record(S.RESTING, unread_reads=9),
        unread(),
        50,
        A.ALERT_UNREAD,
    ),
    ("unread while sending: keep", make_record(S.SENDING), unread(), 50, A.KEEP),
    # --- not understood
    (
        "an UNKNOWN status acts on nothing",
        make_record(S.RESTING),
        status_read(O.UNKNOWN, ZERO),
        50,
        A.KEEP,
    ),
    (
        "a duplicate answer outside SENDING is nothing",
        make_record(S.RESTING),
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
    assert held_entry_verdict(record, evidence, at_seconds(seconds), TIMING) is expected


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
    record = make_record(state, unread_reads=streak)
    action = held_entry_verdict(record, unread(), at_seconds(10_000), TIMING)
    assert action in {A.KEEP, A.ALERT_UNREAD}
    assert action not in _ACTS


@pytest.mark.parametrize("seconds", [0, 1, 5, 9.99])
def test_no_resend_before_the_window_whatever_the_reads(seconds: float) -> None:
    record = make_record(S.SENDING, none_reads_after_window=5)
    action = held_entry_verdict(record, no_such_order(), at_seconds(seconds), TIMING)
    assert action is A.WAIT_FOR_WINDOW


@pytest.mark.parametrize("status", [O.CANCELED, O.EXPIRED, O.FILLED])
def test_an_ended_orders_id_is_never_resent(status: OrderStatus) -> None:
    record = make_record(S.SENDING, none_reads_after_window=5)
    action = held_entry_verdict(
        record,
        status_read(status, QTY if status is O.FILLED else 0),
        at_seconds(500),
        TIMING,
    )
    assert action is not A.RESEND_SAME_ID
