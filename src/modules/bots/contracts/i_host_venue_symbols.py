"""`EPIC-047J` — port: the venues' symbol lists the host last read, to be written to its file.

@details The read side of `ILatestVenueSymbols`, as `IHostExchangeReads` is of `ILatestExchangeReads`: `operations`
writes this to `state/venue-symbols.json` and asks the exchange nothing to do it.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_symbols_read import (
    HostVenueSymbols,
)


class IHostVenueSymbols(ABC):
    @abstractmethod
    def read(self) -> HostVenueSymbols:
        """Everything held at this moment. Costs the exchange nothing."""
