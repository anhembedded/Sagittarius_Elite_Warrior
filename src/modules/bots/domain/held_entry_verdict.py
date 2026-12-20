"""`EPIC-049C` — what to do about a held entry, given what the exchange just said (decision §5).

One pure function: `held_entry_verdict(record, evidence, now, timing)` answers with one action,
and the keeper (`EPIC-049D`) carries it out. It is the decision's verdict table, row by row, and
nothing else decides: no clock (`now` is an argument), no I/O, no port. Its rules (§5, D7, D9,
D10, D20, D23):

  · the exchange's answer to a status read by client id is the evidence; **absence from an open
    list is not** (D9a), and a cancel's `already_gone` is not (D9b: R6 saw `-2011` on an order
    that had filled), so neither is an input here;
  · **unread never acts** (D9c): it yields "keep" or the unread alert, nothing that sends,
    cancels, replaces, fills or falls back;
  · a send whose answer was lost is read, not resent, until `sent_at` plus `resend_after` has
    passed and a second read after it still says there is no such order (review round 1,
    blocker 1: an ended order's id is reusable, R2, so an early resend could buy twice); a
    duplicate answer means the first order stands;
  · an order the bot did not ask to cancel and that the exchange cancelled is the owner's will
    and is never replaced (D20): "asked by the bot" is `record.state is ENDING`;
  · `EXPIRED` and `REJECTED` with nothing executed are replaced within the bound (D10), and the
    keeper downgrades `REPLACE` to `FALL_BACK` when the price, trading or the budget no longer
    allow it: those are facts the keeper reads, not the record's.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
    HeldEntryTiming,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
    is_terminal,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

_S = HeldEntryState

#: Reads after the window that must all say "no such order" before the same id is resent.
_NONE_READS_BEFORE_RESEND = 2


class EvidenceKind(str, Enum):
    """Where what the bot knows came from."""

    STREAM_EVENT = "stream_event"
    STATUS_READ = "status_read"
    UNREAD = "unread"
    DUPLICATE_REFUSED = "duplicate_refused"


class HeldEntryAction(str, Enum):
    """What the keeper does next."""

    KEEP = "keep"
    ADOPT_RESTING = "adopt_resting"
    ADOPT_PARTIAL = "adopt_partial"
    ADOPT_FIRST_ORDER = "adopt_first_order"
    BOOK_PARTIAL = "book_partial"
    FILL = "fill"
    HOLD_WHAT_FILLED = "hold_what_filled"
    WAIT_FOR_WINDOW = "wait_for_window"
    READ_AGAIN = "read_again"
    RESEND_SAME_ID = "resend_same_id"
    REPLACE = "replace"
    FALL_BACK = "fall_back"
    FALL_BACK_NOT_REPLACED = "fall_back_not_replaced"
    RETRY_CANCEL = "retry_cancel"
    END_NOTHING_FILLED = "end_nothing_filled"
    READ_TRADES_FIRST = "read_trades_first"
    HALT_ENTRY_UNKNOWN = "halt_entry_unknown"
    ALERT_UNREAD = "alert_unread"


@dataclass(frozen=True, slots=True)
class HeldEntryEvidence:
    """What was heard of the order: a stream event, a status read, a refusal as a duplicate, or
    nothing readable."""

    kind: EvidenceKind
    #: The order's status; `None` on a status read means the exchange holds no such order.
    status: OrderStatus | None = None
    executed: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if self.kind is EvidenceKind.STREAM_EVENT and self.status is None:
            raise ValueError("a stream event carries the order's status")
        if self.executed < 0:
            raise ValueError("an executed quantity is not negative")


def stream_event(
    status: OrderStatus, executed: Decimal = Decimal(0)
) -> HeldEntryEvidence:
    """A user-stream event for the order."""
    return HeldEntryEvidence(EvidenceKind.STREAM_EVENT, status, executed)


def status_read(
    status: OrderStatus | None, executed: Decimal = Decimal(0)
) -> HeldEntryEvidence:
    """The exchange's answer to a read by client id; `None` is "no such order"."""
    return HeldEntryEvidence(EvidenceKind.STATUS_READ, status, executed)


def unread() -> HeldEntryEvidence:
    """The exchange could not be asked (an error, a rate limit, a closed weight gate)."""
    return HeldEntryEvidence(EvidenceKind.UNREAD)


def duplicate_refused() -> HeldEntryEvidence:
    """A resend was refused as a duplicate: the first order stands."""
    return HeldEntryEvidence(EvidenceKind.DUPLICATE_REFUSED)


