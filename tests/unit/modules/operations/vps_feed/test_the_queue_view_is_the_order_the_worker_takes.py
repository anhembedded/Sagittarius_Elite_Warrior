"""`EPIC-047L` — the published queue view matches the exact job order the worker executes next."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_work import (
    STARTUP_GRACE_S,
)

from .vps_feed_world import (
    SimulatedClock,
    SimulatedSource,
    SimulatedVenue,
    drive,
    refresher_for,
)


def test_the_queue_view_first_job_is_the_job_the_next_step_takes() -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=2)
    refresher = refresher_for(source)
    drive(refresher, clock, STARTUP_GRACE_S * 2)

    refresher.request("bot001")
    # Run one step so _take_requests populates _asked and publishes the queue view.
    clock.seconds += refresher.step()
    view = refresher.queue_view()
    assert view.jobs
    first = view.jobs[0]
    assert first.origin == "asked"
    assert first.bot_id == "bot001"
    # Immediately after running `facts`, pacing holds the venue until the next read may go.
    assert first.waits_because.startswith(("next", "held:"))

    before_calls = len(source.calls)
    drive(refresher, clock, 60)
    next_calls = source.calls[before_calls:]
    assert next_calls
    _t, bot_or_venue, scope = next_calls[0]
    assert scope == first.kind
    assert bot_or_venue == (first.bot_id or first.venue)
