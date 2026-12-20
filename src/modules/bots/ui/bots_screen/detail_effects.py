"""`EPIC-029F` — what a fresh judgement of the selected bot does to the screen.

One refresh recomputes the bot's detail (`SelectedBot.detail`) and applies it:
the figures, the verdicts and what blocks Start, which actions are live, the
levels drawn on the chart, the message on each parameter field
(`EPIC-034F`) and the backtest workbench of the bot's venue. Held apart from `BotsPresenter` so the
presenter stays an orchestrator of reads and actions.
"""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.backtest_workbenches import (
    BacktestWorkbenches,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bot_action_rules import (
    ActionAvailability,
    BotAction,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bot_chart_host import (
    BotChartHost,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_view_model import (
    BotsViewModel,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.connect_step import (
    ConnectStep,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.fix_next_item import (
    FixNextItem,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.plan_checks import (
    PlanChecks,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.selected_bot import (
    SelectedBot,
)


class DetailEffects:
    """@brief Applies the selected bot's detail to the model, chart and editor."""

    def __init__(
        self,
        selected: SelectedBot,
        model: BotsViewModel,
        charts: BotChartHost,
        backtests: BacktestWorkbenches,
        step: ConnectStep,
    ) -> None:
        self._step = step
        self._fixes = FixNextItem(model, selected, step)
        self._selected = selected
        self._model = model
        self._charts = charts
        self._backtests = backtests

    def refresh(self) -> None:
        detail = self._selected.detail()
        self._model.set_facts(detail.facts if detail else None)
        self._model.set_ladder(detail.ladder if detail else None)
        self._model.set_judgement(detail.checks if detail else PlanChecks())
        readiness = detail.readiness if detail else None
        self._step.assessed(readiness)
        self._model.set_readiness(
            readiness, self._step.state, self._fixes.available(readiness)
        )
        availability = dict(detail.availability) if detail else {}
        if (
            self._model.start_with_edits_unavailable
            and (start := availability.get(BotAction.START)) is not None
            and start.enabled
        ):
            availability[BotAction.START] = (
                ActionAvailability(False, self._model.start_with_edits_unavailable)
                if self._selected.edited is not None
                else ActionAvailability(
                    True, "Start this bot with its saved parameters."
                )
            )
        self._model.set_availability(availability)
        self._charts.draw(detail.overlay if detail else None)
        self._model.set_chart_note(detail.overlay_note if detail else "")
        panel = self._selected.panel
        if panel is not None:
            panel.show_verdicts(detail.verdicts if detail else ())
        self._backtests.follow(self._selected)
