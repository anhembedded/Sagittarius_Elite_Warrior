"""`BOT-245` - whether one command works in this tab, and why not.

@details A command that only one kind of tab has (Sync from host is the VPS tab's) is off with a reason in the other, and the
tab's arrangement turns it on. The reason is the command's tooltip and its words when the person asks why it is grey. It is
an object of its own, not another setter on the view model, which already carries the tab's whole surface.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class CommandAvailability(QObject):
    """The reason a command is off now, `""` while it is on; `changed` says it moved."""

    changed = Signal()

    def __init__(self, unavailable: str = "", parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.unavailable = unavailable

    def say(self, reason: str) -> None:
        if reason != self.unavailable:
            self.unavailable = reason
            self.changed.emit()
