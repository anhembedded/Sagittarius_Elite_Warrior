"""`EPIC-047B` — what the host publishes of its own memory: the reads it remembers and the facts built from them."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.core.contracts.i_command_dispatcher import (
    ICommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.held_host_exchange_reads import (
    HeldHostExchangeReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.held_host_venue_symbols import (
    HeldHostVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.latest_exchange_reads import (
    LatestExchangeReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.latest_venue_reads import (
    LatestVenueReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.latest_venue_symbols import (
    LatestVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.trading_host_held_facts import (
    TradingHostHeldFacts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    GetPlannerMarketQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.exchange_bot_read_refresh import (
    ExchangeBotReadRefresh,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.held_earlier_runs_session import (
    HELD_EARLIER_RUNS_MAX_AGE_S,
    HeldEarlierRunsPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.held_order_entry_terms import (
    HELD_TERMS_MAX_AGE_S,
    HeldTermsPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.shared_account_snapshot import (
    SHARED_ACCOUNT_MAX_AGE_S,
    SharedAccountPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.shared_planner_reads import (
    SharedPlannerReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.venue.exchange_facts_reader import (
    ExchangeFactsReader,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.venue.futures_facts_reader import (
    FuturesFactsReader,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.venue.venue_facts_by_profile import (
    VenueFactsByProfile,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_clock import IBotClock
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_read_refresh import (
    IBotReadRefresh,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_store import IBotStore
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_host_exchange_reads import (
    IHostExchangeReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_host_held_facts import (
    IHostHeldFacts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_host_venue_symbols import (
    IHostVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_latest_exchange_reads import (
    ILatestExchangeReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_latest_venue_reads import (
    ILatestVenueReads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_latest_venue_symbols import (
    ILatestVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_monotonic_clock import (
    IMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_profiles import (
    IVenueProfiles,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_profile import (
    ExposureKind,
)
from Sagittarius_Elite_Warrior.src.modules.market_data.contracts.i_market_data_sources import (
    IMarketDataSources,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_contexts import (
    IVenueContexts,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_key_states import (
    IVenueKeyStates,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_trading_ports import (
    IVenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.owner_budget import (
    OwnerBudgetCaps,
)
from sagittarius_engine.interfaces.i_container import IContainer


def bind_host_facts(container: IContainer) -> None:
    """The reads `IVenueFacts` takes are remembered in `ILatestVenueReads` (the binding of
    `IVenueFacts` wraps its reader in `RecordedVenueFacts`); `IHostHeldFacts` is what the
    operations module writes to its file."""
    container.singleton(ILatestVenueReads, LatestVenueReads())
    container.singleton(IHostHeldFacts, _build_host_held_facts)
    # `EPIC-047H`: what the host reads again for the VPS tab, and the port that reads it.
    container.singleton(ILatestExchangeReads, LatestExchangeReads())
    container.singleton(
        IHostExchangeReads,
        lambda c: HeldHostExchangeReads(c.resolve(ILatestExchangeReads)),
    )
    # `EPIC-047J`: the symbols each venue lists, read by the venue's static read, and the port that reads them.
    container.singleton(ILatestVenueSymbols, LatestVenueSymbols())
    container.singleton(
        IHostVenueSymbols,
        lambda c: HeldHostVenueSymbols(c.resolve(ILatestVenueSymbols)),
    )
    container.singleton(IBotReadRefresh, _build_bot_read_refresh)


def _build_host_held_facts(container: IContainer) -> IHostHeldFacts:
    return TradingHostHeldFacts(
        container.resolve(IVenueTradingPorts),
        container.resolve(IVenueContexts),
        container.resolve(IVenueKeyStates),
        container.resolve(IBotStore),
        container.resolve(OwnerBudgetCaps),
        container.resolve(ILatestVenueReads),
    )


def _build_host_facts(
    container: IContainer, ports: IVenueTradingPorts
) -> VenueFactsByProfile:
    """`BOT-242`: the facts readers of the host's refresh, over ports that share a venue's account while it is fresh.
    The readers of Start and Resume are the container's own and read through the venue's ports unshared."""
    clock = container.resolve(IBotClock)
    return VenueFactsByProfile(
        container.resolve(IVenueProfiles),
        {
            ExposureKind.INVENTORY: ExchangeFactsReader(ports, clock),
            ExposureKind.POSITION: FuturesFactsReader(ports, clock),
        },
    )


def _build_bot_read_refresh(container: IContainer) -> IBotReadRefresh:
    """The refresh reads beneath `RecordedVenueFacts` and records only a read that happened. Its facts and its planner read
    through ports of its own: the account shared between a venue's bots (`BOT-242`), Spot earlier-runs held for five
    minutes on the facts reader (`E5b-2`), and a symbol's terms held for a day on the planner (`BOT-244`)."""
    monotonic = container.resolve(IMonotonicClock)
    shared = SharedAccountPorts(
        container.resolve(IVenueTradingPorts), monotonic, SHARED_ACCOUNT_MAX_AGE_S
    )
    facts_ports = HeldEarlierRunsPorts(shared, monotonic, HELD_EARLIER_RUNS_MAX_AGE_S)
    held = HeldTermsPorts(shared, monotonic, HELD_TERMS_MAX_AGE_S)
    planner = GetPlannerMarketQueryHandler(
        held,
        container.resolve(OwnerBudgetCaps),
        container.resolve(IMarketDataSources),
        container.resolve(IBotClock),
    )
    return ExchangeBotReadRefresh(
        container.resolve(IBotStore),
        _build_host_facts(container, facts_ports),
        container.resolve(ICommandDispatcher),
        container.resolve(IVenueContexts),
        container.resolve(IBotClock),
        container.resolve(ILatestVenueReads),
        container.resolve(ILatestExchangeReads),
        container.resolve(IMarketDataSources),
        container.resolve(ILatestVenueSymbols),
        SharedPlannerReads(planner, monotonic, container.resolve(IBotClock)),
    )
