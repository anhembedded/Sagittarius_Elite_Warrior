"""`BOT-241` - a venue's account is read once per cadence, whatever the bots on it and whatever their state.

The decision record of 2026-12-19 (D1, D2, D3): the account is the venue's, so the host reads it for a venue that has a
bot, one at rest included, on its own cadence, and never once per bot. The job is the twin of the static read: a venue
job, paced by the same ceiling."""

from __future__ import annotations

from dataclasses import replace
from itertools import pairwise

from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_work import (
    STARTUP_GRACE_S,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.vps_feed_settings import (
    ACCOUNT_DEFAULT_FUTURES_S,
    ACCOUNT_LOWEST_FUTURES_S,
    VpsFeedSettings,
    judged_account_interval,
)

from .vps_feed_world import (
    VENUE,
    SimulatedClock,
    SimulatedSource,
    SimulatedVenue,
    drive,
    refresher_for,
)

STRETCH_S = 600.0


def _accounts(source: SimulatedSource) -> list[float]:
    return [
        at
        for at, who, scope in source.calls
        if scope == "account" and who == VENUE.value
    ]


def _run(source: SimulatedSource, clock: SimulatedClock) -> list[float]:
    drive(refresher_for(source), clock, STRETCH_S)
    return _accounts(source)


def test_a_venue_with_only_a_draft_has_its_account_read_on_the_cadence() -> None:
    clock = SimulatedClock()
    source = SimulatedSource(SimulatedVenue(clock), 0)
    source.at_rest = ["draft001"]

    reads = _run(source, clock)

    gaps = [later - earlier for earlier, later in pairwise(reads)]
    assert reads[0] >= STARTUP_GRACE_S
    assert len(reads) >= STRETCH_S // ACCOUNT_DEFAULT_FUTURES_S - 1, (
        "the cadence of the market"
    )
    assert min(gaps) >= ACCOUNT_DEFAULT_FUTURES_S


def test_five_bots_on_one_venue_cost_one_account_read_a_cadence_as_one_bot_does() -> (
    None
):
    one_clock, five_clock = SimulatedClock(), SimulatedClock()
    one = SimulatedSource(SimulatedVenue(one_clock), 1)
    five = SimulatedSource(SimulatedVenue(five_clock), 5)

    assert len(_run(five, five_clock)) == len(_run(one, one_clock))


def test_a_venue_with_no_bot_has_no_account_read() -> None:
    clock = SimulatedClock()
    source = SimulatedSource(SimulatedVenue(clock), 0)

    assert _run(source, clock) == []


def test_a_faster_cadence_reads_more_and_never_below_the_floor() -> None:
    fast_clock = SimulatedClock()
    fast = SimulatedSource(SimulatedVenue(fast_clock), 0)
    fast.at_rest = ["draft001"]
    judged = VpsFeedSettings.judged(120, 3.0, True)
    floor, _ = judged_account_interval(1, ACCOUNT_LOWEST_FUTURES_S, 120)
    settings = replace(judged, account_every_futures_s=floor)
    drive(refresher_for(fast, settings), fast_clock, STRETCH_S)

    reads = _accounts(fast)
    gaps = [later - earlier for earlier, later in pairwise(reads)]
    assert floor == ACCOUNT_LOWEST_FUTURES_S
    assert len(reads) > STRETCH_S // ACCOUNT_DEFAULT_FUTURES_S
    assert min(gaps) >= ACCOUNT_LOWEST_FUTURES_S


def test_the_account_job_with_five_bots_keeps_every_minute_inside_the_ceiling() -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, 5, account_cost=7)
    drive(refresher_for(source), clock, STRETCH_S)

    assert venue.worst_window() <= 72 + max(source.cost.values())


def test_an_asked_refresh_brings_the_venues_account_read_forward() -> None:
    """`BOT-241`, E6: the person who asks the host to read a bot gets the venue's account read now, not at its cadence."""
    clock = SimulatedClock()
    source = SimulatedSource(SimulatedVenue(clock), 0)
    source.at_rest = ["draft001"]
    refresher = refresher_for(source)
    drive(refresher, clock, STARTUP_GRACE_S + 5)
    assert len(_accounts(source)) == 1, "the first read, a cadence away from the next"

    refresher.request("draft001")
    drive(refresher, clock, 60)

    assert len(_accounts(source)) == 2
