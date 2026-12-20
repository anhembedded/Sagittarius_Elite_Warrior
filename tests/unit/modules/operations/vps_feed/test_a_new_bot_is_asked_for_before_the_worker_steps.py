"""`BUG-282` — a refresh asked for right after a bot is stored is queued before the worker steps again."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_facts_refresher import (
    FactsRefresher,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.i_facts_refresh_requests import (
    RefreshRequestVerdict,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.vps_feed_settings import (
    VpsFeedSettings,
)

from .vps_feed_world import (
    SimulatedClock,
    SimulatedSource,
    SimulatedVenue,
    drive,
)


def _refresher(source: SimulatedSource, woken: list[bool]) -> FactsRefresher:
    clock = source.venue.clock
    return FactsRefresher(
        source,
        lambda _venue: source.venue,
        VpsFeedSettings.judged(120, 3.0, True),
        clock.monotonic,
        clock.wall,
        wake=lambda: woken.append(True),
    )


def test_a_new_bot_is_queued_before_the_worker_next_steps_and_wakes_it() -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=0)
    woken: list[bool] = []
    refresher = _refresher(source, woken)
    drive(refresher, clock, 1)
    source.calls.clear()

    # The bot is stored between two worker steps; no step runs before the ask.
    source.at_rest.append("uc6bf3")

    answer = refresher.request("uc6bf3")

    assert answer.verdict is RefreshRequestVerdict.QUEUED
    assert woken == [True]
    assert source.calls == [], (
        "request must never call the exchange on the caller's thread"
    )

    drive(refresher, clock, 200)
    assert next(scope for _, bot, scope in source.calls if bot == "uc6bf3") == "facts"


def test_a_truly_unknown_bot_is_still_refused_without_waking_the_worker() -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=0)
    woken: list[bool] = []
    refresher = _refresher(source, woken)
    drive(refresher, clock, 1)

    answer = refresher.request("nobody")

    assert answer.verdict is RefreshRequestVerdict.UNKNOWN_BOT
    assert woken == []
