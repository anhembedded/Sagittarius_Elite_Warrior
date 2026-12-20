"""`EPIC-049C` — the verdict table, the rows of a resting, partly filled and ending entry, and the
properties of the evidence (decision §5, D10, D19, D20; review rounds 1 and 2)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_verdict import (
    HeldEntryEvidence,
    held_entry_verdict,
    no_such_order,
    status_read,
    stream_event,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

from .held_entry_verdict_builders import (
    HALF,
    QTY,
    SENT,
    TIMING,
    ZERO,
    A,
    O,
    S,
    at_seconds,
    make_record,
    read_of,
)

# (name, record, evidence, seconds after sent_at, expected action)
_ROWS: list[tuple[str, HeldEntryRecord, HeldEntryEvidence, float, A]] = [
    # --- RESTING
    (
        "resting, NEW: keep",
        make_record(S.RESTING),
        status_read(O.NEW, ZERO),
        50,
        A.KEEP,
    ),
    (
        "resting, stream NEW: keep",
        make_record(S.RESTING),
        stream_event(O.NEW, ZERO),
        50,
        A.KEEP,
    ),
    (
        "resting, partial: book it",
        make_record(S.RESTING),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.BOOK_PARTIAL,
    ),
    (
        "resting, FILLED: the fill",
        make_record(S.RESTING),
        status_read(O.FILLED, QTY),
        50,
        A.FILL,
    ),
    (
        "resting, CANCELED nothing executed, the bot did not ask: never replaced (D20)",
        make_record(S.RESTING),
        status_read(O.CANCELED, ZERO),
        50,
        A.FALL_BACK_NOT_REPLACED,
    ),
    (
        "resting, EXPIRED: replace within the bound",
        make_record(S.RESTING, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        61,
        A.REPLACE,
    ),
    (
        "resting, REJECTED: replace within the bound (D20)",
        make_record(S.RESTING, placed_at=SENT),
        status_read(O.REJECTED, ZERO),
        61,
        A.REPLACE,
    ),
    (
        "resting, EXPIRED inside the 60 s gap: fall back",
        make_record(S.RESTING, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        59,
        A.FALL_BACK,
    ),
    (
        "resting, EXPIRED, two replacements made: fall back",
        make_record(S.RESTING, replacements=2, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        200,
        A.FALL_BACK,
    ),
    (
        "resting, none: read the trades and the holding first",
        make_record(S.RESTING),
        no_such_order(),
        5000,
        A.READ_TRADES_FIRST,
    ),
    (
        "resting, none after the trades showed nothing: cancel by id and read again",
        make_record(S.RESTING, reconstruction_tried=True),
        no_such_order(),
        5000,
        A.CANCEL_AND_REREAD,
    ),
    (
        "partial, none: the same road, trades first",
        make_record(S.PARTIAL, executed=HALF),
        no_such_order(),
        5000,
        A.READ_TRADES_FIRST,
    ),
    (
        "ending after a vanished order, still none: halt, entry unknown",
        make_record(S.ENDING, reconstruction_tried=True),
        no_such_order(),
        5000,
        A.HALT_ENTRY_UNKNOWN,
    ),
    (
        "resting, EXPIRED exactly 60 s after the placement: replaced",
        make_record(S.RESTING, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        60,
        A.REPLACE,
    ),
    (
        "resting, EXPIRED, one replacement made: still replaced",
        make_record(S.RESTING, replacements=1, placed_at=SENT),
        status_read(O.EXPIRED, ZERO),
        200,
        A.REPLACE,
    ),
    # --- PARTIAL
    (
        "partial, the same quantity again: keep",
        make_record(S.PARTIAL, executed=HALF),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.KEEP,
    ),
    (
        "partial, more executed: book it",
        make_record(S.PARTIAL, executed=HALF),
        status_read(O.PARTIALLY_FILLED, Decimal("0.0080")),
        50,
        A.BOOK_PARTIAL,
    ),
    (
        "partial, FILLED: the fill",
        make_record(S.PARTIAL, executed=HALF),
        status_read(O.FILLED, QTY),
        50,
        A.FILL,
    ),
    (
        "partial, CANCELED with a quantity executed: hold what filled",
        make_record(S.PARTIAL, executed=HALF),
        status_read(O.CANCELED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    (
        "partial, EXPIRED with a quantity executed: hold what filled",
        make_record(S.PARTIAL, executed=HALF),
        status_read(O.EXPIRED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    (
        "resting, ended with a quantity the record had not seen: hold what filled",
        make_record(S.RESTING),
        status_read(O.CANCELED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    # --- ENDING: the bot cancelled
    (
        "ending, CANCELED nothing executed: ended by the bot's own cancel",
        make_record(S.ENDING),
        status_read(O.CANCELED, ZERO),
        50,
        A.END_NOTHING_FILLED,
    ),
    (
        "ending, none: proven by the read, nothing filled",
        make_record(S.ENDING),
        no_such_order(),
        50,
        A.END_NOTHING_FILLED,
    ),
    (
        "ending, FILLED: a cancel racing a fill is a fill (R6)",
        make_record(S.ENDING),
        status_read(O.FILLED, QTY),
        50,
        A.FILL,
    ),
    (
        "ending, CANCELED but a quantity executed: hold what filled",
        make_record(S.ENDING),
        status_read(O.CANCELED, HALF),
        50,
        A.HOLD_WHAT_FILLED,
    ),
    (
        "ending, the order still open: ask for the cancel again",
        make_record(S.ENDING),
        status_read(O.NEW, ZERO),
        50,
        A.RETRY_CANCEL,
    ),
    (
        "ending, the open order grew: book it",
        make_record(S.ENDING),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.BOOK_PARTIAL,
    ),
    (
        "ending, still partly filled, nothing new: ask for the cancel again",
        make_record(S.ENDING, executed=HALF),
        status_read(O.PARTIALLY_FILLED, HALF),
        50,
        A.RETRY_CANCEL,
    ),
    (
        "ending, EXPIRED nothing executed: ended",
        make_record(S.ENDING),
        status_read(O.EXPIRED, ZERO),
        50,
        A.END_NOTHING_FILLED,
    ),
    (
        "ending, REJECTED nothing executed: ended",
        make_record(S.ENDING),
        status_read(O.REJECTED, ZERO),
        50,
        A.END_NOTHING_FILLED,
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


@pytest.mark.parametrize("state", [S.FILLED, S.ENDED])
@pytest.mark.parametrize("status", [None, O.NEW, O.FILLED, O.CANCELED, O.EXPIRED])
def test_a_terminal_record_is_never_acted_on_again(
    state: S, status: OrderStatus | None
) -> None:
    record = make_record(state)
    assert (
        held_entry_verdict(record, read_of(status), at_seconds(500), TIMING) is A.KEEP
    )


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
    record = make_record(S.RESTING, placed_at=SENT)
    action = held_entry_verdict(
        record, status_read(O.EXPIRED, HALF), at_seconds(500), TIMING
    )
    assert action is A.HOLD_WHAT_FILLED


def test_a_partly_filled_order_that_the_stream_says_expired_is_held_not_replaced() -> (
    None
):
    record = make_record(S.RESTING, placed_at=SENT)
    action = held_entry_verdict(
        record, stream_event(O.EXPIRED, HALF), at_seconds(99), TIMING
    )
    assert action is A.HOLD_WHAT_FILLED
