"""`EPIC-047M` — standalone preview fixture for `HostReadsPanel`."""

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
    HostFile,
    HostFileState,
    HostWorld,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_panel import (
    HostReadsPanel,
)


def sample_world() -> HostWorld:
    at = datetime(2026, 12, 20, 10, 0, 0, tzinfo=UTC)
    return HostWorld(
        connected=True,
        queue_at=at,
        queue_file=HostFile(HostFileState.LIVE, age_s=2.0, looked_at=at),
        refresh_queue=HostRefreshQueue(
            venues=(HostQueueVenue("futures_mainnet", 72, 25, at, "ceiling", at, at),),
            jobs=(
                HostQueueJob(
                    1, "facts", "uc6bf3", "futures_mainnet", "asked", at, "next"
                ),
            ),
            more_jobs=0,
            bots=(
                HostQueueBot(
                    "uc6bf3",
                    "futures_mainnet",
                    "ETHUSDT",
                    False,
                    ("facts", "planner"),
                    None,
                ),
            ),
            more_bots=0,
        ),
    )


def build_preview() -> HostReadsPanel:
    panel = HostReadsPanel()
    panel.show_world(sample_world())
    return panel


if __name__ == "__main__":
    app = QApplication([])
    widget = build_preview()
    widget.show()
    app.exec()
