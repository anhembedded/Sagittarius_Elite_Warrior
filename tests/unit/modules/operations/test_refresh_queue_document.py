"""`EPIC-047L` — `RefreshQueueDocument` crosses `WireRoots` and `WireDocumentSink`/`WireDocumentView` equal."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from Sagittarius_Elite_Warrior.src.modules.operations.adapters.wire_document_file import (
    WireDocumentSink,
    WireDocumentView,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.document_publisher import (
    DocumentPublisher,
)
from Sagittarius_Elite_Warrior.src.modules.operations.composition.wire_roots import (
    OPERATIONS_WIRE_ROOTS,
    REFRESH_QUEUE_DOCUMENT_ROOT,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.i_operations_clock import (
    IOperationsClock,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.refresh_queue_document import (
    REFRESH_QUEUE_FILE_NAME,
    REFRESH_QUEUE_HEARTBEAT_SECONDS,
    RefreshQueueBot,
    RefreshQueueCost,
    RefreshQueueDocument,
    RefreshQueueJob,
    RefreshQueueSettings,
    RefreshQueueVenue,
    RefreshQueueView,
)
from Sagittarius_Elite_Warrior.src.modules.operations.link import bridge_documents
from Sagittarius_Elite_Warrior.src.support.wire.wire_roots import WireRoots

START = datetime(2026, 12, 20, 10, 0, 0, tzinfo=UTC)


class _Clock(IOperationsClock):
    def __init__(self) -> None:
        self.at = START

    def now(self) -> datetime:
        return self.at


def _sample_view() -> RefreshQueueView:
    return RefreshQueueView(
        settings=RefreshQueueSettings(
            refresh_interval_s=Decimal(120),
            ceiling_pct=Decimal(3),
            fills_every_rounds=5,
            refresh_enabled=True,
        ),
        venues=(
            RefreshQueueVenue(
                venue="futures_mainnet",
                ceiling_weight=72,
                spent_weight=25,
                held_until=START,
                held_because="ceiling",
                expected_costs=(RefreshQueueCost("facts", 20),),
                static_due=START,
                account_due=None,
            ),
        ),
        jobs=(
            RefreshQueueJob(
                position=1,
                kind="facts",
                bot_id="uc6bf3",
                venue="futures_mainnet",
                origin="asked",
                ready_at=START,
                waits_because="next",
            ),
        ),
        more_jobs=0,
        bots=(
            RefreshQueueBot(
                bot_id="uc6bf3",
                venue="futures_mainnet",
                symbol="ETHUSDT",
                exposed=False,
                round_remaining=("facts", "planner"),
                next_round_at=None,
            ),
        ),
        more_bots=0,
    )


def test_refresh_queue_document_round_trips_and_skips_unchanged_writes(
    tmp_path: Path,
) -> None:
    clock = _Clock()
    roots = WireRoots(OPERATIONS_WIRE_ROOTS)
    path = tmp_path / REFRESH_QUEUE_FILE_NAME
    view = _sample_view()
    publisher = DocumentPublisher(
        lambda: view,
        RefreshQueueDocument,
        WireDocumentSink(path, roots, REFRESH_QUEUE_DOCUMENT_ROOT),
        clock,
        os.getpid(),
        1,
        REFRESH_QUEUE_HEARTBEAT_SECONDS,
    )
    reader = WireDocumentView[RefreshQueueDocument](
        path,
        roots,
        REFRESH_QUEUE_DOCUMENT_ROOT,
        lambda document: document.header,
        clock,
    )

    publisher.tick()
    first = reader.look()
    assert first.revision == 1
    assert first.document is not None
    assert first.document.value.queue == view

    # Unchanged payload within heartbeat does not rewrite.
    clock.at = START + timedelta(seconds=5)
    publisher.tick()
    assert reader.look().revision == 1

    # Heartbeat refreshes the header even when unchanged.
    clock.at = START + timedelta(seconds=REFRESH_QUEUE_HEARTBEAT_SECONDS)
    publisher.tick()
    assert reader.look().revision == 2


def test_bridge_documents_exposes_queue_kind(tmp_path: Path) -> None:
    docs = bridge_documents(tmp_path, WireRoots(OPERATIONS_WIRE_ROOTS))
    assert "queue" in docs
