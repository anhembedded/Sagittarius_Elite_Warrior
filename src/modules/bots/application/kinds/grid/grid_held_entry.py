"""`EPIC-049D` — a Grid's held entry order: the collaborators and the host of the keeper.

The Grid waits for its range and trigger on the sampled gate (`GridRangeEntry`). Where its kind
declares an entry order it can hold (`IHeldEntrySource`), this arms it when the bot starts to wait,
keeps the sampled gate off while the order owns the entry (decision D8, H1), reads the order on the
price watch's beat and when the stream mentions it, and tells the owner what happened. With the
default source it does nothing at all: no keeper is built, no order is read or sent.

**Delivered dark** (`EPIC-049D`): no production source returns an intent, so a running bot is
unchanged. The Grid's opt-in is `EPIC-049E`'s last pull request.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.grid_housekeeping import (
    GridHousekeeping,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.grid_run_context import (
    GridRunContext,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.start.grid_start_sequence import (
    GridStartSequence,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.start.opening_fills_booking import (
    OpeningFillsBooking,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.gateway_held_entry_exchange import (
    GatewayHeldEntryExchange,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_arming import (
    ArmFacts,
    judge_arm,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_keeper import (
    HeldEntryKeeper,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.venue.symbol_status_gate import (
    SymbolStatusGate,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.events.bot_held_entry_event import (
    BotHeldEntryEvent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_fresh_price_reader import (
    FreshPriceUnavailableError,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_host import (
    HeldEntryNotice,
    IHeldEntryHost,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_lifecycle_fsm_matrix import (
    BotLifecycleEvent,
    BotLifecycleState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.range_position import (
    RangePosition,
    range_position,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.client_order_id import (
    generate_client_order_id,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_rate_limited_error import (
    ExchangeRateLimitedError,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.owner_budget_registration import (
    BUDGET_QUOTE_ASSET,
)

logger = logging.getLogger("App.Bots.HeldEntry")

#: What of the executed quantity must be booked before a ladder is laid over it (a Spot buy's
#: fee in base is at most 0.1 %).
_BOOKED_AT_LEAST = Decimal("0.99")
#: The most often the order history is asked for a fill the run has not counted.
_BOOK_EVERY_SECONDS = 5.0


class GridHeldEntryHost(IHeldEntryHost):
    """The Grid's side of the keeper: its clock, its ids, its saved runtime, its events."""

    def __init__(
        self,
        context: GridRunContext,
        status: SymbolStatusGate,
        housekeeping: GridHousekeeping,
    ) -> None:
        self._context = context
        self._status = status
        self._housekeeping = housekeeping

    def now(self) -> datetime:
        return self._context.state.now()

    def new_client_order_id(self) -> str:
        return str(generate_client_order_id(self._context.state.bot_id))

    def replacement_allowed(self) -> bool:
        """Decision D10: the price is still on the worse side (fresh book), the symbol trades and
        the budget registers. Anything that cannot be read says no, never yes."""
        context = self._context
        intent_price = context.state.runtime.held_entry
        if intent_price is None:
            return False
        try:
            price = context.reference_price.fresh()
        except (FreshPriceUnavailableError, ExchangeRateLimitedError):
            return False
        if price <= intent_price.price or not self._status.read().trades:
            return False
        try:
            return self._housekeeping.register().registered
        except ExchangeRateLimitedError:
            return False

    def load_record(self) -> HeldEntryRecord | None:
        return self._context.state.runtime.held_entry

    def save_record(self, record: HeldEntryRecord | None) -> bool:
        state = self._context.state
        if record is not None:
            # Every id of the episode is the bot's own order: a fill of one is booked into the
            # run by trade id, as an opening slice's is (`OffLadderOrders.add_opening`).
            for client_id in record.episode_ids:
                self._context.off_ladder.add_opening(client_id)
        state.update(replace(state.runtime, held_entry=record))
        return state.storage_failure is None

    def tell(self, notice: HeldEntryNotice) -> None:
        context = self._context
        logger.info(
            "Bot %s: held entry, %s %s [held-entry-notice]",
            context.state.bot_id,
            notice.kind.value,
            notice.detail,
        )
        context.events.publish(
            BotHeldEntryEvent(context.state.bot_id, notice.kind.value, notice.detail)
        )


