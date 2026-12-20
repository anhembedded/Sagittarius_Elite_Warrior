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
  · an order that vanished after it was acknowledged is searched for in the order's trades and the
    holding, then cancelled by id and read again, and only then halts (`ENTRY_UNKNOWN`);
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
    CANCEL_AND_REREAD = "cancel_and_reread"
    HALT_ENTRY_UNKNOWN = "halt_entry_unknown"
    ALERT_UNREAD = "alert_unread"


@dataclass(frozen=True, slots=True)
class HeldEntryEvidence:
    """What was heard of the order: a stream event, a status read, a refusal as a duplicate, or
    nothing readable."""

    kind: EvidenceKind
    #: The cumulative executed quantity the exchange reported with `status`. There is no default,
    #: here or in the helpers: an omitted zero would turn a partly filled `EXPIRED` order into a
    #: replacement (review). Evidence that carries no order (unread, duplicate) says zero.
    executed: Decimal
    #: The order's status; `None` on a status read means the exchange holds no such order.
    status: OrderStatus | None = None

    def __post_init__(self) -> None:
        if self.kind is EvidenceKind.STREAM_EVENT and self.status is None:
            raise ValueError("a stream event carries the order's status")
        if self.executed < 0:
            raise ValueError("an executed quantity is not negative")
        if self.status is OrderStatus.NEW and self.executed != 0:
            raise ValueError("an order that is NEW has nothing executed")
        if (
            self.status in (OrderStatus.PARTIALLY_FILLED, OrderStatus.FILLED)
            and self.executed <= 0
        ):
            raise ValueError(
                f"an order that is {self.status.value} has a quantity executed"
            )


def stream_event(status: OrderStatus, executed: Decimal) -> HeldEntryEvidence:
    """A user-stream event for the order, with the cumulative executed quantity it reports (no
    default: an omitted zero would turn a partly filled expiry into a replacement)."""
    return HeldEntryEvidence(EvidenceKind.STREAM_EVENT, executed, status)


def status_read(status: OrderStatus, executed: Decimal) -> HeldEntryEvidence:
    """The exchange's answer to a read by client id, with the executed quantity it reports."""
    return HeldEntryEvidence(EvidenceKind.STATUS_READ, executed, status)


def no_such_order() -> HeldEntryEvidence:
    """The exchange answered that it holds no order under the id."""
    return HeldEntryEvidence(EvidenceKind.STATUS_READ, Decimal(0))


def unread() -> HeldEntryEvidence:
    """The exchange could not be asked (an error, a rate limit, a closed weight gate)."""
    return HeldEntryEvidence(EvidenceKind.UNREAD, Decimal(0))


def duplicate_refused() -> HeldEntryEvidence:
    """A resend was refused as a duplicate: the first order stands."""
    return HeldEntryEvidence(EvidenceKind.DUPLICATE_REFUSED, Decimal(0))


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
    return _for_status(record, evidence, now, timing)


def _for_unread(record: HeldEntryRecord, timing: HeldEntryTiming) -> HeldEntryAction:
    """Nothing is known: nothing acts, and the alert comes at the Nth read in a row (D23)."""
    if record.unread_reads + 1 >= timing.unread_alert_after:
        return HeldEntryAction.ALERT_UNREAD
    return HeldEntryAction.KEEP


def _for_no_such_order(
    record: HeldEntryRecord, now: datetime, timing: HeldEntryTiming
) -> HeldEntryAction:
    """The exchange holds no order under the id (a status read answered `None`).

    An acknowledged order that vanished has three steps (§5): the keeper reads the order's trades
    and the holding (`READ_TRADES_FIRST`), sets `reconstruction_tried` when they show nothing, then
    cancels by id and reads again (`CANCEL_AND_REREAD`, which moves the record to `ENDING`); a
    read that still answers `None` then halts (`HALT_ENTRY_UNKNOWN`), because replacing an order
    that may have filled could buy twice. A cancel the bot asked for on a healthy order that then
    reads `None` is simply proven gone."""
    if record.state is _S.SENDING:
        return _for_a_send_not_found(record, now, timing)
    if record.state is _S.ENDING:
        if record.reconstruction_tried:
            return HeldEntryAction.HALT_ENTRY_UNKNOWN
        return HeldEntryAction.END_NOTHING_FILLED
    if not record.reconstruction_tried:
        return HeldEntryAction.READ_TRADES_FIRST
    return HeldEntryAction.CANCEL_AND_REREAD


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
    evidence: HeldEntryEvidence,
    now: datetime,
    timing: HeldEntryTiming,
) -> HeldEntryAction:
    status = evidence.status
    if status is OrderStatus.FILLED:
        return HeldEntryAction.FILL
    if status in (OrderStatus.NEW, OrderStatus.PARTIALLY_FILLED):
        return _for_an_open_order(record, evidence)
    if status in (OrderStatus.CANCELED, OrderStatus.EXPIRED, OrderStatus.REJECTED):
        return _for_an_ended_order(record, evidence, now, timing)
    return HeldEntryAction.KEEP


def _for_an_open_order(
    record: HeldEntryRecord, evidence: HeldEntryEvidence
) -> HeldEntryAction:
    """The order stands. While a cancel is pending the keeper books any growth of `executed` and
    asks for the cancel again on its next beat (`BOOK_PARTIAL`, else `RETRY_CANCEL`)."""
    grew = evidence.executed > record.executed
    if record.state is _S.ENDING:
        return HeldEntryAction.BOOK_PARTIAL if grew else HeldEntryAction.RETRY_CANCEL
    if record.state is _S.SENDING:
        return (
            HeldEntryAction.ADOPT_PARTIAL
            if evidence.status is OrderStatus.PARTIALLY_FILLED
            else HeldEntryAction.ADOPT_RESTING
        )
    return HeldEntryAction.BOOK_PARTIAL if grew else HeldEntryAction.KEEP


def _for_an_ended_order(
    record: HeldEntryRecord,
    evidence: HeldEntryEvidence,
    now: datetime,
    timing: HeldEntryTiming,
) -> HeldEntryAction:
    if max(record.executed, evidence.executed) > 0:
        return HeldEntryAction.HOLD_WHAT_FILLED
    if record.state is _S.ENDING:
        return HeldEntryAction.END_NOTHING_FILLED
    if evidence.status is OrderStatus.CANCELED:
        return HeldEntryAction.FALL_BACK_NOT_REPLACED
    return _replace_or_fall_back(record, now, timing)


def _replace_or_fall_back(
    record: HeldEntryRecord, now: datetime, timing: HeldEntryTiming
) -> HeldEntryAction:
    """D10: at most `max_replacements`, and at least `min_gap_between_placements` since the last
    placement, which for the first order of the episode is its `sent_at`."""
    within_count = record.replacements < timing.max_replacements
    last_placement = record.placed_at or record.sent_at
    gap_passed = now - last_placement >= timing.min_gap_between_placements
    if within_count and gap_passed:
        return HeldEntryAction.REPLACE
    return HeldEntryAction.FALL_BACK
