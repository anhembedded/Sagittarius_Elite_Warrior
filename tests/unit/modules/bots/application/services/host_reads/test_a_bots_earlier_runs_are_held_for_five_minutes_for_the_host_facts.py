"""`EPIC-047` (`E5b-2`) - a Spot bot's earlier-runs history is held for five minutes for the host's
routine facts reader, never for Start or Resume."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.held_earlier_runs_session import (
    HELD_EARLIER_RUNS_MAX_AGE_S,
    HeldEarlierRunsPorts,
    HeldEarlierRunsSession,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.testing.fake_monotonic_clock import (
    FakeMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.earlier_runs_inventory import (
    EarlierRunsInventory,
    EarlierRunsRequest,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_trading_session import (
    FakeTradingSession,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_venue_trading_ports import (
    FakeVenueTradingPorts,
    fake_venue_ports,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

_VENUE = TradingVenue.SPOT_TESTNET
_SINCE = datetime(2026, 12, 20, 0, 0, tzinfo=UTC)
_UNTIL = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)


def _request(tag: str = "SEW-bot001", symbol: str = "ETHUSDT") -> EarlierRunsRequest:
    return EarlierRunsRequest(
        tag=tag, symbol=symbol, base_asset="ETH", since=_SINCE, until=_UNTIL
    )


class _CountingSession(FakeTradingSession):
    def __init__(self, *answers: EarlierRunsInventory | Exception) -> None:
        super().__init__()
        self._answers = list(answers)
        self.calls: list[tuple[str, str]] = []

    def earlier_runs_inventory(
        self, request: EarlierRunsRequest
    ) -> EarlierRunsInventory:
        self.calls.append((request.tag, request.symbol))
        item = self._answers.pop(0) if self._answers else EarlierRunsInventory()
        if isinstance(item, Exception):
            raise item
        return item


def test_earlier_runs_are_held_per_bot_and_symbol_for_five_minutes() -> None:
    clock = FakeMonotonicClock()
    inner = _CountingSession(
        EarlierRunsInventory(Decimal("0.1"), Decimal(150)),
        EarlierRunsInventory(Decimal("0.2"), Decimal(300)),
    )
    held = HeldEarlierRunsSession(inner, clock, HELD_EARLIER_RUNS_MAX_AGE_S)

    for _ in range(5):
        first = held.earlier_runs_inventory(_request())
        assert first.quantity == Decimal("0.1")

    other_bot = held.earlier_runs_inventory(_request(tag="SEW-bot002"))
    assert other_bot.quantity == Decimal("0.2")
    assert inner.calls == [("SEW-bot001", "ETHUSDT"), ("SEW-bot002", "ETHUSDT")]


def test_earlier_runs_are_read_again_after_max_age() -> None:
    clock = FakeMonotonicClock()
    inner = _CountingSession(
        EarlierRunsInventory(Decimal("0.1"), Decimal(150)),
        EarlierRunsInventory(Decimal("0.3"), Decimal(450)),
    )
    held = HeldEarlierRunsSession(inner, clock, HELD_EARLIER_RUNS_MAX_AGE_S)

    assert held.earlier_runs_inventory(_request()).quantity == Decimal("0.1")
    clock.advance(HELD_EARLIER_RUNS_MAX_AGE_S + 1.0)
    assert held.earlier_runs_inventory(_request()).quantity == Decimal("0.3")
    assert len(inner.calls) == 2


def test_unavailable_and_failed_earlier_runs_answers_are_not_kept() -> None:
    clock = FakeMonotonicClock()
    inner = _CountingSession(
        EarlierRunsInventory(unavailable="timeout"),
        RuntimeError("boom"),
        EarlierRunsInventory(Decimal("0.5"), Decimal(750)),
    )
    held = HeldEarlierRunsSession(inner, clock, HELD_EARLIER_RUNS_MAX_AGE_S)

    first = held.earlier_runs_inventory(_request())
    assert first.unavailable == "timeout"
    with pytest.raises(RuntimeError, match="boom"):
        held.earlier_runs_inventory(_request())
    recovered = held.earlier_runs_inventory(_request())
    assert recovered.quantity == Decimal("0.5")
    assert len(inner.calls) == 3


def test_held_earlier_runs_ports_wraps_session_per_venue() -> None:
    clock = FakeMonotonicClock()
    inner_session = _CountingSession(EarlierRunsInventory(Decimal("0.1"), Decimal(150)))
    ports = fake_venue_ports(_VENUE, trading_session=inner_session)
    wrapped = HeldEarlierRunsPorts(
        FakeVenueTradingPorts(ports),
        clock,
        HELD_EARLIER_RUNS_MAX_AGE_S,
    )

    assert wrapped.enabled() == (_VENUE,)
    assert wrapped.primary() is ports
    first = wrapped.get(_VENUE)
    assert first is wrapped.get(_VENUE)
    assert isinstance(first.trading_session, HeldEarlierRunsSession)
    first.trading_session.earlier_runs_inventory(_request())
    first.trading_session.earlier_runs_inventory(_request())
    assert len(inner_session.calls) == 1