class GridHeldEntry:
    """Arms, keeps and checks one Grid's held entry order; inert unless its kind declares one."""

    def __init__(
        self,
        context: GridRunContext,
        status: SymbolStatusGate,
        start: GridStartSequence,
    ) -> None:
        self._context = context
        self._status = status
        self._start = start
        self._housekeeping = GridHousekeeping(context)
        self._keeper: HeldEntryKeeper | None = None
        self._opening_fills = OpeningFillsBooking(context)
        self._on_ladder_laid: Callable[[], None] = lambda: None
        self._booked_at: float | None = None

    @property
    def blocks_the_sampled_gate(self) -> bool:
        """H1: a record that owns the entry keeps the sampled gate off. A bot stored without one
        is a sampled bot and never blocked (decision D15)."""
        return self._context.state.runtime.held_entry is not None and (
            self._keeper_built().blocks_the_sampled_gate
        )

    def arm(self, price: Decimal) -> None:
        """The bot has just started to wait (`PRICE_OUTSIDE_RANGE`): hold its entry as an order
        when its kind declares one and the facts allow it; else the sampled gate stands."""
        context = self._context
        intent = context.held_entry_source.intent_at(price)
        if (
            intent is None
            or context.state.state is not BotLifecycleState.AWAITING_RANGE
        ):
            return
        facts = self._facts()
        if facts is None:
            return
        judged = judge_arm(intent, facts)
        if not judged.arm:
            logger.info(
                "Bot %s: no entry order is held, the sampled gate waits: %s [held-entry-not-armed]",
                context.state.bot_id,
                judged.reason,
            )
            return
        self._keeper_built().arm(intent)

    def on_beat(self) -> None:
        """The price watch's beat (5 s): the keeper reads the order when it is due."""
        if self._context.state.runtime.held_entry is not None:
            self._keeper_built().on_beat()
            self._settle_at_the_book_price()

    def on_order_mentioned(self, client_order_id: str) -> None:
        """The user stream mentioned one of the bot's orders: if it is the entry's, ask the exchange
        (the stream prompts, the status read decides, decision D9)."""
        record = self._context.state.runtime.held_entry
        if record is not None and client_order_id in record.episode_ids:
            self._keeper_built().on_prompt()
            self._settle_at_the_book_price()

    @property
    def holds_a_settled_fill(self) -> bool:
        """The held order is over and the bot holds what it bought: it filled whole, or it ended
        with a quantity executed. Only then may a ladder be laid over the holding (decision D19:
        none while the order may still fill)."""
        record = self._context.state.runtime.held_entry
        if record is None:
            return False
        return record.state is HeldEntryState.FILLED or (
            record.state is HeldEntryState.ENDED and record.executed > 0
        )

    def settle(self, price: Decimal) -> bool:
        """A price arrived for a bot that holds a settled fill: the bot is left alone below or above
        its range (decision D18) and, once the price is inside it, lays its ladder over the
        holding, with no second market opening (O1b = A, D11). Answers whether the held entry
        owns this price, so the sampled gate must not look at it."""
        context = self._context
        state = context.state
        if (
            not self.holds_a_settled_fill
            or state.state is not BotLifecycleState.AWAITING_RANGE
        ):
            return False
        params = context.params
        if (
            range_position(price, params.lower, params.upper)
            is not RangePosition.INSIDE
        ):
            return True
        if not self._status.read().trades:
            return True
        record = state.runtime.held_entry
        if record is None or not self._fill_is_booked(record):
            return True
        self._keeper_built().release()
        state.transition(BotLifecycleEvent.ENTRY_FILLED)
        logger.info(
            "Bot %s: the held entry filled and the price %s is inside the range; laying the "
            "ladder over %s %s [held-entry-ladder]",
            state.bot_id,
            price,
            state.runtime.inventory,
            context.base_asset,
        )
        self._start.run_held_opening(price)
        if state.bot.state is BotLifecycleState.RUNNING:
            self._on_ladder_laid()
        return True

    def after_the_ladder_is_laid(self, act: Callable[[], None]) -> None:
        """What to do once a ladder was laid over a held fill: the price reaction skips the
        range-exit close's first beat, as it does for an entry the sampled gate made."""
        self._on_ladder_laid = act

    def _fill_is_booked(self, record: HeldEntryRecord) -> bool:
        """The exchange says the order filled, but the run has to have counted it before a ladder
        is sized to the holding: a ladder laid over an unbooked fill would be sized to the whole
        capital again. The stream may already have reported it; else the history is asked, at most
        once per `_BOOK_EVERY_SECONDS` (a busy price feed must not become a burst of reads). A Spot
        buy pays its fee in base (at most 0.1 %), so what was booked is judged against 99 % of the
        executed quantity, and a holding of zero never passes (a held entry is a long Spot or
        position entry, whose inventory is positive)."""
        if self._counted(record):
            return True
        now = self._context.monotonic.seconds()
        if self._booked_at is None or now - self._booked_at >= _BOOK_EVERY_SECONDS:
            self._booked_at = now
            self._opening_fills.book()
            if self._counted(record):
                return True
            logger.info(
                "Bot %s: the held entry filled %s but the run has booked %s; the ladder waits "
                "for the fill [opening-fills]",
                self._context.state.bot_id,
                record.executed,
                self._context.state.runtime.inventory,
            )
        return False

    def _counted(self, record: HeldEntryRecord) -> bool:
        booked = self._context.state.runtime.inventory
        return booked > 0 and booked >= record.executed * _BOOKED_AT_LEAST

    def _settle_at_the_book_price(self) -> None:
        """After the keeper acted: if it just learned the fill, use the book price now."""
        if not self.holds_a_settled_fill:
            return
        try:
            self.settle(self._context.reference_price.fresh())
        except (FreshPriceUnavailableError, ExchangeRateLimitedError):
            return

    def _facts(self) -> ArmFacts | None:
        context = self._context
        try:
            price = context.reference_price.fresh()
            registers = self._housekeeping.register().registered
        except (FreshPriceUnavailableError, ExchangeRateLimitedError):
            return None
        return ArmFacts(
            price=price,
            price_band=context.terms.price_band,
            free_quote=context.gateway.account_reads.free_holding(BUDGET_QUOTE_ASSET),
            trading_on=self._status.read().trades,
            budget_registers=registers,
        )

    def _keeper_built(self) -> HeldEntryKeeper:
        if self._keeper is None:
            self._keeper = HeldEntryKeeper(
                GatewayHeldEntryExchange(self._context.gateway),
                GridHeldEntryHost(self._context, self._status, self._housekeeping),
            )
            record = self._context.state.runtime.held_entry
            if record is not None:
                # A restored record needs the order it was sent from to resend or replace it.
                intent = self._context.held_entry_source.intent_at(record.price)
                if intent is not None:
                    self._keeper.attach(intent)
        return self._keeper
