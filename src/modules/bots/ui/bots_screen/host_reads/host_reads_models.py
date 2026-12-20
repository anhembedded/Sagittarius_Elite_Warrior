"""`EPIC-047M` — table models for the Host reads panel (`RowTableModel` subclasses)."""

from __future__ import annotations

from typing import ClassVar

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_refresh_queue import (
    HostQueueBot,
    HostQueueJob,
    HostQueueVenue,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.table_model import RowTableModel
from sagittarius_engine.extensions.pyside_mvc.workbench import (
    ColumnKind,
    ColumnSpec,
    DisplayValue,
)


class QueueVenueTableModel(RowTableModel[HostQueueVenue]):
    COLUMNS: ClassVar[tuple[ColumnSpec, ...]] = (
        ColumnSpec("venue", "Venue", ColumnKind.TEXT),
        ColumnSpec("budget", "Spent / Ceiling", ColumnKind.TEXT),
        ColumnSpec("status", "Status", ColumnKind.TEXT),
        ColumnSpec("static", "Static due", ColumnKind.TIMESTAMP),
        ColumnSpec("account", "Account due", ColumnKind.TIMESTAMP),
    )

    def _value(self, row: HostQueueVenue, column: int) -> DisplayValue:
        status = (
            f"held ({row.held_because})"
            if row.held_until is not None and row.held_because
            else "free"
        )
        return (
            row.venue,
            f"{row.spent_weight} / {row.ceiling_weight}",
            status,
            row.static_due,
            row.account_due,
        )[column]


class QueueJobTableModel(RowTableModel[HostQueueJob]):
    COLUMNS: ClassVar[tuple[ColumnSpec, ...]] = (
        ColumnSpec("pos", "#", ColumnKind.TEXT),
        ColumnSpec("bot", "Bot", ColumnKind.TEXT),
        ColumnSpec("read", "Read", ColumnKind.TEXT),
        ColumnSpec("origin", "Origin", ColumnKind.TEXT),
        ColumnSpec("ready", "Ready (UTC)", ColumnKind.TIMESTAMP),
        ColumnSpec("wait", "Why it waits", ColumnKind.TEXT),
    )

    def _value(self, row: HostQueueJob, column: int) -> DisplayValue:
        return (
            str(row.position),
            row.bot_id or row.venue,
            row.kind,
            row.origin,
            row.ready_at,
            row.waits_because,
        )[column]


class QueueBotTableModel(RowTableModel[HostQueueBot]):
    COLUMNS: ClassVar[tuple[ColumnSpec, ...]] = (
        ColumnSpec("bot", "Bot", ColumnKind.TEXT),
        ColumnSpec("venue", "Venue", ColumnKind.TEXT),
        ColumnSpec("symbol", "Symbol", ColumnKind.TEXT),
        ColumnSpec("exposed", "Exposure", ColumnKind.TEXT),
        ColumnSpec("remaining", "Round remaining", ColumnKind.TEXT),
        ColumnSpec("next", "Next round (UTC)", ColumnKind.TIMESTAMP),
    )

    def _value(self, row: HostQueueBot, column: int) -> DisplayValue:
        return (
            row.bot_id,
            row.venue,
            row.symbol,
            "exposed" if row.exposed else "at rest",
            ", ".join(row.round_remaining) if row.round_remaining else "—",
            row.next_round_at,
        )[column]