def held_entry_verdict(
    record: HeldEntryRecord,
    evidence: HeldEntryEvidence,
    now: datetime,
    timing: HeldEntryTiming,
) -> HeldEntryAction:
    """The action for `record` given `evidence` at `now`."""
    if is_terminal(record.state):
        return HeldEntryAction.KEEP
    if evidence.kind is EvidenceKind.UNREAD:
        return _for_unread(record, timing)
    if evidence.kind is EvidenceKind.DUPLICATE_REFUSED:
        return (
            HeldEntryAction.ADOPT_FIRST_ORDER
            if record.state is _S.SENDING
            else HeldEntryAction.KEEP
        )
    if evidence.status is None:
        return _for_no_such_order(record, now, timing)
    return _for_status(record, evidence.status, evidence.executed, now, timing)


def _for_unread(record: HeldEntryRecord, timing: HeldEntryTiming) -> HeldEntryAction:
    """Nothing is known: nothing acts, and the alert comes at the Nth read in a row (D23)."""
    if record.unread_reads + 1 >= timing.unread_alert_after:
        return HeldEntryAction.ALERT_UNREAD
    return HeldEntryAction.KEEP


def _for_no_such_order(
    record: HeldEntryRecord, now: datetime, timing: HeldEntryTiming
) -> HeldEntryAction:
    """The exchange holds no order under the id (a status read answered `None`)."""
    if record.state is _S.ENDING:
        return HeldEntryAction.END_NOTHING_FILLED
    if record.state is _S.SENDING:
        return _for_a_send_not_found(record, now, timing)
    if not record.reconstruction_tried:
        return HeldEntryAction.READ_TRADES_FIRST
    return HeldEntryAction.HALT_ENTRY_UNKNOWN


def _for_a_send_not_found(
    record: HeldEntryRecord, now: datetime, timing: HeldEntryTiming
) -> HeldEntryAction:
    """The send's answer was lost and the order is not there yet: wait out the window, read
    twice, and only then send the same id again, at most `max_resends` times."""
    if now < record.sent_at + timing.resend_after:
        return HeldEntryAction.WAIT_FOR_WINDOW
    if record.none_reads_after_window + 1 < _NONE_READS_BEFORE_RESEND:
        return HeldEntryAction.READ_AGAIN
    if record.resends >= timing.max_resends:
        return HeldEntryAction.FALL_BACK
    return HeldEntryAction.RESEND_SAME_ID


def _for_status(
    record: HeldEntryRecord,
    status: OrderStatus,
    reported_executed: Decimal,
    now: datetime,
    timing: HeldEntryTiming,
) -> HeldEntryAction:
    executed = max(record.executed, reported_executed)
    if status is OrderStatus.FILLED:
        return HeldEntryAction.FILL
    if status in (OrderStatus.NEW, OrderStatus.PARTIALLY_FILLED):
        return _for_an_open_order(record, status, executed)
    if status in (OrderStatus.CANCELED, OrderStatus.EXPIRED, OrderStatus.REJECTED):
        return _for_an_ended_order(record, status, executed, now, timing)
    return HeldEntryAction.KEEP


def _for_an_open_order(
    record: HeldEntryRecord, status: OrderStatus, executed: Decimal
) -> HeldEntryAction:
    if record.state is _S.ENDING:
        return HeldEntryAction.RETRY_CANCEL
    if record.state is _S.SENDING:
        return (
            HeldEntryAction.ADOPT_PARTIAL
            if status is OrderStatus.PARTIALLY_FILLED
            else HeldEntryAction.ADOPT_RESTING
        )
    if executed > record.executed:
        return HeldEntryAction.BOOK_PARTIAL
    return HeldEntryAction.KEEP


def _for_an_ended_order(
    record: HeldEntryRecord,
    status: OrderStatus,
    executed: Decimal,
    now: datetime,
    timing: HeldEntryTiming,
) -> HeldEntryAction:
    if executed > 0:
        return HeldEntryAction.HOLD_WHAT_FILLED
    if record.state is _S.ENDING:
        return HeldEntryAction.END_NOTHING_FILLED
    if status is OrderStatus.CANCELED:
        return HeldEntryAction.FALL_BACK_NOT_REPLACED
    return _replace_or_fall_back(record, now, timing)


def _replace_or_fall_back(
    record: HeldEntryRecord, now: datetime, timing: HeldEntryTiming
) -> HeldEntryAction:
    within_count = record.replacements < timing.max_replacements
    gap_passed = (
        record.placed_at is None
        or now - record.placed_at >= timing.min_gap_between_placements
    )
    if within_count and gap_passed:
        return HeldEntryAction.REPLACE
    return HeldEntryAction.FALL_BACK
