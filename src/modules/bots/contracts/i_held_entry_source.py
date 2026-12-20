"""`EPIC-049D` — where a bot's held entry comes from (decision D4, D15).

The Grid's executor does not know its kind, so the kind's answer to "what order would you hold at
this price" reaches it through this one-method port. The default knows none: a bot built with it
never holds an entry, which is every bot until `EPIC-049E` lets the Spot Grid opt in.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)


class IHeldEntrySource(ABC):
    """What order a bot would hold for its entry, if any."""

    @abstractmethod
    def intent_at(self, price: Decimal) -> HeldEntryIntent | None:
        """The entry order to hold while the book price is `price`, or `None` to keep the sampled
        gate (no trigger, NEUTRAL, a venue whose entry cannot be a limit)."""


class NoHeldEntrySource(IHeldEntrySource):
    """The source of a bot that holds no entry."""

    def intent_at(self, price: Decimal) -> HeldEntryIntent | None:
        return None
