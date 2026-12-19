"""`EPIC-047J` — port: *which symbols can a bot trade on this venue?*, for New bot's picker.

@details The picker's list used to be `ISymbolCatalog.list_symbols(market)`: by Spot or Futures. A venue is finer
than a market (a testnet lists other symbols than mainnet), and the VPS tab's list is the host's, published per venue
(decision record 2026-12-19, "the VPS tab lists the host's symbols", D1), so New bot asks by venue. Two implementers:
the Bots tab's, over `ISymbolCatalog` (the desktop's own exchange read, unchanged), and the VPS tab's, over what the
host published (`RemoteSymbolCatalog`), which reads no exchange and never falls back to one.

@par Extension cases
  · a symbol's status or contract type beside its name - one more field on `VenueSymbolList`;
  · a venue-level refresh from the tab - a method here, one new host action behind it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)


@dataclass(frozen=True, slots=True)
class VenueSymbolList:
    """A venue's tradeable symbols, upper-cased, de-duplicated and sorted."""

    symbols: tuple[str, ...]
    #: When the host read them, on the host's clock; `None` for a list this computer read itself, which says no age.
    read_at: datetime | None = None


class IVenueSymbolCatalog(ABC):
    @abstractmethod
    def list_symbols(self, venue: TradingVenue) -> VenueSymbolList:
        """Every tradeable symbol of `venue`. It blocks on the exchange read, so a caller runs it off the UI thread.

        @raise Exception The list could not be read or was never published: the picker tells it in words and
        asks again on the next open. An empty list is never the answer for "unknown"."""
