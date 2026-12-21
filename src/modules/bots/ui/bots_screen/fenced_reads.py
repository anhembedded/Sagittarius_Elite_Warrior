"""`EPIC-029F` — the Bots screen's reads, off the UI thread and fenced.

Each read is its own kind: the list, the planner's market numbers for
the selected bot, its fills, what the exchange says about its symbol
and account (`BOT-174`), its liquidation facts its Run facts and the
venues a bot may be on (`EPIC-048B`). A newer read of a kind supersedes the older one, whose answer
is then dropped as stale (`async-ui-action-rule.md` §1): selecting another
bot while the first one's fills load never shows the first one's fills. The
presenter owns the trackers (one per kind) and hands them here; this
coordinator only runs, marshals and checks.

`drop_all()` is final: a read asked after it is refused here, never submitted,
because by then the app's pool may have shut down and would raise
(`BUG-149`).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from contextlib import suppress
from enum import Enum

from PySide6.QtCore import Signal
from Sagittarius_Elite_Warrior.src.core.contracts.i_command_dispatcher import (
    ICommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.core.contracts.i_notifier import failure_detail
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.export_bot_plan import (
    ExportBotPlanQuery,
    UnknownBotsError,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_fills import (
    GetBotFillsQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_run_facts import (
    GetBotRunFactsQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_exchange_facts import (
    GetExchangeFactsQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_plan_risk_facts import (
    GetPlanRiskFactsQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    GetPlannerMarketQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_choices import (
    GetVenueChoicesQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.list_bots import (
    ListBotsQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.use_cases.add_bot_to_vps import (
    AddBotToVpsCommand,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.use_cases.export_bot_plan_to_file import (
    ExportBotPlanToFileCommand,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_snapshot import (
    BotSnapshot,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.action_ownership_tracker import (
    ActionOutcome,
    ActionOwnershipTracker,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.ui_thread_relay import UiThreadRelay
from sagittarius_engine.interfaces.i_thread_manager import IThreadManager

logger = logging.getLogger("App.Bots.Screen")


class ReadKind(str, Enum):
    LIST = "list"
    PLANNER = "planner"
    FILLS = "fills"
    #: `EPIC-034D` — the selected bot's venue account; read by `ConnectStep`'s
    #: own `FencedReads`, so the screen's presenter never sees its answers.
    CONNECT = "connect"
    #: `BOT-174` — what the exchange says about the selected bot's symbol and
    #: account, the facts the exchange rules of its readiness are judged on.
    EXCHANGE = "exchange"
    #: `EPIC-039J` — the symbol's leverage brackets and the account's setting on a position
    #: venue, the facts a plan's liquidation is estimated from.
    RISK = "risk"
    #: `EPIC-048B` — what only the host knows of the selected bot's Run step
    #: (`GetBotRunFactsQuery`, `run_facts_check.py`).
    RUN = "run"
    #: `EPIC-048B` — the venues a bot may be on, each with its connection state
    #: (`GetVenueChoicesQuery`, `bot_venues.py`).
    VENUES = "venues"
    #: `EPIC-048B` — Export plan…: the plan document to copy, or the file to write
    #: (`plan_export_flow.py`).
    EXPORT = "export"
    #: `EPIC-047E` — Add to VPS: the bot sent to the host and the host's answer (`add_to_vps_flow.py`).
    ADD_TO_VPS = "add_to_vps"
    #: `EPIC-047F` — the selected VPS bot's own log lines, read by `RemoteBotLogFeed`'s own `FencedReads`.
    LOG = "log"


type ReadTrackers = Mapping[ReadKind, ActionOwnershipTracker[ReadKind, str, None]]


class FencedReads(UiThreadRelay):
    """@brief Runs one read per kind at a time; delivers only the newest."""

    #: The kind, the read's label, and its answer.
    answered = Signal(object, str, object)
    #: The kind, the read's label, and the technical text of what went wrong.
    failed = Signal(object, str, str)

    def __init__(self, thread_manager: IThreadManager, trackers: ReadTrackers) -> None:
        super().__init__()
        self._threads = thread_manager
        self._trackers = trackers
        self._dropped = False

    def read(self, kind: ReadKind, label: str, task: Callable[[], object]) -> None:
        if self._dropped:
            logger.debug(
                "Bots screen read %s (%s) refused: the screen has shut down",
                kind.value,
                label,
            )
            return
        action = self._trackers[kind].begin_action(kind, label, None)
        self._threads.submit(self._read_on_pool, kind, action.action_id, label, task)

    def abandon(self, kind: ReadKind) -> None:
        """The read of `kind` in flight, if any, is answered into nothing."""
        self._trackers[kind].invalidate_active()

    def drop_all(self) -> None:
        """Every read in flight is answered into nothing, and every later
        read is refused (shutdown)."""
        if self._dropped:
            return
        self._dropped = True
        for tracker in self._trackers.values():
            tracker.invalidate_active()
        for signal in (self.answered, self.failed):
            with suppress(RuntimeError, TypeError):
                signal.disconnect()

    def _read_on_pool(
        self, kind: ReadKind, action_id: int, label: str, task: Callable[[], object]
    ) -> None:
        try:
            self._report((kind, action_id, label, task(), None))
        except Exception as exc:  # noqa: BLE001 - worker boundary: the failure is shown in words, not lost to a pool thread
            self._report((kind, action_id, label, None, failure_detail(exc)))

    def _deliver(self, payload: object) -> None:
        if not isinstance(payload, tuple):
            raise TypeError(f"a read answers a tuple, not {type(payload).__name__}")
        kind, action_id, label, answer, detail = payload
        tracker = self._trackers[kind]
        if not tracker.is_current_pending(action_id, kind):
            tracker.log_stale_callback("_deliver", action_id, kind)
            return
        if detail is not None:
            tracker.finish_action(action_id, ActionOutcome.FAILED)
            # One line per failed operation (`logging-rule.md` §4): the engine's
            # dispatcher already wrote this failure at ERROR (`BUG-168` counted
            # it twice), so the screen's own record is DEBUG.
            logger.debug(
                "Bots screen read %s (%s) failed: %s", kind.value, label, detail
            )
            self.failed.emit(kind, label, detail)
            return
        tracker.finish_action(action_id, ActionOutcome.SUCCEEDED)
        self.answered.emit(kind, label, answer)


class BotQueries:
    """@brief The screen's bots queries, each a fenced read."""

    def __init__(
        self,
        dispatcher: ICommandDispatcher,
        reads: FencedReads,
        selected: Callable[[], BotSnapshot | None],
    ) -> None:
        self._dispatcher = dispatcher
        self._reads = reads
        self._selected = selected

    def bots(self) -> None:
        self._read(ReadKind.LIST, "", ListBotsQuery())

    def planner(self, bot: BotSnapshot) -> None:
        self._read(
            ReadKind.PLANNER, bot.bot_id, GetPlannerMarketQuery(bot.venue, bot.symbol)
        )

    def fills(self, bot: BotSnapshot | None) -> None:
        if bot is not None:
            self._read(ReadKind.FILLS, bot.bot_id, GetBotFillsQuery(bot.bot_id))

    def exchange(self, bot: BotSnapshot) -> None:
        self._read(ReadKind.EXCHANGE, bot.bot_id, GetExchangeFactsQuery(bot.bot_id))

    def risk(self, bot: BotSnapshot) -> None:
        self._read(ReadKind.RISK, bot.bot_id, GetPlanRiskFactsQuery(bot.bot_id))

    def run_facts(self, bot: BotSnapshot) -> None:
        self._read(
            ReadKind.RUN,
            bot.bot_id,
            GetBotRunFactsQuery(bot.bot_id, bot.venue, bot.symbol),
        )

    def venue_choices(self) -> None:
        self._read(ReadKind.VENUES, "", GetVenueChoicesQuery())

    @property
    def reads(self) -> FencedReads:
        return self._reads

    def plan_document(self, bot_ids: tuple[str, ...], *, all_stopped: bool) -> None:
        """The plan to copy; an id that names no bot answers the `UnknownBotsError` itself."""
        query = ExportBotPlanQuery(bot_ids, all_stopped=all_stopped)
        self._reads.read(ReadKind.EXPORT, "", lambda: self._document(query))

    def add_to_vps(self, bot: BotSnapshot) -> None:
        self._read(ReadKind.ADD_TO_VPS, bot.bot_id, AddBotToVpsCommand(bot.bot_id))

    def plan_file(self, command: ExportBotPlanToFileCommand) -> None:
        self._read(ReadKind.EXPORT, "", command)

    def again(self, kind: ReadKind) -> None:
        """Asks `kind` once more, for the selected bot (Retry on its message bar)."""
        bot = self._selected()
        if kind is ReadKind.LIST:
            self.bots()
        elif kind is ReadKind.PLANNER and bot is not None:
            self.planner(bot)
        elif kind is ReadKind.EXCHANGE and bot is not None:
            self.exchange(bot)
        elif kind is ReadKind.RISK and bot is not None:
            self.risk(bot)
        elif kind is ReadKind.RUN and bot is not None:
            self.run_facts(bot)
        elif kind is ReadKind.VENUES:
            self.venue_choices()
        else:
            self.fills(bot)

    def _document(self, query: ExportBotPlanQuery) -> object:
        try:
            return self._dispatcher.dispatch(ExportBotPlanQuery, query)
        except UnknownBotsError as unknown:
            return unknown

    def _read(self, kind: ReadKind, label: str, query: object) -> None:
        dispatcher = self._dispatcher
        self._reads.read(kind, label, lambda: dispatcher.dispatch(type(query), query))
