"""`EPIC-049D` — whether a held entry may be armed now (decision D6, D14).

One pure function over facts the caller has read: it answers "arm" or the one reason not to, in the
words the bot says once and then waits on the sampled gate. The order of the checks is the order
of the decision: the side of the market first (an order that would fill at once is never rested:
at or past the trigger the gate is already open), then what the exchange would refuse before the
network (the price band, R1: a Spot buy limit under 0.5 x the 5-minute average is refused), then
what the bot cannot pay or may not spend.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_kind_inputs import PriceBand
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide


@dataclass(frozen=True, slots=True)
class ArmFacts:
    """What the caller read before asking."""

    #: The book price, read fresh.
    price: Decimal
    #: The venue's price band, or `None` when it publishes none (then the band was not judged).
    price_band: PriceBand | None
    #: The free quote balance, or `None` when it could not be read.
    free_quote: Decimal | None
    trading_on: bool
    budget_registers: bool


@dataclass(frozen=True, slots=True)
class ArmJudgement:
    """The answer: arm, or the reason the bot waits on the sampled gate instead."""

    arm: bool
    reason: str = ""


_ARM = ArmJudgement(True)


def judge_arm(intent: HeldEntryIntent, facts: ArmFacts) -> ArmJudgement:
    """Whether to send `intent` now, given `facts`."""
    for refusal in (
        _the_side_of_the_market(intent, facts.price),
        _the_price_band(intent, facts),
        _the_balance(intent, facts.free_quote),
        _the_switch_and_budget(facts),
    ):
        if refusal:
            return ArmJudgement(False, refusal)
    return _ARM


def _the_side_of_the_market(intent: HeldEntryIntent, price: Decimal) -> str:
    """A resting order sits strictly on the worse side: above a buy's limit, below a sell's."""
    if intent.side is OrderSide.BUY and price <= intent.price:
        return (
            f"the price {price} is at or below the limit {intent.price}: the entry gate is open, "
            "an order would fill at once"
        )
    if intent.side is OrderSide.SELL and price >= intent.price:
        return (
            f"the price {price} is at or above the limit {intent.price}: the entry gate is open, "
            "an order would fill at once"
        )
    return ""


def _the_price_band(intent: HeldEntryIntent, facts: ArmFacts) -> str:
    band = facts.price_band
    if band is None:
        return ""
    low, high = (
        (band.buy_down, band.buy_up)
        if intent.side is OrderSide.BUY
        else (band.sell_down, band.sell_up)
    )
    if not facts.price * low <= intent.price <= facts.price * high:
        return (
            f"the limit {intent.price} is outside the exchange's price band "
            f"({low} to {high} times {facts.price}) and would be refused"
        )
    return ""


def _the_balance(intent: HeldEntryIntent, free_quote: Decimal | None) -> str:
    if free_quote is None:
        return "the free balance could not be read"
    if free_quote < intent.locked_capital:
        return (
            f"the free balance {free_quote} is short of the {intent.locked_capital} the order "
            "would lock"
        )
    return ""


def _the_switch_and_budget(facts: ArmFacts) -> str:
    if not facts.trading_on:
        return "trading is switched off"
    if not facts.budget_registers:
        return "the owner budget was not registered"
    return ""
