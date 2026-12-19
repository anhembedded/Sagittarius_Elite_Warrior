"""`BOT-243` - the planner's inputs of a symbol are read once for the bots of the host refresh that trade it.

The decision record of 2026-12-19 (D1, E5): `GetPlannerMarketQuery` takes a venue and a symbol and nothing of a bot, so the host
asks the exchange once per symbol while the reading is young, not once per bot. An answer that says why it could not be read, and
an exception, are never kept for the next bot."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from Sagittarius_Elite_Warrior.src.core.contracts.i_command_dispatcher import (
    ICommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    GetPlannerMarketQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.shared_planner_reads import (
    SHARED_PLANNER_MAX_AGE_S,
    SharedPlannerReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.planner_market import (
    PlannerMarket,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.testing.fake_bot_clock import (
    FakeBotClock,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.testing.fake_monotonic_clock import (
    FakeMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_bots import (
    full_planner_market,
)

WALL = FakeBotClock()
VENUE = TradingVenue.FUTURES_TESTNET
OTHER = TradingVenue.SPOT_TESTNET


class _Dispatcher(ICommandDispatcher):
    """Answers the planner query with what a test sets and counts the questions."""

    def __init__(self) -> None:
        self.answer: object = full_planner_market()
        self.fail = False
        self.asked: list[GetPlannerMarketQuery] = []

    def dispatch(self, handler_class: type, input_dto: object | None = None) -> object:
        assert handler_class is GetPlannerMarketQuery
        assert isinstance(input_dto, GetPlannerMarketQuery)
        self.asked.append(input_dto)
        if self.fail:
            raise RuntimeError("the exchange said no")
        return self.answer


def _reads() -> tuple[SharedPlannerReads, _Dispatcher, FakeMonotonicClock]:
    dispatcher, clock = _Dispatcher(), FakeMonotonicClock()
    return SharedPlannerReads(dispatcher, clock, WALL), dispatcher, clock


def test_five_bots_on_one_symbol_ask_the_exchange_once() -> None:
    reads, dispatcher, _ = _reads()

    answers = [reads.read(VENUE, "BTCUSDT") for _ in range(5)]

    assert len(dispatcher.asked) == 1
    assert all(answer is answers[0] for answer in answers)
    assert isinstance(answers[0].market, PlannerMarket)


def test_each_symbol_and_each_venue_has_its_own_reading() -> None:
    reads, dispatcher, _ = _reads()

    for venue, symbol in ((VENUE, "BTCUSDT"), (VENUE, "ETHUSDT"), (OTHER, "BTCUSDT")):
        reads.read(venue, symbol)
        reads.read(venue, symbol)

    assert [(q.venue, q.symbol) for q in dispatcher.asked] == [
        (VENUE, "BTCUSDT"),
        (VENUE, "ETHUSDT"),
        (OTHER, "BTCUSDT"),
    ]


def test_a_reading_older_than_the_bound_is_read_again() -> None:
    reads, dispatcher, clock = _reads()

    reads.read(VENUE, "BTCUSDT")
    clock.advance(SHARED_PLANNER_MAX_AGE_S - 1)
    reads.read(VENUE, "BTCUSDT")
    clock.advance(2)
    reads.read(VENUE, "BTCUSDT")

    assert len(dispatcher.asked) == 2


def test_an_answer_that_says_it_could_not_be_read_is_not_kept() -> None:
    reads, dispatcher, _ = _reads()
    dispatcher.answer = replace(full_planner_market(), problem="the price was not read")

    reads.read(VENUE, "BTCUSDT")
    reads.read(VENUE, "BTCUSDT")

    assert len(dispatcher.asked) == 2


def test_an_exception_is_raised_to_the_caller_and_not_kept() -> None:
    reads, dispatcher, _ = _reads()
    dispatcher.fail = True

    with pytest.raises(RuntimeError):
        reads.read(VENUE, "BTCUSDT")
    dispatcher.fail = False
    answer = reads.read(VENUE, "BTCUSDT")

    assert len(dispatcher.asked) == 2
    assert isinstance(answer.market, PlannerMarket)


def test_a_figure_served_from_a_young_reading_is_dated_by_its_own_read() -> None:
    reads, _, clock = _reads()

    first = reads.read(VENUE, "BTCUSDT")
    WALL.advance(timedelta(seconds=20))
    clock.advance(20)
    second = reads.read(VENUE, "BTCUSDT")

    assert second.read_at == first.read_at, "not the moment a bot took it"


def test_a_problem_answer_reaches_the_caller_and_is_dated_now() -> None:
    reads, dispatcher, _ = _reads()
    dispatcher.answer = replace(full_planner_market(), problem="the price was not read")

    answer = reads.read(VENUE, "BTCUSDT")

    assert isinstance(answer.market, PlannerMarket)
    assert answer.market.problem == "the price was not read"
