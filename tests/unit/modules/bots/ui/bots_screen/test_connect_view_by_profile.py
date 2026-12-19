"""`EPIC-039J` — what the Connect step says the balance is for, and when it was read.

@details A Spot balance is spent; a Futures balance is lent to positions as margin. The Spot
sentence is the one it always was, pinned at its start; the Futures one names margin; the line ends with the time the account was read (`BOT-239`, E1 of the venue-account decision)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.connect_view import (
    connected_view,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_venue_account_snapshot import (
    a_venue_account_snapshot,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.account_source import (
    AccountSource,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.value_formatter import write_value
from sagittarius_engine.extensions.pyside_mvc.workbench import ColumnKind


def test_a_spot_account_is_available_as_it_always_said() -> None:
    snapshot = replace(
        a_venue_account_snapshot(available=1500), source=AccountSource.SPOT_TESTNET
    )

    assert connected_view(snapshot).detail.startswith(
        "1,500.00 USDT available · key can trade"
    )


def test_a_futures_account_is_available_as_margin() -> None:
    snapshot = replace(
        a_venue_account_snapshot(available=1500), source=AccountSource.FUTURES_TESTNET
    )

    assert connected_view(snapshot).detail.startswith(
        "1,500.00 USDT available as margin · key can trade"
    )


def test_the_line_says_when_the_account_was_read() -> None:
    """A figure read earlier must not look live (`domain-truth-rule.md`, truthful UI; BOT-239, E1 of the venue-account decision)."""
    earlier = datetime(2026, 12, 19, 19, 13, 28, tzinfo=UTC)
    later = earlier + timedelta(minutes=7)
    first = connected_view(replace(a_venue_account_snapshot(), read_at=earlier)).detail
    second = connected_view(replace(a_venue_account_snapshot(), read_at=later)).detail

    assert first.endswith(f" · read {write_value(ColumnKind.TIMESTAMP, earlier)}")
    assert first != second
