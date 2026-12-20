"""`EPIC-047M` - the VPS tab's one command of its own: View -> Host reads, which opens the panel of the host's refresh queue.

@details Qt-free, because the shell contributes it on a headless run (`test_module_contribution_laziness.py`). It is not a
Bots command, so `vps_commands` (the twins of `bots_commands`) does not carry it; the shell adds it beside them
(`shell/vps_tab/vps_tab_screen.py`). The command only opens a window, so its text takes no "...".
"""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.core.contracts.command_contribution import (
    CommandContribution,
)

HOST_READS = "bots.vps.host_reads"
_VIEW_MENU = ("&View",)


def host_reads_command(route: str) -> CommandContribution:
    return CommandContribution(
        contributor_id="bots",
        command_id=HOST_READS,
        text="Host &reads",
        menu_path=_VIEW_MENU,
        mode=route,
    )
