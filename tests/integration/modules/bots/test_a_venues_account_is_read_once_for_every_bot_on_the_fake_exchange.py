"""`BOT-241` - the host reads a venue's account once, whichever bots are on it, and keeps the last good read.

The decision record of 2026-12-19 (D1, D2): the account is the venue's. Over the composed host and the fake exchange, on
both venues: one `refresh_account` sends one account request however many bots are stored, a bot at rest included; what it
read is held with the moment it was read; and a read that fails says which part failed, spends no exchange words and leaves
the last good read in place."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_read_refresh import (
    IBotReadRefresh,
    RefreshScope,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_store import StoredBot
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_latest_exchange_reads import (
    ILatestExchangeReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_facts import (
    IVenueFacts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot import (
    Bot,
    BotDefinition,
    BotLifecycle,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_id import BotId
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_lifecycle_fsm_matrix import (
    BotLifecycleState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.request_priority import (
    RequestPriority,
    prioritised,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

from .grid_fake_exchange import FakeExchange
from .test_the_host_serves_the_vps_tab_on_the_fake_exchange import NOW
from .two_venues_bots_world import FUTURES, GRIDS, SPOT, SYMBOL, booted_two_venues

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "sanity"))
from fake_exchange.server import FaultAnswer

VENUES = pytest.mark.parametrize("venue", (FUTURES, SPOT), ids=("futures", "spot"))


def _store_drafts(app: object, venue: TradingVenue, count: int) -> None:
    for number in range(count):
        definition = BotDefinition("paper", "grid", venue, SYMBOL, GRIDS[venue])
        bot = Bot(
            BotId(f"fff00{number}"),
            definition,
            BotLifecycle(BotLifecycleState.DRAFT),
            NOW,
        )
        app.store.save(StoredBot(bot))  # type: ignore[attr-defined]


def _account_requests(requests: tuple[object, ...]) -> int:
    paths = Counter(request.path for request in requests)  # type: ignore[attr-defined]
    return sum(count for path, count in paths.items() if path.endswith("/account"))


@VENUES
def test_five_drafts_cost_one_account_request_and_the_read_is_held(
    both_venues: FakeExchange, venue: TradingVenue
) -> None:
    meter = both_venues.urls.weights
    with booted_two_venues(both_venues) as app:
        _store_drafts(app, venue, 5)
        container = app.engine.context.container
        mark = meter.mark()

        outcome = container.resolve(IBotReadRefresh).refresh_account(venue)

        held = container.resolve(ILatestExchangeReads).latest().accounts
        assert outcome.read_at is not None
        assert _account_requests(meter.since(mark)) == 1
        (read,) = [item for item in held if item.venue is venue]
        assert read.read_at == outcome.read_at
        assert read.quote_asset == "USDT"


@VENUES
def test_a_failed_read_says_which_part_and_leaves_the_last_good_one(
    both_venues: FakeExchange, venue: TradingVenue
) -> None:
    with booted_two_venues(both_venues) as app:
        _store_drafts(app, venue, 1)
        container = app.engine.context.container
        refresh = container.resolve(IBotReadRefresh)
        good = refresh.refresh_account(venue)
        assert good.read_at is not None
        both_venues.urls.faults.queued.extend(
            FaultAnswer("/account", 500, {"code": -1000, "msg": "secret words"})
            for _ in range(8)
        )

        failed = refresh.refresh_account(venue)

        held = container.resolve(ILatestExchangeReads).latest().accounts
        assert failed.read_at is None
        assert failed.problem == "the account was not read"
        assert "secret words" not in failed.problem
        assert [item.read_at for item in held if item.venue is venue] == [good.read_at]


@VENUES
def test_the_read_is_refused_inside_an_exit_guards_scope_and_sends_nothing(
    both_venues: FakeExchange, venue: TradingVenue
) -> None:
    meter = both_venues.urls.weights
    with booted_two_venues(both_venues) as app:
        _store_drafts(app, venue, 1)
        refresh = app.engine.context.container.resolve(IBotReadRefresh)
        mark = meter.mark()

        with prioritised(RequestPriority.EXIT_GUARD):
            outcome = refresh.refresh_account(venue)

        assert outcome.read_at is None
        assert outcome.problem == "a refresh is made at routine priority only"
        assert meter.since(mark) == ()


@VENUES
def test_start_and_resume_read_the_account_each_time_while_the_host_refresh_shares_it(
    both_venues: FakeExchange, venue: TradingVenue
) -> None:
    """The fence of `BOT-242`: the facts of Start and Resume are the container's own and never come from the shared reading."""
    meter = both_venues.urls.weights
    with booted_two_venues(both_venues) as app:
        _store_drafts(app, venue, 3)
        container = app.engine.context.container
        bots = [item.bot for item in app.store.load_all().bots]
        facts, refresh = (
            container.resolve(IVenueFacts),
            container.resolve(IBotReadRefresh),
        )

        mark = meter.mark()
        for bot in bots:
            facts.read(bot)
        started = _account_requests(meter.since(mark))
        mark = meter.mark()
        for bot in bots:
            refresh.refresh(bot.bot_id.value, RefreshScope.FACTS)
        refreshed = _account_requests(meter.since(mark))

        assert started == len(bots), "Start's readers ask the exchange for each bot"
        assert refreshed <= 1, "the host's refresh shares one reading of the account"
