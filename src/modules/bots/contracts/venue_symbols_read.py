"""`EPIC-047J` — the symbols each venue lists as tradeable, as the host last read them, for the VPS tab's New bot.

@details The VPS tab opens no connection to Binance (decision record 2026-10-27, D1), so New bot's picker lists what
the host read: one `exchangeInfo` answer per enabled venue, taken once a day by the venue's static read and published
in `state/venue-symbols.json` (decision record 2026-12-19, "the VPS tab lists the host's symbols", D1). The list is
keyed by venue and not by market: a testnet lists other symbols than mainnet.

A venue never read has no entry, and the tab says "the host has not published the symbol list", never an empty picker.
"Tradeable" is the one rule of `tradeable_listing.py`, shared with the Bots tab's own list.

@par Extension cases
  · a symbol's status or contract type in the picker - one more field on an entry here, one more key in the writer;
  · a venue-level refresh from the tab - one more `HostControlAction`, no change here.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)


@dataclass(frozen=True, slots=True)
class VenueSymbolsRead:
    """The tradeable symbols of one venue, upper-cased, de-duplicated and sorted, and when the host read them."""

    venue: TradingVenue
    read_at: datetime
    symbols: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.read_at.tzinfo is None:
            raise ValueError("an exchange read needs a timezone-aware instant")


@dataclass(frozen=True, slots=True)
class HostVenueSymbols:
    """What the host holds of every venue's symbols at one moment, ordered by venue."""

    venues: tuple[VenueSymbolsRead, ...] = ()
