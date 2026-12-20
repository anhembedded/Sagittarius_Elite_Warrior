"""`EPIC-049D` — a held entry is armed only on the worse side of the market, inside the exchange's
price band, with the balance and the budget to hold it (decision D6, D14; probe R1)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_arming import (
    ArmFacts,
    judge_arm,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_kind_inputs import PriceBand
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide

#: Binance Spot ETHUSDT's `PERCENT_PRICE_BY_SIDE`, read on mainnet and the testnet (R1).
BAND = PriceBand(Decimal("0.5"), Decimal("1.2"), Decimal("0.8"), Decimal(2))


def _intent(side: OrderSide = OrderSide.BUY, price: str = "1346") -> HeldEntryIntent:
    return HeldEntryIntent(
        side=side,
        price=Decimal(price),
        quantity=Decimal("0.01"),
        locked_capital=Decimal("13.46"),
    )


def _facts(**changes: object) -> ArmFacts:
    values: dict[str, object] = {
        "price": Decimal(1551),
        "price_band": BAND,
        "free_quote": Decimal(100),
        "trading_on": True,
        "budget_registers": True,
    }
    values.update(changes)
    return ArmFacts(**values)  # type: ignore[arg-type]


def test_the_owners_case_is_armed() -> None:
    """`q4ndgx`: a trigger of 1,346 against a market near 1,551 (0.868 of it)."""
    assert judge_arm(_intent(), _facts()).arm is True


@pytest.mark.parametrize("price", ["1346", "1300"])
def test_a_buy_at_or_past_its_limit_is_not_rested(price: str) -> None:
    judged = judge_arm(_intent(), _facts(price=Decimal(price)))
    assert judged.arm is False and "fill at once" in judged.reason


def test_a_sell_is_rested_above_the_market_only() -> None:
    sell = _intent(OrderSide.SELL, "1600")
    assert judge_arm(sell, _facts(price=Decimal(1551))).arm is True
    assert judge_arm(sell, _facts(price=Decimal(1600))).arm is False


def test_a_limit_below_half_the_market_is_refused_by_the_band_before_the_network() -> (
    None
):
    judged = judge_arm(_intent(price="700"), _facts())
    assert judged.arm is False and "price band" in judged.reason


def test_the_band_edge_itself_is_inside() -> None:
    assert judge_arm(_intent(price="775.5"), _facts()).arm is True  # exactly 0.5 x 1551


def test_a_venue_with_no_band_is_not_judged_on_it() -> None:
    assert judge_arm(_intent(price="700"), _facts(price_band=None)).arm is True


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"free_quote": None}, "could not be read"),
        ({"free_quote": Decimal(10)}, "short"),
        ({"trading_on": False}, "switched off"),
        ({"budget_registers": False}, "budget"),
    ],
)
def test_what_the_bot_cannot_pay_or_may_not_spend_waits_on_the_sampled_gate(
    changes: dict[str, object], words: str
) -> None:
    judged = judge_arm(_intent(), _facts(**changes))
    assert judged.arm is False and words in judged.reason


def test_the_first_reason_is_the_side_of_the_market() -> None:
    judged = judge_arm(_intent(), _facts(price=Decimal(1300), free_quote=None))
    assert "fill at once" in judged.reason
