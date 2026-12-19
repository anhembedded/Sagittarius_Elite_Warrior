"""`EPIC-047J` — `IHostVenueSymbols` over the memory the static read writes."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_host_venue_symbols import (
    IHostVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_latest_venue_symbols import (
    ILatestVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_symbols_read import (
    HostVenueSymbols,
)


class HeldHostVenueSymbols(IHostVenueSymbols):
    def __init__(self, latest: ILatestVenueSymbols) -> None:
        self._latest = latest

    def read(self) -> HostVenueSymbols:
        return self._latest.latest()
