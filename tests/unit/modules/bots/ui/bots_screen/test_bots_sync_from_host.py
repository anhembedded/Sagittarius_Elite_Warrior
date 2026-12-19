"""`BOT-245` - Bots → Sync from host, on the presenter's real wiring.

The business promise (PRO-020, decision record 2026-12-19, E6): the VPS tab shows what the host last read, and the person can ask
the host to read now. The command is the VPS tab's: off in this computer's Bots tab with the reason, off in the VPS tab until a
bot is selected and the host is reachable. Pressing it asks the Connect read with the host asked to read, and reads what the host
published again a few seconds later, so the line moves without waiting for the minute's tick."""

from __future__ import annotations

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection import (
    GetVenueConnectionQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection.handler import (
    GetVenueConnectionQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_lifecycle_fsm_matrix import (
    BotLifecycleState as S,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen import connect_step
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_commands import (
    REFRESH_FROM_HOST,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_view_model import (
    NO_HOST_TO_ASK_HERE,
)

from .bots_screen_fixtures import Answers, BotsScreen, stored


def _screen(open_bots_screen, *, select: bool = True) -> BotsScreen:
    screen = open_bots_screen([stored("b00002", S.DRAFT, name="beta grid")], Answers())
    screen.settle()
    if select:
        screen.view.model.select_requested.emit("b00002")
        screen.settle()
    return screen


def _record_connect_reads(
    monkeypatch: pytest.MonkeyPatch,
) -> list[GetVenueConnectionQuery]:
    asked: list[GetVenueConnectionQuery] = []
    real = GetVenueConnectionQueryHandler.execute

    def execute(self: GetVenueConnectionQueryHandler, query: GetVenueConnectionQuery):  # type: ignore[no-untyped-def]
        asked.append(query)
        return real(self, query)

    monkeypatch.setattr(GetVenueConnectionQueryHandler, "execute", execute)
    return asked


def test_this_computers_bots_tab_has_no_host_to_ask_and_says_so(
    open_bots_screen,
) -> None:
    screen = _screen(open_bots_screen)
    command = screen.actions.action(REFRESH_FROM_HOST)

    assert not command.isEnabled()
    assert NO_HOST_TO_ASK_HERE in command.toolTip()


def test_the_vps_tab_offers_it_for_a_selected_bot_once_the_host_is_reachable(
    open_bots_screen,
) -> None:
    screen = _screen(open_bots_screen, select=False)
    command = screen.actions.action(REFRESH_FROM_HOST)
    screen.view.model.refresh_from_host.say("")
    screen.settle()
    assert not command.isEnabled(), "no bot is selected"
    assert "Select a bot first" in command.toolTip()

    screen.view.model.select_requested.emit("b00002")
    screen.settle()
    assert command.isEnabled()

    screen.view.model.refresh_from_host.say(
        "Sync from host needs the host: not connected"
    )
    assert not command.isEnabled()
    assert "needs the host" in command.toolTip()


def test_pressing_it_asks_the_host_to_read_and_reads_what_it_published_again(
    open_bots_screen, monkeypatch: pytest.MonkeyPatch, qtbot
) -> None:
    monkeypatch.setattr(connect_step, "FOLLOW_UP_MS", (5, 10))
    asked = _record_connect_reads(monkeypatch)
    screen = _screen(open_bots_screen)
    screen.view.model.refresh_from_host.say("")
    asked.clear()

    screen.actions.action(REFRESH_FROM_HOST).trigger()
    screen.settle()
    qtbot.waitUntil(lambda: (screen.settle(), len(asked) == 3)[1], timeout=2000)

    assert [query.ask_host_to_read for query in asked] == [True, False, False]


def test_an_ordinary_connect_read_never_asks_the_host_to_read(
    open_bots_screen, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _record_connect_reads(monkeypatch)
    screen = _screen(open_bots_screen)

    screen.view.model.retry_connect_requested.emit()
    screen.settle()

    assert asked
    assert not any(query.ask_host_to_read for query in asked)
