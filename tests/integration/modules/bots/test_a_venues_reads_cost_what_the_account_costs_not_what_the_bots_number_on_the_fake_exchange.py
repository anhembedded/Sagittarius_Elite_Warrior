"""`BOT-240` (E2 of the 2026-12-19 venue-account decision) - what the host's reads cost as bots are added to one venue.

@details The decision record measured that a facts read costs the weight of its account, positions and symbol
again for every bot (+20 on Futures), the planner's inputs +25 (the fee is 20 of it), and the fills nothing
(the history cache shares them). This test pins that cost, per venue and read scope, for five bots on one symbol
after a warm-up read, as a figure that **only falls**: `==` and not `<=`, so a child that lowers a cost must lower the figure in the same pull request (otherwise the room it leaves lets the cost climb back unseen). `E7` (the account shared by a venue's bots, facts 100 to 40 on Futures, 560 to 430 on Spot), `E5a` (the planner's inputs once per symbol, 125 to 27 on Futures, 140 to 50 on Spot; the planner and the fills are counted from their first read, which makes the shared reading) and `E5b` (the
symbol's reads once per symbol) each lower the figures they change, in the same pull request, and a read that
starts costing more per bot than it did fails here (P8). The weights are the fake's, which charges what Binance
documents (`tests/sanity/fake_exchange/request_weight.py`); the Spot figures are the documented ones, not a
measurement of the real exchange.

The refresh is driven through `IBotReadRefresh.refresh`, the port the host's worker calls, over the composed app,
the real readers and the real session; only the network is the fake.
"""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_read_refresh import (
    IBotReadRefresh,
    RefreshScope,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_store import StoredBot
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot import (
    Bot,
    BotDefinition,
    BotLifecycle,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_id import BotId
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_lifecycle_fsm_matrix import (
    BotLifecycleState,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

from .grid_fake_exchange import FakeExchange
from .test_the_host_serves_the_vps_tab_on_the_fake_exchange import NOW
from .two_venues_bots_world import FUTURES, GRIDS, SPOT, SYMBOL, booted_two_venues

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "sanity"))

BOTS = 5
#: What a round of reading the scope for `BOTS` bots on one symbol weighs today, after a warm-up. Only falls (Spot facts: ping, time, account 20, two
#: equity tickers, open orders 6 and the earlier-runs history read, `allOrders` and `myTrades` twice each, 80 of the 112 a bot).
COUNTED_FROM_THE_FIRST_READ = frozenset({RefreshScope.PLANNER, RefreshScope.FILLS})
CEILING: dict[tuple[TradingVenue, RefreshScope], int] = {
    (FUTURES, RefreshScope.FACTS): 40,
    (FUTURES, RefreshScope.PLANNER): 27,
    (FUTURES, RefreshScope.FILLS): 11,
    (SPOT, RefreshScope.FACTS): 430,
    (SPOT, RefreshScope.PLANNER): 50,
    (SPOT, RefreshScope.FILLS): 42,
}


@pytest.fixture
def report(request: pytest.FixtureRequest) -> Callable[[str], None]:
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")

    def write(line: str) -> None:
        if reporter is not None:
            reporter.write_line(line)

    return write


@pytest.mark.parametrize("venue", (FUTURES, SPOT), ids=("futures", "spot"))
@pytest.mark.parametrize(
    "scope",
    (RefreshScope.FACTS, RefreshScope.PLANNER, RefreshScope.FILLS),
    ids=("facts", "planner", "fills"),
)
def test_five_bots_on_one_symbol_cost_exactly_the_pinned_weight(
    both_venues: FakeExchange,
    venue: TradingVenue,
    scope: RefreshScope,
    report: Callable[[str], None],
) -> None:
    meter = both_venues.urls.weights
    with booted_two_venues(both_venues) as app:
        ids = [f"fff00{n}" for n in range(BOTS)]
        for bot_id in ids:
            definition = BotDefinition("paper", "grid", venue, SYMBOL, GRIDS[venue])
            app.store.save(
                StoredBot(
                    Bot(
                        BotId(bot_id),
                        definition,
                        BotLifecycle(BotLifecycleState.STOPPED),
                        NOW,
                    )
                )
            )
        refresh = app.engine.context.container.resolve(IBotReadRefresh)
        counted_from = meter.mark()
        assert refresh.refresh(ids[0], scope).read_at is not None, "the warm-up read"

        # The first facts read pays the venue's position and asset modes once (60 on Futures), which is no bot's cost: the
        # facts are counted after the warm-up. The planner and the fills are counted from their first read, which makes the reading
        # they share: their figures are one cold round (the venue's exchange info and time, 2 on Futures and 22 on Spot, are in the
        # planner's; the fills' are one history read), not a steady state, and fail if each bot reads its own.
        mark = counted_from if scope in COUNTED_FROM_THE_FIRST_READ else meter.mark()
        outcomes = [refresh.refresh(bot_id, scope) for bot_id in ids]
        requests = meter.since(mark)
        spent = sum(request.weight for request in requests)

        paths = Counter(f"{request.path}={request.weight}" for request in requests)
        report(
            f"BOT-240 {venue.value} {scope.value}: {BOTS} bots weigh {spent} {dict(paths)}"
        )
        assert all(outcome.read_at is not None for outcome in outcomes)
        assert spent == CEILING[(venue, scope)], (
            f"{BOTS} bots read {scope.value} on {venue.value} for {spent}, different from the pinned "
            f"{CEILING[(venue, scope)]}: a read grew per bot, or a child lowered its cost and "
            "must lower this figure with it"
        )
