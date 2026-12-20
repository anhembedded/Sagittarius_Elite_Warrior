"""`EPIC-049D` — what the held-entry keeper needs from the bot that holds the entry (decision D6, D10).

The keeper knows no kind: the clock, a new client id, the facts that decide whether a replacement
is still wanted, the record's storage and the words to tell the owner come through this port, so a
second kind that holds an entry writes one adapter.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
)


class HeldEntryNoticeKind(str, Enum):
    """What the owner is told about a held entry; the words are `EPIC-049H`'s."""

    REPLACED = "replaced"
    FELL_BACK_CANCELLED_BY_OTHERS = "fell_back_cancelled_by_others"
    FELL_BACK_ENDED = "fell_back_ended"
    FELL_BACK_REFUSED = "fell_back_refused"
    FELL_BACK_RESENDS_SPENT = "fell_back_resends_spent"
    CANNOT_VERIFY = "cannot_verify"
    PARTIAL_FILL = "partial_fill"
    FILLED = "filled"
    ENDED_HOLDING = "ended_holding"
    ENTRY_UNKNOWN = "entry_unknown"


@dataclass(frozen=True, slots=True)
class HeldEntryNotice:
    """One thing to tell the owner, once."""

    kind: HeldEntryNoticeKind
    detail: str = ""


class IHeldEntryHost(ABC):
    """The bot's side of its held entry."""

    @abstractmethod
    def now(self) -> datetime:
        """The wall-clock moment, timezone-aware."""

    @abstractmethod
    def new_client_order_id(self) -> str:
        """A fresh client id for the bot's own order (`SEW-{tag}-{hex10}`)."""

    @abstractmethod
    def replacement_allowed(self) -> bool:
        """Whether a replacement is still wanted: the price is still on the worse side of the
        trigger (fresh book), trading is on and the owner budget registers (decision D10)."""

    @abstractmethod
    def load_record(self) -> HeldEntryRecord | None:
        """The bot's saved record, or `None` for a sampled bot."""

    @abstractmethod
    def save_record(self, record: HeldEntryRecord | None) -> bool:
        """Save the record (before the order is sent), or drop it with `None`; answers whether the
        store took it. An order is never sent, and a cancel never asked for, on a record that is
        only in memory (decision D7: record, then send)."""

    @abstractmethod
    def tell(self, notice: HeldEntryNotice) -> None:
        """Tell the owner."""
