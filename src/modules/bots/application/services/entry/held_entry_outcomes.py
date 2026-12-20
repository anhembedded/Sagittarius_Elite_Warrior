"""`EPIC-049D` — how often a held entry is read, and what each outcome does to its record.

Pure pieces of the keeper (`held_entry_keeper.py`), split out so that file stays under the size
ceiling and each rule has one home: the cadence of the reads (decision D9, D23) and the record and
the notice an outcome (a partial fill, a fill, an end holding a quantity) leaves.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryEndCause,
    HeldEntryRecord,
    HeldEntryTiming,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_host import (
    HeldEntryNotice,
    HeldEntryNoticeKind,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryEvent,
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

#: The bot's price watch beat (`bot_price_watch.CHECK_EVERY_SECONDS`, pinned by a test).
BEAT_SECONDS = 5.0
#: The status read of a resting order, every 45 s (decision D9).
CHECK_EVERY_BEATS = 9
#: While a send's answer is lost, or a cancel is pending, the order is read every beat.
BUSY_CHECK_EVERY_BEATS = 1
#: A bot that cannot read its order retries every 30 minutes (decision D23).
UNREAD_RETRY_EVERY_BEATS = 360

_ENDED_CAUSE: dict[OrderStatus, HeldEntryEndCause] = {
    OrderStatus.CANCELED: HeldEntryEndCause.CANCELLED_BY_OTHERS,
    OrderStatus.EXPIRED: HeldEntryEndCause.EXPIRED,
    OrderStatus.REJECTED: HeldEntryEndCause.REJECTED,
}


def beats_between_reads(record: HeldEntryRecord, timing: HeldEntryTiming) -> int:
    """How many beats pass between two reads of the order in this state: every beat while a
    send's answer is lost or a cancel pends, 45 s for a resting order, and 30 minutes whenever
    reads keep failing or the order could not be found after the search (decision D23)."""
    gave_up_finding_it = (
        record.state is HeldEntryState.ENDING and record.reconstruction_tried
    )
    if record.unread_reads >= timing.unread_alert_after or gave_up_finding_it:
        return UNREAD_RETRY_EVERY_BEATS
    if record.state in (HeldEntryState.SENDING, HeldEntryState.ENDING):
        return BUSY_CHECK_EVERY_BEATS
    return CHECK_EVERY_BEATS


def after_partial_fill(
    record: HeldEntryRecord, executed: Decimal, now: datetime
) -> tuple[HeldEntryRecord, HeldEntryNotice | None]:
    """The record with more executed, and the notice of the first partial fill (said once)."""
    first = record.partial_since is None
    booked = record.partly_filled(executed, now)
    notice = (
        HeldEntryNotice(HeldEntryNoticeKind.PARTIAL_FILL, str(booked.executed))
        if first
        else None
    )
    return booked, notice


def after_fill(record: HeldEntryRecord) -> tuple[HeldEntryRecord, HeldEntryNotice]:
    """The record filled whole, and the notice of it."""
    filled = record.with_executed(record.quantity).moved(HeldEntryEvent.FILLED)
    return filled, HeldEntryNotice(HeldEntryNoticeKind.FILLED)


def after_end_holding(
    record: HeldEntryRecord, status: OrderStatus | None, executed: Decimal
) -> tuple[HeldEntryRecord, HeldEntryNotice]:
    """The record of an order that ended with a quantity executed, and the notice of it."""
    cause = _ENDED_CAUSE.get(
        status or OrderStatus.CANCELED, HeldEntryEndCause.CANCELLED_BY_OTHERS
    )
    return record.with_executed(executed).ended(cause), HeldEntryNotice(
        HeldEntryNoticeKind.ENDED_HOLDING, str(executed)
    )
