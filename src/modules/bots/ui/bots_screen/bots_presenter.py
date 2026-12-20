"""`EPIC-029F` — the Bots screen's presenter.

Reads the bots through the bots queries, never the store (`BotChangedEvent`
says when to read again, coalesced so a burst of fills is one read); judges
the selected bot's parameters through its kind on every edit; and sends one
command at a time through `BotActionsCoordinator`, locking the screen while
it runs (`async-ui-action-rule.md`). A late answer to an action or a read
that is no longer current is dropped and logged, never shown.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import TYPE_CHECKING

from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_fills import (
    BotFills,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    PlannerMarket,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.list_bots import (
    BotList,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_command_result import (
    BotCommandResult,
    BotRefusal,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_snapshot import (
    BotSnapshot,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_profile import (
    BOT_MARKET,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bot_tick_feed import BotTickFeed
from Sagittarius_Elite_Warrior.src.support.ui_kit.action_ownership_tracker import (
    ActionOutcome,
    ActionOwnershipTracker,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.command_presenter import (
    CommandPresenter,
    ICommandBinder,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.single_shot_timer import (
    single_shot_timer,
)
from sagittarius_engine.extensions.fsm.declarative_state_machine import (
    DeclarativeStateMachine,
)

from .add_to_vps_flow import AddToVps
from .backtest_workbenches import BacktestWorkbenches
from .bot_action_rules import BotAction
from .bot_actions_coordinator import BotActionsCoordinator
from .bot_changes_feed import BotChangesFeed
from .bot_chart_host import BotChartHost
from .bot_commands import PendingAction, command_for
from .bot_venues import BotVenues
from .bots_command_binding import bind_bots_commands
from .bots_dependencies import BotsBackend, backend_for
from .bots_dialogs import BotsDialogs, dialogs_for
from .bots_failures import BotsFailures
from .bots_ui_fsm_matrix import (
    BOTS_UI_TRANSITIONS,
    BotsUiEvent,
    BotsUiState,
    selection_event,
    settled_event,
)
from .connect_effects import ConnectEffects
from .connect_step import ConnectStep
from .detail_effects import DetailEffects
from .exchange_check import ExchangeCheck
from .fenced_reads import BotQueries, FencedReads, ReadKind
from .kind_command_binding import KindCommands
from .new_bot_symbols import new_bot_symbols
from .plan_export_flow import PlanExport
from .planner_recovery import PlannerRecovery
from .presenter_pacing import ACTION, COALESCE_MS, REJUDGE_MS, BotsClock, utc_now
from .selected_bot import SelectedBot

if TYPE_CHECKING:
    from sagittarius_engine.interfaces.i_container import IContainer

    from .bots_view import BotsView

logger = logging.getLogger("App.Bots.Screen")


class BotsPresenter(CommandPresenter):
    """@brief Orchestrates the Bots screen."""

    # The engine declares both as plain `None` defaults, untyped, so any real
    # value is an "incompatible override" to mypy; the FSM reads them as-is.
    INITIAL_STATE = BotsUiState.NO_SELECTION  # type: ignore[assignment]
    UI_TRANSITION_MATRIX = BOTS_UI_TRANSITIONS  # type: ignore[assignment]

    def __init__(
        self,
        view: BotsView,
        container: IContainer,
        *,
        dialogs: BotsDialogs | None = None,
        now: Callable[[], datetime] = utc_now,
        backend: BotsBackend | None = None,
    ) -> None:
        super().__init__(view, container)
        backend = backend or backend_for(container)
        deps = backend.dependencies
        threads, commands = deps.threads, deps.commands
        self._model = view.model
        backend.give_to(view)
        self._dialogs = dialogs or dialogs_for(
            view,
            new_bot_symbols(deps.symbols, threads, container, deps.notifier),
            deps.consent,
        )
        self._now, self._catalog, self._binder_of = now, deps.kinds, backend.binder_of
        self._ticks = BotTickFeed(self.event_bus, BOT_MARKET, parent=self)
        self._charts = BotChartHost(deps.chart_ports(self._ticks))
        self._reads = FencedReads(
            threads, {kind: ActionOwnershipTracker() for kind in ReadKind}
        )
        self._actions: ActionOwnershipTracker[str, PendingAction, BotsUiState] = (
            ActionOwnershipTracker()
        )
        self._backtests = BacktestWorkbenches(deps.workbench_ports, self._catalog, view)
        self._queries = BotQueries(commands, self._reads, lambda: self._model.selected)
        self._account = ConnectStep(threads, commands, now, deps.notifier, self)
        self._failures = BotsFailures(
            deps.notifier,
            self._queries.again,
            self._model.set_fills,
            self._account.venue_refused,
        )
        self._commands = BotActionsCoordinator(commands, threads)
        PlanExport(self._model, self._queries, self._dialogs, deps.notifier)
        AddToVps(self._model, self._queries, self._dialogs, deps.notifier)
        self._changes = BotChangesFeed(self.event_bus, parent=self)
        self._log = backend.log_feed(self)
        self._selected = SelectedBot(self._catalog, now, commands)
        self._venues = BotVenues(
            self._queries,
            self._model,
            self._selected,
            self._account,
            self._select,
        )
        self._detail = DetailEffects(
            self._selected, self._model, self._charts, self._backtests, self._account
        )
        self._refresh_detail = self._detail.refresh
        self._exchange = ExchangeCheck(
            self._queries, self._reads, self._selected, self._refresh_detail
        )
        self._account_effects = ConnectEffects(
            self._account, view, self._charts, self._selected, self._refresh_detail
        )
        self._recovery = PlannerRecovery(self._account, self._selected, self._queries)
        self._select_after_create, self._closed = "", False
        self._reread = single_shot_timer(self, COALESCE_MS, self._queries.bots)
        self._rejudge = single_shot_timer(self, REJUDGE_MS, self._refresh_detail)
        self._clock = BotsClock(
            self, deps.instance, self._queries.bots, self._refresh_detail
        )
        self._clock.timeout.connect(self._venues.refresh)
        if not deps.instance.read_only:
            # A read-only copy's beat re-reads the bots, whose answer asks again.
            self._clock.timeout.connect(self._exchange.recheck_run)
        self.strategies = backend.strategies(
            self._dialogs, view.output_log.append, self._model.set_status
        )
        for event_type, handler in self.strategies.subscriptions:
            self.subscribe(event_type, handler)
        self._connect()
        self._clock.start()
        self._queries.bots()

    # -- wiring ------------------------------------------------------------ #

    def _connect(self) -> None:
        model = self._model
        model.select_requested.connect(self._on_select)
        model.new_bot_requested.connect(self._on_new_bot)
        model.action_requested.connect(self._on_action)
        model.venue_change_requested.connect(self._on_venue_change)
        model.refresh_fills_requested.connect(
            lambda: self._queries.fills(self._model.selected)
        )
        model.fit_levels_requested.connect(self._charts.fit_levels)
        model.refresh_exchange_requested.connect(self._exchange.refresh)
        self._reads.answered.connect(self._on_read_answered)
        self._reads.failed.connect(self._failures.read_failed)
        self._commands.finished.connect(self._on_finished)
        self._changes.changed.connect(self._on_bot_changed)
        self._log.feed_model(model)

    # -- reads ------------------------------------------------------------- #

    def _on_bot_changed(self, _bot_id: str, _removed: bool) -> None:
        """A write reaches the screen queued from the writer's thread, so it
        can land after `shutdown()`; it then arms nothing (`BUG-149`)."""
        if self._closed:
            logger.debug("Bots screen: a bot change after shutdown is ignored")
            return
        self._reread.start()

    def _on_read_answered(self, kind: ReadKind, label: str, answer: object) -> None:
        self._failures.read_recovered(kind)
        selected = self._model.selected
        if kind is ReadKind.LIST and isinstance(answer, BotList):
            self._on_list(answer)
        elif label and (selected is None or label != selected.bot_id):
            logger.debug(
                "Bots screen: %s for %s arrived after the selection moved",
                kind.value,
                label,
            )
        elif kind is ReadKind.PLANNER and isinstance(answer, PlannerMarket):
            self._selected.take_market(answer)
            self._model.learn_market(answer)
            self._refresh_detail()
        elif kind is ReadKind.FILLS and isinstance(answer, BotFills):
            self._failures.fills_answered(answer)

    def _on_list(self, bots: BotList) -> None:
        self._model.set_bots(bots.bots)
        self._failures.files_refused([refused.name for refused in bots.refused])
        wanted = self._select_after_create or (
            self._model.selected.bot_id if self._model.selected else ""
        )
        fresh = next((bot for bot in bots.bots if bot.bot_id == wanted), None)
        if self._busy():
            self._model.set_selected(fresh)
            if fresh is not None:
                self._selected.take_snapshot(fresh)
        elif fresh is not None and self._select_after_create:
            self._select_after_create = ""
            self._select(fresh)
        elif fresh is None or self._model.selected is None:
            if self._model.selected is not None:
                self._select(None)
        else:
            self._exchange.follow_a_change(self._model.selected, fresh)
            self._model.set_selected(fresh)
            self._selected.take_snapshot(fresh)
            self._dispatch(selection_event(fresh))
            if self._venues.moved(fresh):
                self._venues.follow(fresh)
            else:
                self._account_effects.present_chart(fresh)
        self._exchange.recheck_run()
        self._refresh_detail()

    # -- selection and detail ---------------------------------------------- #

    def _on_select(self, bot_id: str) -> None:
        if self._busy():
            return
        current = self._model.selected
        if current is not None and current.bot_id == bot_id:
            return
        self._select(
            next((bot for bot in self._model.bots if bot.bot_id == bot_id), None)
        )

    def _select(self, bot: BotSnapshot | None) -> None:
        self._model.set_selected(bot)
        self._dispatch(selection_event(bot))
        panel = self._selected.select(bot)
        if panel is not None:
            panel.config_changed.connect(self._on_config_edited)
        self.view.set_kind_panel(panel)
        KindCommands.follow_panel_of(self._model, panel)
        self._account.select(bot)
        self._exchange.follow(bot)
        if bot is not None:
            self._queries.planner(bot)
            self._queries.fills(bot)

    def _on_config_edited(self, config: Mapping[str, str]) -> None:
        self._selected.edit(config)
        self._rejudge.start()

    # -- actions ----------------------------------------------------------- #

    def _on_action(self, value: str) -> None:
        bot = self._model.selected
        if bot is None or self._busy():
            return
        action = BotAction(value)
        self._selected.read_editor()
        if (
            action is BotAction.START
            and self._model.start_with_edits_unavailable
            and self._selected.edited is not None
        ):
            # Refuse before `command_for` asks the real-money question (`BUG-284`).
            label = f"{value} {bot.name}"
            reason = self._model.start_with_edits_unavailable
            self._model.set_status(f"{label}: not done.", True)
            self._failures.command_refused(
                label,
                BotCommandResult.refused(
                    BotRefusal.PARAMETERS_REFUSED, reason, bot.bot_id
                ),
                "",
            )
            logger.info("Bots screen: %s %s", label, "refused")
            self._refresh_detail()
            return
        command = command_for(action, bot, self._dialogs, self._selected.edited)
        if command is not None:
            self._begin(PendingAction(f"{value} {bot.name}", action), command)

    def bind_commands(self, binder: ICommandBinder) -> None:
        binder = self._binder_of(binder)
        bind_bots_commands(
            binder, self._model, self.strategies, self._charts, self.view
        )

    def _on_venue_change(self, value: str) -> None:
        move = None if self._busy() else self._venues.move_to(value)
        if move is not None:
            self._begin(*move)

    def _on_new_bot(self) -> None:
        if self._busy() or self._model.new_bot_unavailable:
            return
        kinds = [kind.kind_id for kind in self._catalog.kinds()]
        command = self._venues.new_bot(self._dialogs.ask_new_bot, kinds)
        if command is not None:
            self._begin(PendingAction(f"Create {command.name}"), command)

    def _begin(self, pending: PendingAction, command: object) -> None:
        previous = (
            self.fsm.current_state if self.fsm is not None else BotsUiState.NO_SELECTION
        )
        label = pending.label
        action = self._actions.begin_action(ACTION, pending, previous)
        self._dispatch(BotsUiEvent.ACTION_STARTED)
        self._model.set_status(f"{label}…", False)
        logger.info("Bots screen: %s", label)
        self._commands.send(action.action_id, command)

    def _on_finished(self, action_id: int, result: object, detail: str) -> None:
        if not self._actions.is_current_pending(action_id, ACTION):
            self._actions.log_stale_callback("_on_finished", action_id, ACTION)
            return
        active = self._actions.active_action
        pending = active.config if active else PendingAction("")
        label = pending.label
        accepted = isinstance(result, BotCommandResult) and result.accepted
        self._actions.finish_action(
            action_id, ActionOutcome.SUCCEEDED if accepted else ActionOutcome.FAILED
        )
        if accepted and isinstance(result, BotCommandResult):
            self._model.set_status(
                self._selected.accepted_status(label, pending.action), False
            )
            if pending.creates_bot and result.bot_id:
                self._select_after_create = result.bot_id
            if pending.action in (BotAction.SAVE, BotAction.START):
                # Save and start saved the edits too (`EPIC-034H`, D8).
                self._selected.saved()
        else:
            self._model.set_status(f"{label}: not done.", True)
            self._failures.command_refused(label, result, detail)
        logger.info("Bots screen: %s %s", label, "accepted" if accepted else "refused")
        self._dispatch(settled_event(self._model.selected))
        self._follow_selection()
        self._exchange.refresh()
        self._venues.refresh()
        self._queries.bots()

    def _follow_selection(self) -> None:
        """A list read that landed during the action may have moved the
        selection (the bot gone); the detail follows it here, once the screen
        may select again, so no bot's facts outlive it."""
        shown = self._selected.bot
        wanted = self._model.selected
        if (shown.bot_id if shown else None) != (wanted.bot_id if wanted else None):
            self._select(wanted)
        elif wanted is not None and self._venues.moved(wanted):
            self._venues.follow(wanted)
        else:
            self._refresh_detail()

    # -- helpers ----------------------------------------------------------- #

    def _busy(self) -> bool:
        return (
            self.fsm is not None
            and self.fsm.current_state is BotsUiState.ACTION_IN_FLIGHT
        )

    def _dispatch(self, event: BotsUiEvent) -> None:
        fsm = self.fsm
        if isinstance(fsm, DeclarativeStateMachine) and fsm.can_dispatch(event):
            fsm.dispatch(event)
        self._model.set_action_in_flight(self._busy())

    def shutdown(self) -> None:
        """Answers in flight are dropped; the chart's stream and the log
        handler are released; nothing is cancelled at the exchange."""
        self._closed = True
        self._actions.invalidate_active()
        self._reads.drop_all()
        for timer in (self._reread, self._rejudge, self._clock):
            timer.stop()
        self._account.stop()
        self._charts.close()
        self._backtests.close()
        self._log.close()
        self._changes.stop()
        self._ticks.stop()
