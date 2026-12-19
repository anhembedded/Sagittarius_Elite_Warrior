"""`EPIC-047J` — `ILatestVenueSymbols` in memory: one slot per venue, under a lock."""

from __future__ import annotations

import threading

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_latest_venue_symbols import (
    ILatestVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_symbols_read import (
    HostVenueSymbols,
    VenueSymbolsRead,
)


class LatestVenueSymbols(ILatestVenueSymbols):
    """Written by the refresher's worker and read by the file writer's, so every access takes the lock."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._held: dict[str, VenueSymbolsRead] = {}

    def record(self, read: VenueSymbolsRead) -> None:
        with self._lock:
            self._held[read.venue.value] = read

    def latest(self) -> HostVenueSymbols:
        with self._lock:
            held = dict(self._held)
        return HostVenueSymbols(tuple(held[key] for key in sorted(held)))
