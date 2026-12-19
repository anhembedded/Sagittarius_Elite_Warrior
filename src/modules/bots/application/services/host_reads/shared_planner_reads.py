"""`BOT-243` - the planner's inputs of one symbol, read once for the bots of the host refresh that trade it.

@details `GetPlannerMarketQuery` takes a venue and a symbol and nothing of a bot, so five bots on one symbol asked the exchange
for the same fee, price and open orders five times. `SharedPlannerReads` serves the answer to every bot of a (venue, symbol)
while it is younger than `max_age` (`BoundedAgeReading`, one per key). It is the host refresh's alone: the planner the Bots tab
and Start read is the dispatcher's own and is never served from here (a read that confirms something never comes from a shared
reading). An answer that says why it could not be read (`PlannerMarket.problem`) is not kept; an exception is not kept either.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import datetime

from Sagittarius_Elite_Warrior.src.core.contracts.i_command_dispatcher import (
    ICommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    GetPlannerMarketQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.risk.bounded_age_reading import (
    BoundedAgeReading,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_clock import IBotClock
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_monotonic_clock import (
    IMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.planner_market import (
    PlannerMarket,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

#: How long one reading of a symbol's planner inputs serves the bots that trade it: the host's rounds are spread over its
#: refresh interval, so bots read within this of one another share, and a tab figure is no more than this older than its own read.
SHARED_PLANNER_MAX_AGE_S = 30.0


@dataclass(frozen=True, slots=True)
class PlannerReading:
    """What the exchange said of a symbol's planner inputs, and when it was asked."""

    market: object
    read_at: datetime


class _NotKeptError(Exception):
    """The answer was a problem or not a planner market; it goes to the caller and is not stored."""

    def __init__(self, reading: PlannerReading) -> None:
        super().__init__("a planner answer that is not kept")
        self.reading = reading


class SharedPlannerReads:
    """@brief The planner's inputs by (venue, symbol), shared while fresh."""

    def __init__(
        self,
        dispatcher: ICommandDispatcher,
        monotonic: IMonotonicClock,
        clock: IBotClock,
        max_age_s: float = SHARED_PLANNER_MAX_AGE_S,
    ) -> None:
        self._dispatcher = dispatcher
        self._monotonic = monotonic
        self._clock = clock
        self._max_age_s = max_age_s
        self._lock = threading.Lock()
        self._by_key: dict[
            tuple[TradingVenue, str], BoundedAgeReading[PlannerReading]
        ] = {}

    def read(self, venue: TradingVenue, symbol: str) -> PlannerReading:
        """The query's answer for the symbol, from the reading in hand when it is young.
        @raise Exception whatever the dispatcher raises; nothing is kept then."""
        try:
            return self._reading_of(venue, symbol).current()
        except _NotKeptError as not_kept:
            return not_kept.reading

    def _ask(self, venue: TradingVenue, symbol: str) -> PlannerReading:
        answer = self._dispatcher.dispatch(
            GetPlannerMarketQuery, GetPlannerMarketQuery(venue, symbol)
        )
        reading = PlannerReading(answer, self._clock.now())
        if not isinstance(answer, PlannerMarket) or answer.problem:
            raise _NotKeptError(reading)
        return reading

    def _reading_of(
        self, venue: TradingVenue, symbol: str
    ) -> BoundedAgeReading[PlannerReading]:
        with self._lock:
            reading = self._by_key.get((venue, symbol))
            if reading is None:
                reading = BoundedAgeReading[PlannerReading](
                    lambda: self._ask(venue, symbol),
                    self._monotonic,
                    self._max_age_s,
                )
                self._by_key[(venue, symbol)] = reading
            return reading
