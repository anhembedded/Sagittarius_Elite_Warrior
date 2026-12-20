"""`EPIC-049D` — what the held-entry keeper asks of the exchange (decision D7, D9, §5).

Four questions, each answered in a closed vocabulary so the keeper never reads an exception: place
the order under a saved client id, read it by that id, cancel it, and say how much of it traded.
The two answers that matter most keep "nothing" and "could not ask" apart (`ReadKind.ABSENT` and
`ReadKind.UNREAD`): the verdict never acts on the second (decision §5, D9c).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)


class PlaceAnswer(str, Enum):
    """What sending the entry order came to."""

    #: The exchange holds it (`NEW`).
    PLACED = "placed"
    #: The exchange read the order and refused it (a filter, a balance, a duplicate id).
    REFUSED = "refused"
    #: The answer was lost: the order may be live (`OrderOutcomeUnknownError`).
    UNANSWERED = "unanswered"
    #: The venue's gate or the exchange asked the bot to wait; nothing was sent.
    RATE_LIMITED = "rate_limited"


@dataclass(frozen=True, slots=True)
class PlaceResult:
    """The answer to a placement, with the exchange's words when it refused."""

    answer: PlaceAnswer
    detail: str = ""
    retry_after: timedelta | None = None


class ReadKind(str, Enum):
    """What a read of one order by client id came to."""

    FOUND = "found"
    #: The exchange answered that it holds no such order.
    ABSENT = "absent"
    #: It could not be asked (an error, a rate limit, a closed weight gate).
    UNREAD = "unread"


@dataclass(frozen=True, slots=True)
class OrderReading:
    """One read of the order: its status and the quantity executed, when the exchange answered."""

    kind: ReadKind
    status: OrderStatus | None = None
    executed: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if (self.kind is ReadKind.FOUND) != (self.status is not None):
            raise ValueError("a read carries a status exactly when the order was found")


class CancelAnswer(str, Enum):
    """What asking for a cancel came to."""

    ACCEPTED = "accepted"
    #: The exchange holds no such order: it filled or ended first. Proves nothing (R6): read it.
    GONE = "gone"
    #: Refused, rate limited or lost: ask again, and read.
    UNANSWERED = "unanswered"


class IHeldEntryExchange(ABC):
    """The exchange as the keeper sees it, for one bot's symbol."""

    @abstractmethod
    def place(self, client_order_id: str, intent: HeldEntryIntent) -> PlaceResult:
        """Send the entry order under `client_order_id`, which the caller saved first."""

    @abstractmethod
    def read(self, client_order_id: str) -> OrderReading:
        """The order as the exchange holds it now, read by client id, never from a cache."""

    @abstractmethod
    def cancel(self, client_order_id: str) -> CancelAnswer:
        """Ask for the order to be cancelled."""

    @abstractmethod
    def traded_quantity(self, client_order_id: str, since: datetime) -> Decimal | None:
        """The quantity of the order that traded, rebuilt from the account's trades since
        `since` (a filled order is reconstructible by its order id, R10); `None` when it could
        not be read."""
