"""`EPIC-047J` — port: the symbol list of each venue the host last read.

@details The twin of `ILatestExchangeReads` for the venue-wide read: a memory of reads that happened, written only by
a static read that succeeded, so a failed one leaves the last good list and its `read_at` in place. Asking it costs the
exchange nothing.

@par Extension cases
  · an age limit on what is carried - one filter in `latest()`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_symbols_read import (
    HostVenueSymbols,
    VenueSymbolsRead,
)


class ILatestVenueSymbols(ABC):
    @abstractmethod
    def record(self, read: VenueSymbolsRead) -> None:
        """Replace the venue's list. Never raises."""

    @abstractmethod
    def latest(self) -> HostVenueSymbols:
        """Every venue's list held, ordered by venue."""
