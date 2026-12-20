"""`EPIC-049C` — `IBotKind.held_entry` is closed by default and one override opts a kind in.

A kind that does not declare it keeps the sampled gate and no implementer changes (`BUG-026`):
the kinds below implement only the port's abstract members."""

from __future__ import annotations

from decimal import Decimal
from typing import cast

from Sagittarius_Elite_Warrior.src.core.vo.market_type import MarketType
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_executor import (
    IBotExecutorFactory,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_kind import IBotKind
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_kind_inputs import (
    BotKindInputs,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_overlay import BotOverlay
from Sagittarius_Elite_Warrior.src.modules.bots.domain.verdict import Verdict
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide

#: `held_entry` of these kinds never reads its argument.
_NO_INPUTS = cast(BotKindInputs, None)


class _SilentKind(IBotKind):
    """A kind that declares only what the port makes abstract."""

    @property
    def kind_id(self) -> str:
        return "silent"

    def supported_profiles(self) -> frozenset[MarketType]:
        return frozenset()

    def validate(self, inputs: BotKindInputs) -> tuple[Verdict, ...]:
        return ()

    def overlay(self, inputs: BotKindInputs) -> BotOverlay:
        raise AssertionError("not drawn here")

    def executor_factory(self) -> IBotExecutorFactory:
        raise AssertionError("not run here")


class _HoldingKind(_SilentKind):
    """A kind that opts in: a buy limit at its trigger."""

    def held_entry(self, inputs: BotKindInputs) -> HeldEntryIntent | None:
        return HeldEntryIntent(
            side=OrderSide.BUY,
            price=Decimal("1346.00"),
            quantity=Decimal("0.0100"),
            locked_capital=Decimal("13.46"),
        )


def test_a_kind_that_declares_nothing_holds_no_entry() -> None:
    assert _SilentKind().held_entry(_NO_INPUTS) is None


def test_a_kind_that_overrides_it_returns_its_intent() -> None:
    intent = _HoldingKind().held_entry(_NO_INPUTS)
    assert intent is not None
    assert intent.side is OrderSide.BUY and intent.price == Decimal("1346.00")


def test_the_method_is_concrete_so_no_implementer_had_to_change() -> None:
    assert "held_entry" not in IBotKind.__abstractmethods__
