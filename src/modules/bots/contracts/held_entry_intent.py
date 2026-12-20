"""`EPIC-049C` — what a kind asks the exchange to hold for its entry (decision D4, D5).

A kind that has a trigger price and can hold its entry as a resting order declares it with one of
these (`IBotKind.held_entry`); a kind that cannot returns `None` and keeps the sampled gate. The
value is the order's shape and nothing else: placing it, checking it and replacing it are the
keeper's (`EPIC-049D`), deciding its price and size is the kind's.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.time_in_force import (
    TimeInForce,
)


@dataclass(frozen=True, slots=True)
class HeldEntryIntent:
    """One resting `LIMIT` order that opens the bot's position when the price reaches it."""

    #: BUY opens a long (Spot, Futures LONG), SELL a short (Futures SHORT).
    side: OrderSide
    #: The limit price: the trigger, rounded to the tick in the better direction.
    price: Decimal
    #: The base quantity: the plan's opening trade at `price`.
    quantity: Decimal
    #: What the resting order locks on the exchange, in the quote asset (R8: `price x quantity`
    #: on Spot, that over the leverage on Futures). The owner budget registers it at placement.
    locked_capital: Decimal
    time_in_force: TimeInForce = TimeInForce.GTC
    #: An entry opens a position: never reduce-only.
    reduce_only: bool = False

    def __post_init__(self) -> None:
        if self.price <= 0 or self.quantity <= 0 or self.locked_capital <= 0:
            raise ValueError(
                "a held entry's price, quantity and locked capital are positive"
            )
        if self.reduce_only:
            raise ValueError("a held entry opens a position, it is never reduce-only")
        if self.time_in_force is not TimeInForce.GTC:
            raise ValueError("a held entry rests until it fills: time in force is GTC")
