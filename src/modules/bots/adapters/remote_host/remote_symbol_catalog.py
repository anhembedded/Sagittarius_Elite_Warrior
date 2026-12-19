"""`EPIC-047J` — `IVenueSymbolCatalog` for the VPS tab: the symbols the host published, and nothing else.

@details The tab opens no connection to Binance (decision record 2026-10-27, D1), so New bot's picker lists what the host
read from the exchange and wrote to `state/venue-symbols.json` (`HostWorld.venue_symbols`). This reads the desktop's picture
of the host: no thread, no link, no exchange. It never falls back: a file the host never wrote, one from a host that has
stopped, a venue the host has not read yet are each a failure in words (`VenueSymbolsNotPublishedError`), never an empty list
and never a read of Binance. `force_refresh`-like asks do not exist on the port: the list is the host's last, whatever its age,
and the age rides with it so the dialog says it.

@par Extension cases
  · a venue-level refresh asked of the host - a method on the port and one host action; nothing here changes.
"""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_world import (
    HostFileState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_host_world import (
    IHostWorld,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_symbol_catalog import (
    IVenueSymbolCatalog,
    VenueSymbolList,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

NOT_PUBLISHED_WORDS = "the host has not published the symbol list"
NOT_LIVE_WORDS = (
    "the host has not written its symbol list for a while: it may have stopped, "
    "so its last list is not offered"
)
NOT_CONNECTED_WORDS = "the host is not connected, so its symbol list is not offered"
VENUE_NOT_READ_WORDS = "the host has not read the symbol list of {venue} yet"


class VenueSymbolsNotPublishedError(LookupError):
    """The host's list is not there to offer; the message says why, in words a person acts on."""


class RemoteSymbolCatalog(IVenueSymbolCatalog):
    def __init__(self, world: IHostWorld) -> None:
        self._world = world

    def list_symbols(self, venue: TradingVenue) -> VenueSymbolList:
        world = self._world.current()
        if not world.connected:
            raise VenueSymbolsNotPublishedError(NOT_CONNECTED_WORDS)
        file = world.symbols_file
        if file.state is HostFileState.STALE:
            raise VenueSymbolsNotPublishedError(NOT_LIVE_WORDS)
        held = world.venue_symbols
        if file.state is not HostFileState.LIVE or held is None:
            raise VenueSymbolsNotPublishedError(NOT_PUBLISHED_WORDS)
        for read in held.venues:
            if read.venue is venue:
                return VenueSymbolList(read.symbols, read.read_at)
        raise VenueSymbolsNotPublishedError(
            VENUE_NOT_READ_WORDS.format(venue=venue.value)
        )
