"""`EPIC-047J` — the venues' symbol lists as one file: what New bot's picker in the VPS tab lists, read by the host.

@details The VPS tab opens no connection to Binance (decision record 2026-10-27, D1), so the symbols a person may
choose for a new bot come from the host: its venue's static read (`IBotReadRefresh.refresh_static`, once a day, inside
the weight ceiling) takes the whole `exchangeInfo` and the host keeps the tradeable symbols of each enabled venue
(`HostVenueSymbols`). The host writes them to `state/venue-symbols.json`; the bridge reads it. Same header, same atomic
owner-only write and same liveness rule as the host-reads file (`HostReadsDocument`); written when a list changed and
at the heartbeat, so a day-old list is still proven live by a fresh header.

A venue never read has no entry; the tab says "the host has not published the symbol list" and never lists an empty picker.
The list's own age is its entry's `read_at`, shown beside the picker (decision record 2026-12-19, D4).
"""

from __future__ import annotations

from dataclasses import dataclass

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_symbols_read import (
    HostVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.host_facts_document import (
    HostFactsHeader,
)

VENUE_SYMBOLS_FILE_NAME = "venue-symbols.json"
#: Seconds between two looks at what the static read held; a new list reaches the file within this.
VENUE_SYMBOLS_POLL_SECONDS = 5
VENUE_SYMBOLS_HEARTBEAT_SECONDS = 30


@dataclass(frozen=True, slots=True)
class VenueSymbolsDocument:
    header: HostFactsHeader
    venues: HostVenueSymbols
