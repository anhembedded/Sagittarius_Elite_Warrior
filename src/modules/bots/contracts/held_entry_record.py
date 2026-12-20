"""`EPIC-049C` — the bot's own account of a held entry order (decision D7, D9, D13).

The record is saved **before** the order is sent, so a crash or a lost answer never leaves an
order nobody knows about, and it is never a safety input: the exchange's answer to a status read
by client id is (decision §5). A replacement is a **new** record with a new client id; the
ids of the episode are kept so a late fill of an earlier order is still attributed to the bot.

`HeldEntryTiming` carries the numbers the verdict needs as arguments, so the verdict has no
clock and no constant of its own that could drift from the exchange's (`recvWindow`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryEvent,
    HeldEntryState,
    next_held_entry_state,
)


class HeldEntryEndCause(str, Enum):
    """Why an `ENDED` entry ended; the values are what the store writes."""

    CANCELLED_BY_OTHERS = "cancelled_by_others"
    EXPIRED = "expired"
    REJECTED = "rejected"
    REFUSED_ON_SEND = "refused_on_send"
    BOT_CANCELLED = "bot_cancelled"
    GAVE_UP = "gave_up"


@dataclass(frozen=True, slots=True)
class HeldEntryTiming:
    """The bounds of the check, given to the verdict (decision D7, D9, D10, D23)."""

    #: A resend or a replacement waits this long after `sent_at`: `recvWindow` (5 s) plus a 5 s
    #: margin, after which the exchange rejects a late request with `-1021` (review round 1).
    resend_after: timedelta = timedelta(seconds=10)
    max_resends: int = 2
    max_replacements: int = 2
    min_gap_between_placements: timedelta = timedelta(seconds=60)
    #: Unread reads in a row before the alert, then at every retry still unread (D23).
    unread_alert_after: int = 6

    def __post_init__(self) -> None:
        if (
            self.max_resends < 0
            or self.max_replacements < 0
            or self.unread_alert_after < 1
        ):
            raise ValueError(
                "a timing bound is not negative, and the alert comes at read 1 or later"
            )


@dataclass(frozen=True, slots=True)
class HeldEntryRecord:
    """One held entry: the order the bot asked for and what it has heard of it."""

    #: The id the order is sent and read under: `SEW-{tag}-{hex10}`.
    client_order_id: str
    #: Every id of this episode, the current one last: a late fill of an earlier one is the bot's.
    episode_ids: tuple[str, ...]
    price: Decimal
    quantity: Decimal
    #: The signing time of the request, or earlier: the resend window counts from it.
    sent_at: datetime
    state: HeldEntryState = HeldEntryState.SENDING
    #: Cumulative executed base quantity; it only grows.
    executed: Decimal = Decimal(0)
    #: Same-id resends of the current id.
    resends: int = 0
    #: Replacements (new ids) made in this episode.
    replacements: int = 0
    #: When the current order was last placed: the 60 s gap between placements counts from it.
    placed_at: datetime | None = None
    #: When the first partial fill was seen: the hourly alert counts from it.
    partial_since: datetime | None = None
    #: Reads in a row that answered nothing readable (D23).
    unread_reads: int = 0
    #: Status reads after the resend window that answered "no such order" (a resend needs two).
    none_reads_after_window: int = 0
    #: Whether the order's trades and the holding were read after a `None` on a resting order.
    reconstruction_tried: bool = False
    #: Whether the price has been inside the range since the fill (`on_range_exit = close`
    #: waits for it, O1b = A; used by `EPIC-049E`).
    range_entered_once: bool = False
    end_cause: HeldEntryEndCause | None = None

    def __post_init__(self) -> None:
        if self.client_order_id not in self.episode_ids:
            raise ValueError("the current client id is one of the episode's ids")
        if self.quantity <= 0 or self.price <= 0:
            raise ValueError("a held entry's price and quantity are positive")
        if not 0 <= self.executed <= self.quantity:
            raise ValueError(
                "the executed quantity is between zero and the order's quantity"
            )

    def moved(self, event: HeldEntryEvent) -> HeldEntryRecord:
        """The record after `event`.

        @raise InvalidHeldEntryTransitionError The table declares no such transition."""
        return replace(self, state=next_held_entry_state(self.state, event))

    def with_executed(self, executed: Decimal) -> HeldEntryRecord:
        """The record with the executed quantity read, never lower than what it already holds."""
        return replace(self, executed=min(max(self.executed, executed), self.quantity))

    def partly_filled(self, executed: Decimal, now: datetime) -> HeldEntryRecord:
        """More of the order executed (also while a cancel is pending): the quantity grows, the
        record is `PARTIAL` (or stays `ENDING`), and the first partial fill is remembered."""
        moved = self.with_executed(executed).moved(HeldEntryEvent.PARTIALLY_FILLED)
        return replace(moved.order_seen(), partial_since=self.partial_since or now)

    def ended(self, cause: HeldEntryEndCause) -> HeldEntryRecord:
        """The record ended by the exchange or by the bot, with its cause."""
        return replace(self.moved(HeldEntryEvent.ORDER_ENDED), end_cause=cause)

    def read_unread(self) -> HeldEntryRecord:
        """One more read that could not be answered."""
        return replace(self, unread_reads=self.unread_reads + 1)

    def read_answered(self) -> HeldEntryRecord:
        """A read that was answered ends the unread streak."""
        return replace(self, unread_reads=0)

    def acknowledged_at(self, now: datetime) -> HeldEntryRecord:
        """The exchange holds the order: `RESTING`, placed `now`, the unread streak over and any
        search for a vanished order forgotten."""
        return replace(
            self.moved(HeldEntryEvent.ACKNOWLEDGED), placed_at=now
        ).order_seen()

    def order_seen(self) -> HeldEntryRecord:
        """A read found the order: the unread streak, the reads of "no such order" and a
        reconstruction in progress start over, so a later disappearance is judged afresh."""
        return replace(
            self,
            unread_reads=0,
            none_reads_after_window=0,
            reconstruction_tried=False,
        )

    def read_none_after_window(self) -> HeldEntryRecord:
        """One more status read, after the resend window, that found no such order."""
        return replace(self, none_reads_after_window=self.none_reads_after_window + 1)

    def reconstruction_done(self) -> HeldEntryRecord:
        """The order's trades and the holding were read and showed nothing."""
        return replace(self, reconstruction_tried=True)

    def resent(self, now: datetime) -> HeldEntryRecord:
        """The same id sent again: the window starts over."""
        return replace(
            self, resends=self.resends + 1, sent_at=now, none_reads_after_window=0
        )

    def replaced_by(self, client_order_id: str, now: datetime) -> HeldEntryRecord:
        """A new record for a new id, with the episode's ids and counters carried over."""
        return HeldEntryRecord(
            client_order_id=client_order_id,
            episode_ids=(*self.episode_ids, client_order_id),
            price=self.price,
            quantity=self.quantity,
            sent_at=now,
            replacements=self.replacements + 1,
            placed_at=now,
            range_entered_once=self.range_entered_once,
        )
