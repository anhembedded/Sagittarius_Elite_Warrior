"""`EPIC-047M` — `HostReadsPanel` renders live, missing, stale, and link-down queue states truthfully."""

from __future__ import annotations

from datetime import UTC, datetime

from PySide6.QtWidgets import QApplication
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_refresh_queue import (
    HostQueueBot,
    HostQueueJob,
    HostQueueVenue,
    HostRefreshQueue,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_world import (
    NOT_PUBLISHED_BY_THE_HOST,
    HostFile,
    HostFileState,
    HostWorld,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_panel import (
    HostReadsPanel,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.preview import (
    build_preview,
)

AT = datetime(2026, 12, 20, 10, 0, 0, tzinfo=UTC)


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_live_queue_populates_tables_and_more_counts() -> None:
    _app()
    panel = HostReadsPanel()
    world = HostWorld(
        connected=True,
        queue_at=AT,
        queue_file=HostFile(HostFileState.LIVE, age_s=3.0, looked_at=AT),
        refresh_queue=HostRefreshQueue(
            venues=(
                HostQueueVenue("futures_mainnet", 72, 25, AT, "ceiling", AT, None),
            ),
            jobs=(
                HostQueueJob(
                    1, "facts", "uc6bf3", "futures_mainnet", "asked", AT, "next"
                ),
            ),
            more_jobs=4,
            bots=(
                HostQueueBot(
                    "uc6bf3", "futures_mainnet", "ETHUSDT", False, ("facts",), None
                ),
            ),
            more_bots=2,
        ),
    )

    panel.show_world(world)

    assert panel.venues_model.rowCount() == 1
    assert panel.jobs_model.rowCount() == 1
    assert panel.bots_model.rowCount() == 1
    assert "4 more queued reads" in panel.more_jobs_label.text()
    assert "2 more bots" in panel.more_bots_label.text()
    assert "2026-12-20 10:00:00" in panel.notice.text


def test_missing_stale_and_link_down_states_explain_themselves() -> None:
    _app()
    panel = HostReadsPanel()

    panel.show_world(HostWorld(connected=True))
    assert NOT_PUBLISHED_BY_THE_HOST in panel.notice.text
    assert panel.jobs_model.rowCount() == 0

    panel.show_world(
        HostWorld(
            connected=True,
            queue_at=AT,
            queue_file=HostFile(HostFileState.STALE, age_s=120.0, looked_at=AT),
            refresh_queue=HostRefreshQueue(),
        )
    )
    assert "stale" in panel.notice.text
    assert "120 s old" in panel.notice.text

    panel.show_world(
        HostWorld(
            connected=True,
            queue_at=AT,
            queue_file=HostFile(HostFileState.MISSING, age_s=None, looked_at=AT),
            refresh_queue=HostRefreshQueue(),
        )
    )
    assert NOT_PUBLISHED_BY_THE_HOST in panel.notice.text

    panel.show_world(
        HostWorld(
            connected=False,
            queue_at=AT,
            queue_file=HostFile(HostFileState.LIVE, age_s=5.0, looked_at=AT),
            refresh_queue=HostRefreshQueue(),
        )
    )
    assert "Link to the host is down" in panel.notice.text


def test_preview_fixture_builds_cleanly() -> None:
    _app()
    panel = build_preview()
    assert panel.windowTitle() == "Host reads"
    assert panel.isModal() is False
