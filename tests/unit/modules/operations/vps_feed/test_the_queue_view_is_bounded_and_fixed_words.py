"""`EPIC-047L` — the queue view is bounded to 50 jobs and 100 bots and carries only fixed phrases."""

from __future__ import annotations

from datetime import UTC

from Sagittarius_Elite_Warrior.src.modules.operations.contracts.refresh_queue_document import (
    MAX_QUEUE_BOTS,
    MAX_QUEUE_JOBS,
)

from .vps_feed_world import (
    SimulatedClock,
    SimulatedSource,
    SimulatedVenue,
    drive,
    refresher_for,
)


def test_the_queue_view_bounds_jobs_and_bots_and_uses_utc() -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=MAX_QUEUE_BOTS + 15)
    refresher = refresher_for(source)
    for index in range(20):
        source.at_rest.append(f"draft{index:03d}")
    drive(refresher, clock, 1)
    for index in range(20):
        refresher.request(f"draft{index:03d}")
    # Populate _asked and rebuild view.
    refresher.step()

    view = refresher.queue_view()
    assert len(view.bots) == MAX_QUEUE_BOTS
    assert view.more_bots == 35
    assert len(view.jobs) == MAX_QUEUE_JOBS
    assert view.more_jobs >= 1
    for job in view.jobs:
        assert job.waits_because
        if job.ready_at is not None:
            assert job.ready_at.tzinfo == UTC
    for venue_row in view.venues:
        assert venue_row.held_because in {
            "",
            "hold",
            "gate",
            "ceiling",
            "too_dear",
            "unmeasured",
        }
