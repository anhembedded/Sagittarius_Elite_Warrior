"""`EPIC-047E` - the VPS tab's line above the screen, its own command ids, and the link starting only when it is shown."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

from PySide6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_line import HostLine
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bot_action_rules import (
    ActionAvailability,
    BotAction,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_commands import (
    NEW_BOT,
    bots_commands,
    lifecycle_id,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_presenter import (
    BotsPresenter,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_view import BotsView
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_view_model import (
    BotsViewModel,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.detail_effects import (
    DetailEffects,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.first_shown import (
    FirstShown,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_line_bar import (
    HostLineBar,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.plan_checks import (
    PlanChecks,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.vps_backend import (
    NO_SAVE_AND_START_HERE,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.vps_command_ids import (
    VPS_COMMAND_PREFIX,
    vps_command_id,
    vps_commands,
)


def test_the_bots_tab_shows_no_line(qtbot: QtBot) -> None:
    view = BotsView()
    qtbot.addWidget(view)
    view.show()

    assert view.host_line.isHidden()


def test_a_down_link_is_a_warning_and_a_live_one_is_information(qtbot: QtBot) -> None:
    lines = [HostLine("up", True)]
    bar = HostLineBar()
    qtbot.addWidget(bar)

    bar.show_line_of(lambda: lines[0])
    assert bar.text == "up"
    up_kind = bar.kind

    lines[0] = HostLine("disconnected, data as of 12:00", False)
    bar.draw_line()

    assert bar.text == "disconnected, data as of 12:00"
    assert bar.kind != up_kind


def test_the_line_is_asked_again_on_its_own(qtbot: QtBot) -> None:
    asked: list[int] = []
    bar = HostLineBar()
    qtbot.addWidget(bar)

    bar.show_line_of(lambda: HostLine(str(asked.append(1) or len(asked)), True))

    qtbot.waitUntil(lambda: len(asked) >= 2, timeout=3000)


def test_the_vps_commands_are_the_bots_commands_under_their_own_ids() -> None:
    bots = [command.command_id for command in bots_commands("bots")]
    vps = [command.command_id for command in vps_commands("vps_bots")]

    assert len(vps) == len(set(vps))
    assert not set(vps) & set(bots)
    assert vps == [vps_command_id(command_id) for command_id in bots]
    assert all(command_id.startswith(VPS_COMMAND_PREFIX) for command_id in vps)
    assert vps_command_id(NEW_BOT) == f"{VPS_COMMAND_PREFIX}.new_bot"
    assert {command.mode for command in vps_commands("vps_bots")} == {"vps_bots"}


def test_the_vps_tab_labels_start_without_save_and_start() -> None:
    """`BUG-284`: the VPS tab refuses Start with unsaved edits (D2), so its button says Start."""
    bots_start = next(
        command
        for command in bots_commands("bots")
        if command.command_id == lifecycle_id(BotAction.START)
    )
    vps_start = next(
        command
        for command in vps_commands("vps_bots")
        if command.command_id == vps_command_id(lifecycle_id(BotAction.START))
    )

    assert bots_start.text == "Save and s&tart"
    assert vps_start.text == "S&tart"


def test_detail_effects_disables_start_on_unsaved_edits_in_the_vps_tab() -> None:
    """`BUG-284`: Start disables with the VPS reason while edits exist and re-enables once saved."""
    model = BotsViewModel()
    model.set_start_with_edits_unavailable(NO_SAVE_AND_START_HERE)
    detail = SimpleNamespace(
        facts=None,
        ladder=None,
        checks=PlanChecks(),
        readiness=None,
        availability={BotAction.START: ActionAvailability(True, "original")},
        overlay=None,
        overlay_note="",
        verdicts=(),
    )
    selected = SimpleNamespace(edited={"lower": "1"}, panel=None, detail=lambda: detail)
    effects = DetailEffects(
        selected=selected,  # type: ignore[arg-type]
        model=model,
        charts=Mock(),
        backtests=Mock(),
        step=Mock(state=model.readiness_state),
    )

    effects.refresh()
    assert model.availability[BotAction.START] == ActionAvailability(
        False, NO_SAVE_AND_START_HERE
    )

    selected.edited = None
    effects.refresh()
    assert model.availability[BotAction.START].enabled is True
    assert "saved parameters" in model.availability[BotAction.START].reason

    detail.availability = {BotAction.START: ActionAvailability(False, "not ready")}
    selected.edited = {"lower": "1"}
    effects.refresh()
    assert model.availability[BotAction.START] == ActionAvailability(
        False, "not ready"
    )


def test_start_with_unsaved_edits_refuses_before_asking_for_real_money() -> None:
    """`BUG-284`: `_on_action(START)` refuses locally before `allow_real_money` is called."""
    bot = SimpleNamespace(bot_id="b-1", name="MAIN_NET_ETH")
    model = BotsViewModel()
    model.selected = bot  # type: ignore[assignment]
    model.set_start_with_edits_unavailable(NO_SAVE_AND_START_HERE)
    dialogs = Mock()
    failures = Mock()
    presenter = BotsPresenter.__new__(BotsPresenter)
    presenter._model = model
    presenter._busy = lambda: False  # type: ignore[method-assign]
    presenter._selected = SimpleNamespace(  # type: ignore[assignment]
        read_editor=Mock(), edited={"lower": "1"}
    )
    presenter._dialogs = dialogs
    presenter._failures = failures
    presenter._refresh_detail = Mock()  # type: ignore[method-assign]

    presenter._on_action(BotAction.START.value)

    dialogs.allow_real_money.assert_not_called()
    failures.command_refused.assert_called_once()
    presenter._refresh_detail.assert_called_once()
    assert "not done" in model.statusMessage


def test_something_runs_once_on_the_first_show_and_not_before(qtbot: QtBot) -> None:
    calls: list[int] = []
    widget = QWidget()
    qtbot.addWidget(widget)
    FirstShown(widget, lambda: calls.append(1))
    assert calls == []

    widget.show()
    widget.hide()
    widget.show()

    assert calls == [1]
