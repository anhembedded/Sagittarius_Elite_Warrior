"""`EPIC-047J` — the symbol catalogs the Bots screen's tests bind: the fake exchange catalog, and New bot's per-venue port over it."""

from __future__ import annotations

from collections.abc import Sequence

from Sagittarius_Elite_Warrior.src.modules.bots.adapters.bots_venue_symbol_catalog import (
    BotsVenueSymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_symbol_catalog import (
    IVenueSymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.market_data.contracts.i_symbol_catalog import (
    ISymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.market_data.contracts.testing.fake_symbol_catalog import (
    FakeSymbolCatalog,
)
from sagittarius_engine.interfaces.i_container import IContainer


def bind_symbol_catalogs(container: IContainer, symbols: Sequence[str]) -> None:
    """The fake catalog of `symbols`, and the Bots tab's per-venue port over it (what the screen resolves)."""
    catalog = FakeSymbolCatalog(list(symbols))
    container.singleton(ISymbolCatalog, catalog)
    container.singleton(IVenueSymbolCatalog, BotsVenueSymbolCatalog(catalog))
