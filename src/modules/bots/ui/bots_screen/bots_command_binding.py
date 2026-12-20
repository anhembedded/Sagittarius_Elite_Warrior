"""How the Bots mode performs its commands (`EPIC-033D`): each lifecycle
command asks for its action on the selected bot, as its button did, and is
enabled by that action's rule (`bot_action_rules.py`) unless another action
is in flight. The commands themselves are declared Qt-free in
`bots_commands.py`.

A disabled button used to say why in its tooltip. `EPIC-033D` accepted losing
that reason because an action's tip is fixed by its declaration; `EPIC-034A`
reversed the trade-off: the binding sets the tip on the `QAction` itself, so
the menu, the toolbar and any shortcut hint carry the reason
(`ActionAvailability.reason`), and the Plan panel shows Start's on a line.
"""

from __future__ import annotations

from PySide6.QtGui import QAction
from Sagittarius_Elite_Warrior.src.support.ui_kit.command_binding import (
    ICommandBinder,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.derived_state import DerivedState

from ..strategies.i_strategy_commands import IStrategyCommands
from .bot_action_rules import BotAction, export_plan_availability
from .bot_chart_host import BotChartHost
from .bots_chart_commands import BotsChartCommands
from .bots_commands import (
    ADD_TO_VPS,
    ARM_STRATEGY,
    BACKTEST_TAB,
    DISARM_STRATEGY,
    EXPORT_PLAN,
    FIT_LEVELS,
    FIX_NEXT,
    LIVE_TAB,
    NEW_BOT,
    REFRESH_EXCHANGE,
    REFRESH_FILLS,
    REFRESH_FROM_HOST,
    RETRY_CONNECTION,
    lifecycle_id,
)
from .bots_view import BotsView
from .bots_view_model import BotsViewModel
from .kind_command_binding import KindCommands

NO_SELECTION_REASON = "Select a bot first."
ANOTHER_ACTION_REASON = "Another action is still running."


def bind_bots_commands(
    binder: ICommandBinder,
    view_model: BotsViewModel,
    strategies: IStrategyCommands,
    charts: BotChartHost | None = None,
    view: BotsView | None = None,
) -> None:
    """What `BotsPresenter.bind_commands` binds."""
    if view is not None:
        _bind_centre_tabs(binder, view)
        BotsChartCommands(view, view_model).bind_commands(binder)
    new_bot = DerivedState(
        view_model.action_in_flight_changed,
        lambda: not view_model.action_in_flight and not view_model.new_bot_unavailable,
        view_model,
    )
    new_bot.listen(view_model.new_bot_availability_changed)
    binder.bind(
        NEW_BOT,
        lambda _checked: view_model.new_bot_requested.emit(),
        enabled=new_bot.changed,
        initially_enabled=new_bot.value,
    )
    # The fills belong to the selected bot: with none selected the read has
    # nothing to fetch, so the command waits for a selection, as it did in
    # the selected bot's Fills tab.
    fills = DerivedState(
        view_model.selection_changed,
        lambda: view_model.selected is not None and not view_model.action_in_flight,
        view_model,
    )
    fills.listen(view_model.action_in_flight_changed)
    binder.bind(
        REFRESH_FILLS,
        lambda _checked: view_model.refresh_fills_requested.emit(),
        enabled=fills.changed,
        initially_enabled=fills.value,
    )
    # `BOT-174`: the exchange's facts are the selected bot's, like its fills.
    binder.bind(
        REFRESH_EXCHANGE,
        lambda _checked: view_model.refresh_exchange_requested.emit(),
        enabled=fills.changed,
        initially_enabled=fills.value,
    )
    # The levels are the selected bot's; with none selected nothing is drawn.
    chart = DerivedState(
        view_model.selection_changed,
        lambda: view_model.selected is not None,
        view_model,
    )
    binder.bind(
        FIT_LEVELS,
        lambda _checked: view_model.fit_levels_requested.emit(),
        enabled=chart.changed,
        initially_enabled=chart.value,
    )
    # `EPIC-034D`: a venue account that could not be read is read again.
    retry = DerivedState(
        view_model.connect_changed,
        lambda: view_model.connect_view.can_retry,
        view_model,
    )
    binder.bind(
        RETRY_CONNECTION,
        lambda _checked: view_model.retry_connect_requested.emit(),
        enabled=retry.changed,
        initially_enabled=retry.value,
    )
    # `EPIC-034H`: the first fix of what is left before Start, while there is one.
    fix = DerivedState(
        view_model.readiness_changed,
        lambda: view_model.fixable and not view_model.action_in_flight,
        view_model,
    )
    fix.listen(view_model.action_in_flight_changed)
    binder.bind(
        FIX_NEXT,
        lambda _checked: view_model.fix_next_requested.emit(),
        enabled=fix.changed,
        initially_enabled=fix.value,
    )
    _bind_export_plan(binder, view_model)
    _bind_add_to_vps(binder, view_model)
    _bind_refresh_from_host(binder, view_model)
    for action in BotAction:
        _bind_lifecycle(binder, view_model, action)
    # The selected kind's own commands follow its toolbar; the presenter
    # hands each new editor over (`KindCommands.follow_panel_of`).
    KindCommands(view_model).bind_commands(binder)
    # Arm and Disarm ask which venue (`BOT-219`).
    strategies.bind_commands(binder, ARM_STRATEGY, DISARM_STRATEGY)
    # Live stream follows the selected bot's chart, when the mode has charts.
    if charts is not None:
        charts.bind_commands(binder)


def _bind_export_plan(binder: ICommandBinder, view_model: BotsViewModel) -> None:
    """`BOT-176`: live while a bot exists, and the tip says why not otherwise."""
    has_bots = DerivedState(
        view_model.bots_changed,
        lambda: export_plan_availability(len(view_model.bots)).enabled,
        view_model,
    )
    binder.bind(
        EXPORT_PLAN,
        lambda _checked: view_model.export_plan_requested.emit(),
        enabled=has_bots.changed,
        initially_enabled=has_bots.value,
    )
    qaction = binder.action(EXPORT_PLAN)
    declared = qaction.toolTip()

    def say() -> None:
        reason = export_plan_availability(len(view_model.bots)).reason
        qaction.setToolTip(f"{declared}\n{reason}")

    view_model.bots_changed.connect(say)
    say()


def _bind_add_to_vps(binder: ICommandBinder, view_model: BotsViewModel) -> None:
    """`EPIC-047E`: live for the selected bot while no action runs, and in the Bots tab only; the tip says why not."""
    state = DerivedState(
        view_model.selection_changed,
        lambda: _add_to_vps_availability(view_model)[0],
        view_model,
    )
    state.listen(view_model.action_in_flight_changed)
    state.listen(view_model.add_to_vps_availability_changed)
    binder.bind(
        ADD_TO_VPS,
        lambda _checked: view_model.add_to_vps_requested.emit(),
        enabled=state.changed,
        initially_enabled=state.value,
    )
    qaction = binder.action(ADD_TO_VPS)
    declared = qaction.toolTip()

    def say() -> None:
        qaction.setToolTip(f"{declared}\n{_add_to_vps_availability(view_model)[1]}")

    for changed in (
        view_model.selection_changed,
        view_model.action_in_flight_changed,
        view_model.add_to_vps_availability_changed,
    ):
        changed.connect(say)
    say()


def _add_to_vps_availability(view_model: BotsViewModel) -> tuple[bool, str]:
    if view_model.add_to_vps_unavailable:
        return False, view_model.add_to_vps_unavailable
    if view_model.selected is None:
        return False, NO_SELECTION_REASON
    if view_model.action_in_flight:
        return False, ANOTHER_ACTION_REASON
    return True, "Create this bot on the VPS host as a DRAFT."


def _bind_refresh_from_host(binder: ICommandBinder, view_model: BotsViewModel) -> None:
    """`BOT-245`: the VPS tab's, live for the selected bot while no action runs and the host is reachable; the tip says why not."""
    state = DerivedState(
        view_model.selection_changed,
        lambda: _refresh_from_host_availability(view_model)[0],
        view_model,
    )
    state.listen(view_model.action_in_flight_changed)
    state.listen(view_model.refresh_from_host.changed)
    binder.bind(
        REFRESH_FROM_HOST,
        lambda _checked: view_model.refresh_from_host_requested.emit(),
        enabled=state.changed,
        initially_enabled=state.value,
    )
    qaction = binder.action(REFRESH_FROM_HOST)
    declared = qaction.toolTip()

    def say() -> None:
        qaction.setToolTip(
            f"{declared}\n{_refresh_from_host_availability(view_model)[1]}"
        )

    for changed in (
        view_model.selection_changed,
        view_model.action_in_flight_changed,
        view_model.refresh_from_host.changed,
    ):
        changed.connect(say)
    say()


def _refresh_from_host_availability(view_model: BotsViewModel) -> tuple[bool, str]:
    if view_model.refresh_from_host.unavailable:
        return False, view_model.refresh_from_host.unavailable
    if view_model.selected is None:
        return False, NO_SELECTION_REASON
    if view_model.action_in_flight:
        return False, ANOTHER_ACTION_REASON
    return True, "Ask the host to read this bot's venue account now."


def _bind_lifecycle(
    binder: ICommandBinder, view_model: BotsViewModel, action: BotAction
) -> None:
    def applies() -> bool:
        rule = view_model.availability.get(action)
        return rule is not None and rule.enabled and not view_model.action_in_flight

    state = DerivedState(view_model.actions_changed, applies, view_model)
    state.listen(view_model.action_in_flight_changed)
    command = lifecycle_id(action)
    binder.bind(
        command,
        lambda _checked: view_model.action_requested.emit(action.value),
        enabled=state.changed,
        initially_enabled=state.value,
    )
    _keep_tip_in_step(binder.action(command), view_model, action)


def _keep_tip_in_step(
    qaction: QAction, view_model: BotsViewModel, action: BotAction
) -> None:
    """The action's tip says what it does, and while it is disabled why not:
    `ActionAvailability.reason`, updated as the selection and the bot change."""
    declared = qaction.toolTip()

    def say() -> None:
        rule = view_model.availability.get(action)
        reason = rule.reason if rule is not None else NO_SELECTION_REASON
        if view_model.action_in_flight and rule is not None and rule.enabled:
            reason = ANOTHER_ACTION_REASON
        qaction.setToolTip(f"{declared}\n{reason}")

    view_model.actions_changed.connect(say)
    view_model.action_in_flight_changed.connect(say)
    say()


def _bind_centre_tabs(binder: ICommandBinder, view: BotsView) -> None:
    """View → Live chart and View → Backtest (`EPIC-040E`); the second follows the tab."""
    binder.bind(LIVE_TAB, lambda _checked: view.show_live())
    binder.bind(
        BACKTEST_TAB,
        lambda _checked: view.show_backtest(),
        enabled=view.backtest_enabled_changed,
        initially_enabled=view.backtest_enabled,
    )
