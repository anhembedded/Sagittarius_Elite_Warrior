"""`EPIC-047M` (AC1) - View -> Host reads opens the panel of the host's refresh queue from the VPS tab.

The business promise: the owner reaches the queue view from the tab itself; the command is the tab's own (a twin of no Bots
command), it opens a non-modal window, and the window says what the tab's picture says (here: the host published no queue).
"""

from __future__ import annotations

from pathlib import Path

from pytestqt.qtbot import QtBot
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_command import (
    HOST_READS,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_panel import (
    HostReadsPanel,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_screen import (
    open_vps_screen,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import VpsTabWorld


def test_the_command_opens_the_panel_over_the_tabs_picture(
    tab: VpsTabWorld, tmp_path: Path, qtbot: QtBot
) -> None:
    vps = open_vps_screen(tmp_path, qtbot, tab)
    vps.screen.settle()
    assert vps.screen.view.findChildren(HostReadsPanel) == []

    vps.actions.action(HOST_READS).trigger()

    panels = vps.screen.view.findChildren(HostReadsPanel)
    assert len(panels) == 1
    assert panels[0].isVisible()
    assert not panels[0].isModal()
    assert "not published" in panels[0].notice.text.lower()


def test_a_second_trigger_reuses_the_one_panel(
    tab: VpsTabWorld, tmp_path: Path, qtbot: QtBot
) -> None:
    vps = open_vps_screen(tmp_path, qtbot, tab)
    vps.screen.settle()

    vps.actions.action(HOST_READS).trigger()
    vps.actions.action(HOST_READS).trigger()

    assert len(vps.screen.view.findChildren(HostReadsPanel)) == 1
