"""`EPIC-047M` — read-only Host reads panel over `HostWorld.refresh_queue`.

@details Stock QtWidgets non-modal dialog (`ui-presentation-rule.md`): no stylesheets, no fixed sizes,
keyboard reachable, zero Binance imports, zero `operations` imports. Displays the host's published
refresh queue, venue budgets, and per-bot queue status with explicit link-down, missing, and stale
notices.
"""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QTableView, QVBoxLayout, QWidget
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_world import (
    NOT_PUBLISHED_BY_THE_HOST,
    HostFileState,
    HostWorld,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_models import (
    QueueBotTableModel,
    QueueJobTableModel,
    QueueVenueTableModel,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.notice_bar import (
    NoticeBar,
    NoticeKind,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.plain_label import plain_label
from Sagittarius_Elite_Warrior.src.support.ui_kit.value_formatter import (
    APP_VALUE_FORMATTER,
    write_value,
)
from sagittarius_engine.extensions.pyside_mvc.workbench import (
    ColumnKind,
    configure_item_view,
)


def _status_notice(world: HostWorld) -> tuple[NoticeKind, str]:
    age_text = (
        f"{int(world.queue_file.age_s)} s old"
        if world.queue_file.age_s is not None
        else "age unknown"
    )
    read_at = (
        write_value(ColumnKind.TIMESTAMP, world.queue_at)
        if world.queue_at is not None
        else "unknown time"
    )
    if not world.connected:
        if world.refresh_queue is None:
            return (
                NoticeKind.WARNING,
                f"Link to the host is down; {NOT_PUBLISHED_BY_THE_HOST}.",
            )
        return (
            NoticeKind.WARNING,
            f"Link to the host is down — showing last queue read {read_at} ({age_text}).",
        )
    if world.refresh_queue is None:
        return NoticeKind.WARNING, f"Host refresh queue: {NOT_PUBLISHED_BY_THE_HOST}."
    if world.queue_file.state is HostFileState.STALE:
        return (
            NoticeKind.WARNING,
            f"Host refresh queue is stale — read {read_at} ({age_text}); host may be stopped.",
        )
    if world.queue_file.state is not HostFileState.LIVE:
        return NoticeKind.WARNING, f"Host refresh queue: {NOT_PUBLISHED_BY_THE_HOST}."
    return (
        NoticeKind.INFORMATION,
        f"Host refresh queue · read {read_at} · {age_text}",
    )


def _table(
    model: QueueVenueTableModel | QueueJobTableModel | QueueBotTableModel,
) -> QTableView:
    view = QTableView()
    configure_item_view(
        view,
        model,
        model.COLUMNS,
        formatter=APP_VALUE_FORMATTER,
    )
    return view


class HostReadsPanel(QDialog):
    """Non-modal, read-only view of the host's published refresh queue (`EPIC-047M`)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dlgHostReads")
        self.setWindowTitle("Host reads")
        self.setModal(False)

        self.notice = NoticeBar(NoticeKind.INFORMATION, "barHostReadsNotice")
        self.venues_model = QueueVenueTableModel()
        self.jobs_model = QueueJobTableModel()
        self.bots_model = QueueBotTableModel()
        self.venues_table = _table(self.venues_model)
        self.jobs_table = _table(self.jobs_model)
        self.bots_table = _table(self.bots_model)
        self.more_jobs_label = plain_label("")
        self.more_bots_label = plain_label("")

        layout = QVBoxLayout(self)
        layout.addWidget(self.notice)
        layout.addWidget(plain_label("Venues"))
        layout.addWidget(self.venues_table)
        layout.addWidget(plain_label("Queued reads"))
        layout.addWidget(self.jobs_table)
        layout.addWidget(self.more_jobs_label)
        layout.addWidget(plain_label("Bots"))
        layout.addWidget(self.bots_table)
        layout.addWidget(self.more_bots_label)

    def show_world(self, world: HostWorld) -> None:
        kind, text = _status_notice(world)
        self.notice.show_notice(kind, text)
        queue = world.refresh_queue
        if queue is None:
            self.venues_model.set_rows(())
            self.jobs_model.set_rows(())
            self.bots_model.set_rows(())
            self.more_jobs_label.setText("")
            self.more_bots_label.setText("")
            return
        self.venues_model.set_rows(queue.venues)
        self.jobs_model.set_rows(queue.jobs)
        self.bots_model.set_rows(queue.bots)
        self.more_jobs_label.setText(
            f"{queue.more_jobs} more queued reads" if queue.more_jobs > 0 else ""
        )
        self.more_bots_label.setText(
            f"{queue.more_bots} more bots" if queue.more_bots > 0 else ""
        )
