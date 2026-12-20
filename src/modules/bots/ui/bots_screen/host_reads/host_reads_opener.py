"""`EPIC-047M` - opens the Host reads panel from its command and keeps it as fresh as the host line is.

@details The panel is built on the first open and kept (non-modal, one at a time); while it is visible it is drawn again every
`REFRESH_MS` from the tab's picture, so the age it shows grows without an event, as the host line's does. Read-only: it asks the
host for nothing and the tab opens no connection to the exchange for it.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QWidget
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_world import HostWorld
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_panel import (
    HostReadsPanel,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.command_binding import (
    ICommandBinder,
)

from .host_reads_command import HOST_READS

REFRESH_MS = 1000


class HostReadsOpener(QObject):
    """Built with the tab's backend, before its view exists: `belong_to` gives it the view it opens the panel over."""

    def __init__(self, world: Callable[[], HostWorld]) -> None:
        super().__init__()
        self._world = world
        self._owner: QWidget | None = None
        self._panel: HostReadsPanel | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(REFRESH_MS)
        self._timer.timeout.connect(self._redraw_panel)

    @property
    def redrawing(self) -> bool:
        """Whether the open panel is being drawn again each beat; false once it was closed or never opened."""
        return self._timer.isActive()

    def belong_to(self, owner: QWidget) -> None:
        self._owner = owner
        self.setParent(owner)

    def bind_to(self, binder: ICommandBinder) -> None:
        binder.bind(HOST_READS, lambda _checked: self.show_panel())

    def show_panel(self) -> None:
        if self._panel is None:
            self._panel = HostReadsPanel(self._owner)
            self._panel.finished.connect(self._timer.stop)
        self._redraw_panel()
        self._panel.show()
        self._timer.start()

    def _redraw_panel(self) -> None:
        if self._panel is not None:
            self._panel.show_world(self._world())
