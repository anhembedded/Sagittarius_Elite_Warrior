"""`EPIC-047E` — what the VPS Bots tab changes in the Bots screen: its doors, and three things it turns off.

@details The tab is the Bots tab's own classes on another backend (charter O4, AC7), so this file holds only the difference:
  · the dispatcher, the candle feeds and the real-money question come from the link (`IVpsTab`), and the question is a typed
    venue every time (`TypedVenueConsent`);
  · the Backtest workbench is not offered: it syncs and replays candles from Binance, which this tab never reads (decision
    record 2026-10-27, D6), and says so where its page would be;
  · New bot works while the host is connected (`EPIC-047J`): its symbols are the host's, listed from what it published
    (`IVpsTab.symbols`), and the bot is created on the host as a DRAFT through the host's own gate. With the host not
    reachable it is off, with the line's own words as its reason;
  · the line above the tab: host, keys, connected or not, the facts' age (charter O5).
Its strategy commands are the Bots tab's own, over the venues of the container the tab is given: the shell hands it a container
that serves none of this computer's venues, so its strategy commands are `HostStrategies` (`vps_strategies`): Arm and Disarm carried
to the host's own gate (`EPIC-047E` PR 3b).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_line import HostLine
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_vps_tab import IVpsTab
from Sagittarius_Elite_Warrior.src.modules.bots.ui.backtest_workbench.backtest_workbench import (
    WorkbenchPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.backtest_workbenches import (
    WorkbenchUnavailableError,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_dialogs import (
    BotsDialogs,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_view import BotsView
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.first_shown import (
    FirstShown,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.host_reads.host_reads_opener import (
    HostReadsOpener,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.i_bot_log_feed import (
    IBotLogFeed,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.remote_bot_log_feed import (
    RemoteBotLogFeed,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.typed_venue_consent import (
    TypedVenueConsent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.typed_venue_dialog import (
    ask_typed_venue,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.vps_command_ids import (
    PrefixedBinder,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.strategies.host_strategies import (
    HostStrategies,
    HostStrategyPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.strategies.i_strategy_commands import (
    IStrategyCommands,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.command_binding import (
    ICommandBinder,
)

if TYPE_CHECKING:
    from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_dependencies import (
        BotsDependencies,
        MakeStrategies,
    )

NO_BACKTEST_HERE = (
    "The Backtest runs in the Bots tab on this computer. This tab reads nothing at Binance; "
    "the host's candles are for the chart."
)
NO_ADD_TO_VPS_HERE = (
    "Add to VPS is done from the Bots tab: this tab already shows the host's bots."
)
NO_SAVE_AND_START_HERE = (
    "Save the changes first, then Start: a Start from the VPS tab does not carry "
    "unsaved edits to the host."
)
NEW_BOT_NEEDS_THE_HOST = "New bot needs the host: "
REFRESH_NEEDS_THE_HOST = "Sync from host needs the host: "


def unavailable_workbench(_venue: TradingVenue) -> WorkbenchPorts:
    raise WorkbenchUnavailableError(NO_BACKTEST_HERE)


def vps_dependencies(tab: IVpsTab, local: BotsDependencies) -> BotsDependencies:
    """`local` with the doors the link gives: what the tab shares with the Bots tab (the thread pool, the kinds, the
    notifier, the time zone) stays."""
    return replace(
        local,
        commands=tab.commands(),
        feeds=tab.candle_feed,
        symbols=tab.symbols(),
        workbench_ports=unavailable_workbench,
        consent=TypedVenueConsent(ask_typed_venue),
    )


def _opened(tab: IVpsTab, view: BotsView) -> None:
    """The first show starts the link, and the line is drawn again at once (the profile is read now)."""
    tab.opened()
    view.host_line.draw_line()


def new_bot_unavailable_for(line: HostLine) -> str:
    """Why New bot is off for the line above the tab now; `""` while the host is connected and its data is current."""
    return "" if line.ok else f"{NEW_BOT_NEEDS_THE_HOST}{line.text}"


def refresh_from_host_unavailable_for(line: HostLine) -> str:
    """Why Refresh from host is off for the line above the tab now; `""` while the host is connected (`BOT-245`)."""
    return "" if line.ok else f"{REFRESH_NEEDS_THE_HOST}{line.text}"


def follow_host_line(view: BotsView) -> None:
    """New bot follows the line above the tab: on while the host is reachable, off with the line's words otherwise."""
    view.host_line.line_drawn.connect(
        lambda line: view.model.set_new_bot_unavailable(new_bot_unavailable_for(line))
    )
    view.host_line.line_drawn.connect(
        lambda line: view.model.refresh_from_host.say(
            refresh_from_host_unavailable_for(line)
        )
    )


def vps_arrangement(tab: IVpsTab, reads: HostReadsOpener) -> Callable[[BotsView], None]:
    def arrange(view: BotsView) -> None:
        reads.belong_to(view)
        follow_host_line(view)
        view.show_host_line(tab.host_line)
        view.model.set_add_to_vps_unavailable(NO_ADD_TO_VPS_HERE)
        view.model.start_with_edits_unavailable = NO_SAVE_AND_START_HERE
        FirstShown(view, lambda: _opened(tab, view))

    return arrange


def vps_strategies(dependencies: BotsDependencies) -> MakeStrategies:
    """Arm and Disarm strategy carried to the host (`HostStrategies`), over the doors the tab was given."""

    def make(
        dialogs: BotsDialogs,
        tell: Callable[[str], None],
        status: Callable[[str, bool], None],
    ) -> IStrategyCommands:
        return HostStrategies(
            HostStrategyPorts(
                commands=dependencies.commands,
                threads=dependencies.threads,
                venues=tuple(
                    venue
                    for venue in TradingVenue
                    if venue is not TradingVenue.DISABLED
                ),
                choose=dialogs.choose_venue,
                allow_real_money=dependencies.consent.confirmed,
                set_status=status,
                tell=tell,
            )
        )

    return make


def vps_log_feed(
    tab: IVpsTab, dependencies: BotsDependencies
) -> Callable[[QObject], IBotLogFeed]:
    """The log panel of the VPS tab: the selected bot's own lines, asked of the host (`EPIC-047F`)."""
    return lambda parent: RemoteBotLogFeed(
        tab.bot_log, dependencies.threads, lambda: datetime.now(UTC), parent
    )


def vps_binder(reads: HostReadsOpener) -> Callable[[ICommandBinder], ICommandBinder]:
    """The tab's commands carry its own ids (`vps_command_ids.py`); View -> Host reads, the tab's one command of its own
    (`EPIC-047M`), is bound beside them."""

    def bound(binder: ICommandBinder) -> ICommandBinder:
        reads.bind_to(binder)
        return PrefixedBinder(binder)

    return bound
