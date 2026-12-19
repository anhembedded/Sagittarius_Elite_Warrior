"""bots' read side: the list and one bot (`EPIC-029B`), and the numbers a
bot's panel judges its parameters against and a bot's fills (`EPIC-029F`)."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.adapters.bots_venue_symbol_catalog import (
    BotsVenueSymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.assess_bot import (
    AssessBotQuery,
    AssessBotQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.export_bot_plan import (
    ExportBotPlanQuery,
    ExportBotPlanQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot import (
    GetBotQuery,
    GetBotQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_fills import (
    GetBotFillsQuery,
    GetBotFillsQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_readiness import (
    GetBotReadinessQuery,
    GetBotReadinessQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_run_facts import (
    GetBotRunFactsQuery,
    GetBotRunFactsQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_status_report import (
    GetBotStatusReportQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_bot_stop_coverage import (
    GetBotStopCoverageQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_exchange_facts import (
    GetExchangeFactsQuery,
    GetExchangeFactsQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_plan_risk_facts import (
    GetPlanRiskFactsQuery,
    GetPlanRiskFactsQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_planner_market import (
    GetPlannerMarketQuery,
    GetPlannerMarketQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_stored_candles import (
    GetStoredCandlesQuery,
    GetStoredCandlesQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_choices import (
    GetVenueChoicesQuery,
    GetVenueChoicesQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection import (
    GetVenueConnectionQuery,
    GetVenueConnectionQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.list_bots import (
    ListBotsQuery,
    ListBotsQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.run_backtest import (
    RunBacktestQuery,
    RunBacktestQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.run_grid_backtest import (
    RunGridBacktestQuery,
    RunGridBacktestQueryHandler,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_status_report import (
    GetBotStatusReportQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_stop_coverage import (
    GetBotStopCoverageQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_symbol_catalog import (
    IVenueSymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.market_data.contracts.i_symbol_catalog import (
    ISymbolCatalog,
)
from sagittarius_engine.interfaces.i_container import IContainer


def bind_queries(container: IContainer) -> None:
    container.bind(ListBotsQuery, ListBotsQueryHandler)
    container.bind(GetBotQuery, GetBotQueryHandler)
    container.bind(ExportBotPlanQuery, ExportBotPlanQueryHandler)
    container.bind(GetBotStatusReportQuery, GetBotStatusReportQueryHandler)
    container.bind(GetBotStopCoverageQuery, GetBotStopCoverageQueryHandler)
    container.bind(GetPlannerMarketQuery, GetPlannerMarketQueryHandler)
    container.bind(GetBotFillsQuery, GetBotFillsQueryHandler)
    container.bind(GetBotReadinessQuery, GetBotReadinessQueryHandler)
    container.bind(GetExchangeFactsQuery, GetExchangeFactsQueryHandler)
    container.bind(GetPlanRiskFactsQuery, GetPlanRiskFactsQueryHandler)
    container.bind(GetVenueConnectionQuery, GetVenueConnectionQueryHandler)
    container.bind(GetBotRunFactsQuery, GetBotRunFactsQueryHandler)
    container.bind(GetVenueChoicesQuery, GetVenueChoicesQueryHandler)
    container.bind(AssessBotQuery, AssessBotQueryHandler)
    container.bind(GetStoredCandlesQuery, GetStoredCandlesQueryHandler)
    container.bind(RunGridBacktestQuery, RunGridBacktestQueryHandler)
    container.bind(RunBacktestQuery, RunBacktestQueryHandler)
    # `EPIC-047J`: New bot's symbols by venue, the desktop's own catalog for the Bots tab.
    container.singleton(
        IVenueSymbolCatalog,
        lambda c: BotsVenueSymbolCatalog(c.resolve(ISymbolCatalog)),
    )
