"""`EPIC-047J` — `IVenueSymbolCatalog` for the Bots tab: the desktop's own symbol catalog, asked for the venue's market.

@details The Bots tab keeps listing exactly what it listed when the picker asked `ISymbolCatalog` by market; only the
question's shape changed (a venue, answered through its market)."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_symbol_catalog import (
    IVenueSymbolCatalog,
    VenueSymbolList,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_profile import (
    market_of,
)
from Sagittarius_Elite_Warrior.src.modules.market_data.contracts.i_symbol_catalog import (
    ISymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)


class BotsVenueSymbolCatalog(IVenueSymbolCatalog):
    def __init__(self, catalog: ISymbolCatalog) -> None:
        self._catalog = catalog

    def list_symbols(self, venue: TradingVenue) -> VenueSymbolList:
        return VenueSymbolList(self._catalog.list_symbols(market_of(venue)))
