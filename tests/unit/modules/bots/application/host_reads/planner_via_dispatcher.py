"""`BOT-243` - the planner query's handler as the host refresh reaches it, over a world's dispatcher.

The refresh asks the planner through a handler of its own (`SharedPlannerReads`); this one answers by asking the world's
dispatcher, which records the priority each read went out at."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.core.contracts.i_command_dispatcher import (
    ICommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.core.contracts.i_cqrs import IQueryHandler
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    GetPlannerMarketQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.shared_planner_reads import (
    SharedPlannerReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_clock import IBotClock
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.planner_market import (
    PlannerMarket,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.testing.fake_monotonic_clock import (
    FakeMonotonicClock,
)


class PlannerViaDispatcher(IQueryHandler[GetPlannerMarketQuery, PlannerMarket]):
    def __init__(self, dispatcher: ICommandDispatcher) -> None:
        self._dispatcher = dispatcher

    def execute(self, query: GetPlannerMarketQuery) -> PlannerMarket:
        answer = self._dispatcher.dispatch(GetPlannerMarketQuery, query)
        assert isinstance(answer, PlannerMarket)
        return answer


def shared_planner_of(
    dispatcher: ICommandDispatcher, clock: IBotClock
) -> SharedPlannerReads:
    """The host refresh's shared planner reads over a world's dispatcher, on a clock that never moves."""
    return SharedPlannerReads(
        PlannerViaDispatcher(dispatcher), FakeMonotonicClock(), clock
    )
