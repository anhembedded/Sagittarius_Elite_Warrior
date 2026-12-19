"""`BOT-244` - a symbol's filters and fee are read once a day for the host's planner, never for a confirming read.

The decision record of 2026-12-19 (D4, E5b): the fee is a read of its own, and the host's static read already refreshes the
symbol's rules once a day, so `terms_for` is held per symbol for a day on the host's ports and for nothing else: the read that
confirms a symbol's filters (`fresh_terms_for`) and every other read are passed on, and a failed read is not kept."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.held_order_entry_terms import (
    HELD_TERMS_MAX_AGE_S,
    HeldOrderEntryTerms,
    HeldTermsPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.testing.fake_monotonic_clock import (
    FakeMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.best_bid_ask import (
    BestBidAsk,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.commission_rate import (
    CommissionRate,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_entry_terms import (
    OrderEntryTerms,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.symbol_order_metadata import (
    SymbolOrderMetadata,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.symbol_rules_unavailable_error import (
    SymbolRulesUnavailableError,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_order_entry_terms import (
    FakeOrderEntryTerms,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_venue_trading_ports import (
    FakeVenueTradingPorts,
    fake_venue_ports,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

VENUE = TradingVenue.FUTURES_TESTNET
_AT = datetime(2026, 12, 19, tzinfo=UTC)


def _entry(symbol: str) -> OrderEntryTerms:
    rules = SymbolOrderMetadata(
        symbol=symbol,
        status="TRADING",
        step_size=Decimal("0.001"),
        tick_size=Decimal("0.01"),
        min_notional=Decimal(5),
        quantity_precision=None,
        price_precision=None,
        fetched_at=_AT,
    )
    return OrderEntryTerms(
        rules, CommissionRate(symbol, Decimal("0.0002"), Decimal("0.0004"))
    )


def _held(inner: FakeOrderEntryTerms, clock: FakeMonotonicClock) -> HeldOrderEntryTerms:
    return HeldOrderEntryTerms(inner, clock, HELD_TERMS_MAX_AGE_S)


def test_a_symbols_terms_are_read_once_for_every_bot_of_the_day() -> None:
    inner = FakeOrderEntryTerms(_entry("BTCUSDT"), _entry("ETHUSDT"))
    held = _held(inner, FakeMonotonicClock())

    for _ in range(5):
        held.terms_for("BTCUSDT")
    held.terms_for("ETHUSDT")
    held.terms_for("ETHUSDT")

    assert inner.reads == ["BTCUSDT", "ETHUSDT"]


def test_a_day_later_the_terms_are_read_again() -> None:
    inner = FakeOrderEntryTerms(_entry("BTCUSDT"))
    clock = FakeMonotonicClock()
    held = _held(inner, clock)

    held.terms_for("BTCUSDT")
    clock.advance(HELD_TERMS_MAX_AGE_S - 1)
    held.terms_for("BTCUSDT")
    clock.advance(2)
    held.terms_for("BTCUSDT")

    assert inner.reads == ["BTCUSDT", "BTCUSDT"]


def test_a_failed_read_is_not_kept() -> None:
    inner = FakeOrderEntryTerms()
    held = _held(inner, FakeMonotonicClock())

    with pytest.raises(SymbolRulesUnavailableError):
        held.terms_for("BTCUSDT")
    with pytest.raises(SymbolRulesUnavailableError):
        held.terms_for("BTCUSDT")

    assert inner.reads == ["BTCUSDT", "BTCUSDT"]


def test_the_read_that_confirms_the_filters_and_the_price_are_never_held() -> None:
    book = BestBidAsk("BTCUSDT", Decimal(100), Decimal(1), Decimal(101), Decimal(1))
    inner = FakeOrderEntryTerms(_entry("BTCUSDT"), books={"BTCUSDT": book})
    held = _held(inner, FakeMonotonicClock())

    held.fresh_terms_for("BTCUSDT")
    held.fresh_terms_for("BTCUSDT")
    held.best_bid_ask_for("BTCUSDT")
    held.best_bid_ask_for("BTCUSDT")

    assert inner.fresh_reads == ["BTCUSDT", "BTCUSDT"]
    assert inner.book_reads == ["BTCUSDT", "BTCUSDT"]


def test_the_ports_hold_the_terms_of_each_venue_and_pass_the_rest_through() -> None:
    inner = FakeVenueTradingPorts(
        fake_venue_ports(
            VENUE, order_entry_terms=FakeOrderEntryTerms(_entry("BTCUSDT"))
        )
    )
    ports = HeldTermsPorts(inner, FakeMonotonicClock(), HELD_TERMS_MAX_AGE_S)

    ports.get(VENUE).order_entry_terms.terms_for("BTCUSDT")
    ports.get(VENUE).order_entry_terms.terms_for("BTCUSDT")

    assert isinstance(ports.get(VENUE).order_entry_terms, HeldOrderEntryTerms)
    assert ports.get(VENUE).trading_session is inner.get(VENUE).trading_session
    assert ports.enabled() == inner.enabled()
