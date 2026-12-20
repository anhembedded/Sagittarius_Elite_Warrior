"""`EPIC-029E` — what every step of a running Grid works with.

One bundle per running bot, built by the executor factory: the bot's record
and its one writer (`BotRunState`), its way to trading (`BotOrderGateway` and
the venue's session), and the numbers its orders are held to.

The numbers are read **on first use, on the worker** (`LazyExchangeTerms`):
reading a symbol's filters can reach the network, and an executor is built at
start-up for every restored bot, where D12 allows no network and no order.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.core.contracts.i_event_publisher import (
    IEventPublisher,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.grid_reference_price import (
    GridReferencePrice,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.off_ladder_orders import (
    OffLadderOrders,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.watch.grid_price_age import (
    GridPriceAge,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.lifecycle.bot_run_state import (
    BotRunState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.lifecycle.halt_recovery_director import (
    NO_HALT_RECOVERY,
    HaltRecoveryDirector,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.orders.applied_fills import (
    AppliedFills,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.orders.bot_order_gateway import (
    BotOrderGateway,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.venue.settings_check import (
    SettingsCheck,
    no_settings_to_check,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_entry_readiness import (
    IEntryReadiness,
    NoEntryReadiness,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_source import (
    IHeldEntrySource,
    NoHeldEntrySource,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_monotonic_clock import (
    IMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_user_stream_status import (
    IUserStreamStatus,
    NoUserStreamStatus,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_profile import (
    SPOT_LIMITS,
    ExposureLimits,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_kind_inputs import (
    ExchangeTerms,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_params import (
    GridParams,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_plan import LevelSizing
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.level_sizing_rule import (
    level_sizing_for,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_trading_session import (
    ITradingSession,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.owner_budget import (
    OwnerBudget,
    OwnerBudgetCaps,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.owner_budget_registration import (
    BUDGET_QUOTE_ASSET,
)


class LazyExchangeTerms:
    """The terms, read once when first asked for, and again on `refresh`."""

    def __init__(
        self,
        read: Callable[[], ExchangeTerms],
        read_fresh: Callable[[], ExchangeTerms],
    ) -> None:
        """@param read The terms as the venue's cached catalog has them.
        @param read_fresh The terms asked of the exchange again (`EPIC-035U`)."""
        self._read = read
        self._read_fresh = read_fresh
        self._terms: ExchangeTerms | None = None

    def get(self) -> ExchangeTerms:
        if self._terms is None:
            self._terms = self._read()
        return self._terms

    def refresh(self) -> None:
        """Ask the exchange for the terms again, replacing the kept ones
        (`EPIC-035E`: the symbol's status is read at each Start and Resume, not
        once per run; `EPIC-035U`: not from the venue's day-old catalog)."""
        self._terms = self._read_fresh()


@dataclass(frozen=True, slots=True)
class GridRunContext:
    """One running Grid's collaborators."""

    state: BotRunState
    gateway: BotOrderGateway
    session: ITradingSession
    params: GridParams
    terms_source: LazyExchangeTerms
    caps: OwnerBudgetCaps
    #: How long the bot has gone without hearing its price (`EPIC-035A`).
    price_age: GridPriceAge
    #: The price the bot acts on, with the moment it was heard (`EPIC-035J`).
    reference_price: GridReferencePrice
    #: The clock a bot's own intervals are measured on (`EPIC-035F`).
    monotonic: IMonotonicClock
    #: Where the bot announces what the rest of the app may want to hear, such as
    #: its price leaving the range (`EPIC-035L`).
    events: IEventPublisher
    #: The price of one unit of an asset in the quote asset, for a fee paid in a
    #: third asset such as BNB (`EPIC-035M`).
    #: @raise FreshPriceUnavailableError The venue has no such market or no answer.
    asset_price: Callable[[str], Decimal]
    #: The owner budget this bot registers with trading (`EPIC-039H`): Spot's is the capital
    #: in BUY quote and inventory, a position venue's is judged in notional and margin.
    budget: Callable[[], OwnerBudget]
    #: The run's orders no level holds whose fills still count.
    off_ladder: OffLadderOrders = field(default_factory=OffLadderOrders)
    #: Set by `GridExecutor.stop` from the caller's thread the moment a Stop is
    #: asked, read between a start's orders (`EPIC-035V`): a Stop queued behind a
    #: Start need not wait for every order the Start would still lay. Cleared when
    #: the queued Stop runs.
    stop_requested: threading.Event = field(default_factory=threading.Event)
    #: The fills the run has counted, so a repeat is counted once (`EPIC-035P`).
    applied_fills: AppliedFills = field(default_factory=AppliedFills)
    #: Whether the venue still holds the settings the bot asked for (`EPIC-039E`): the
    #: gate's read-only `verify` for the bot's request. Spot has none to hold.
    settings_check: SettingsCheck = no_settings_to_check
    #: What the bot's venue allows and holds (`EPIC-039H`): the ladder is sized by its
    #: exposure kind, so every place that plans one agrees with the plan judge.
    limits: ExposureLimits = SPOT_LIMITS
    #: Which halts this bot recovers from by itself, resolved from its layers (`EPIC-042C`). The
    #: default recovers nothing, so a halt is a plain `halt`.
    halts: HaltRecoveryDirector = NO_HALT_RECOVERY
    #: Whether the venue's user-data stream is connected: what `user_stream_down` recovers on.
    streams: IUserStreamStatus = field(default_factory=NoUserStreamStatus)
    #: What a Grid waiting for its range asks at the price that enters it (`EPIC-044`): the
    #: readiness of the plan, in the words of the Bots screen.
    entry_readiness: IEntryReadiness = field(default_factory=NoEntryReadiness)
    #: The entry order this bot would hold on the exchange while it waits (`EPIC-049D`): none by
    #: default, so a bot is a sampled bot until its kind opts in.
    held_entry_source: IHeldEntrySource = field(default_factory=NoHeldEntrySource)

    @property
    def terms(self) -> ExchangeTerms:
        return self.terms_source.get()

    @property
    def level_sizing(self) -> LevelSizing:
        """How this bot's ladder is sized: by its venue's exposure kind."""
        return level_sizing_for(self.limits.exposure_kind)

    @property
    def base_asset(self) -> str:
        """The asset the bot buys and sells: its symbol less the quote."""
        return self.state.bot.definition.symbol.removesuffix(BUDGET_QUOTE_ASSET)

    @property
    def cap(self) -> Decimal:
        """The per-order notional cap every market slice stays under (D21)."""
        return self.terms.max_notional_per_order
