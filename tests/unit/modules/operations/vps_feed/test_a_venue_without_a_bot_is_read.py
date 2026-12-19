"""`EPIC-047J` - the venue's static read is scheduled for every enabled venue, not only a venue with an exposed bot.

The list of a venue's tradeable symbols is a product of that read, and New bot in the VPS tab needs it before the venue
has its first bot (decision record 2026-12-19, D1); the read keeps the ceiling and the daily cadence of every static read."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_work import (
    STARTUP_GRACE_S,
    STATIC_EVERY_S,
)

from .vps_feed_world import (
    VENUE,
    SimulatedClock,
    SimulatedSource,
    SimulatedVenue,
    drive,
    refresher_for,
)


def _statics(source: SimulatedSource) -> list[float]:
    return [
        at
        for at, who, scope in source.calls
        if scope == "static" and who == VENUE.value
    ]


def test_a_host_with_no_bot_reads_the_venues_static_info_after_the_start_grace() -> (
    None
):
    clock = SimulatedClock()
    source = SimulatedSource(SimulatedVenue(clock), 0)
    refresher = refresher_for(source)

    drive(refresher, clock, STARTUP_GRACE_S / 2)
    assert _statics(source) == []

    drive(refresher, clock, STARTUP_GRACE_S)

    assert len(_statics(source)) == 1


def test_a_venue_with_only_a_draft_is_read_without_the_bot_being_asked_for() -> None:
    clock = SimulatedClock()
    source = SimulatedSource(SimulatedVenue(clock), 0)
    source.at_rest = ["draft001"]
    refresher = refresher_for(source)

    drive(refresher, clock, STARTUP_GRACE_S * 2)

    assert len(_statics(source)) == 1


def test_the_read_repeats_once_a_day_and_not_more() -> None:
    clock = SimulatedClock()
    source = SimulatedSource(SimulatedVenue(clock), 0)
    refresher = refresher_for(source)

    drive(refresher, clock, STATIC_EVERY_S * 2 + STARTUP_GRACE_S * 2)

    assert len(_statics(source)) == 3
