"""`EPIC-049C` — a held entry's intent is a valid, frozen order shape (decision D4, D5)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.time_in_force import (
    TimeInForce,
)


def _intent(**changes: object) -> HeldEntryIntent:
    values: dict[str, object] = {
        "side": OrderSide.BUY,
        "price": Decimal("1346.00"),
        "quantity": Decimal("0.0100"),
        "locked_capital": Decimal("13.46"),
    }
    values.update(changes)
    return HeldEntryIntent(**values)  # type: ignore[arg-type]


def test_a_valid_intent_rests_until_it_fills() -> None:
    intent = _intent()
    assert intent.time_in_force is TimeInForce.GTC
    assert intent.reduce_only is False


@pytest.mark.parametrize(
    "changes",
    [
        {"price": Decimal(0)},
        {"quantity": Decimal(-1)},
        {"locked_capital": Decimal(0)},
        {"reduce_only": True},
        {"time_in_force": TimeInForce.IOC},
    ],
)
def test_an_intent_that_cannot_open_a_position_is_refused(
    changes: dict[str, object],
) -> None:
    with pytest.raises(ValueError):
        _intent(**changes)


def test_an_intent_is_frozen() -> None:
    with pytest.raises(FrozenInstanceError):
        _intent().price = Decimal(1)  # type: ignore[misc]
