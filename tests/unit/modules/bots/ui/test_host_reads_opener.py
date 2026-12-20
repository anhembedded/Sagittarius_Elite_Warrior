"""`EPIC-047M` - the open Host reads panel is drawn again from the tab's picture, so an age that grows shows without an event.

The business promise: while the window is open the owner sees the host's queue as it is now, not as it was at the press; once
closed it asks the picture for nothing.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from PySide6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_world import (
    HostFile,
    HostFileState,
    HostWorld,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_opener import (
    HostReadsOpener,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_panel import (
    HostReadsPanel,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.preview import (
    sample_world,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.command_binding import (
    ICommandBinder,
)


class _Pictures:
    def __init__(self, world: HostWorld) -> None:
        self.world = world
        self.asked = 0

    def __call__(self) -> HostWorld:
        self.asked += 1
        return self.world


def _opened(
    qtbot: QtBot, pictures: _Pictures
) -> tuple[HostReadsPanel, HostReadsOpener, QWidget]:
    """The panel with the opener and the owner that keep it alive, as the backend and the view do in the app."""
    owner = QWidget()
    qtbot.addWidget(owner)
    opener = HostReadsOpener(pictures)
    opener.belong_to(owner)
    opener.show_panel()
    panel = owner.findChild(HostReadsPanel)
    assert panel is not None
    return panel, opener, owner


def test_the_open_panel_follows_the_picture_without_an_event(qtbot: QtBot) -> None:
    pictures = _Pictures(sample_world())
    panel, _opener, _owner = _opened(qtbot, pictures)
    first = panel.notice.text
    assert "2 s old" in first

    older = replace(
        pictures.world,
        queue_file=HostFile(HostFileState.LIVE, age_s=9.0, looked_at=datetime.now(UTC)),
    )
    pictures.world = older

    qtbot.waitUntil(lambda: "9 s old" in panel.notice.text, timeout=3000)


def test_a_closed_panel_asks_the_picture_for_nothing(qtbot: QtBot) -> None:
    pictures = _Pictures(sample_world())
    panel, _opener, _owner = _opened(qtbot, pictures)
    panel.close()
    asked = pictures.asked

    qtbot.wait(1300)

    assert pictures.asked == asked


def test_it_is_bound_to_the_one_command_of_the_tab(qtbot: QtBot) -> None:
    bound: list[str] = []

    class _Binder(ICommandBinder):
        def bind(self, action_id, handler, **_kw):  # type: ignore[no-untyped-def]
            bound.append(action_id)

        def action(self, action_id):  # type: ignore[no-untyped-def]
            raise AssertionError

    HostReadsOpener(_Pictures(sample_world())).bind_to(_Binder())

    assert bound == ["bots.vps.host_reads"]
