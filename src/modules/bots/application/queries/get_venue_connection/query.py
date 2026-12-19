"""`EPIC-034D` — "can this bot's venue be connected to, for this symbol"."""

from __future__ import annotations

from dataclasses import dataclass

from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)


@dataclass(frozen=True, slots=True)
class GetVenueConnectionQuery:
    """The venue and symbol a bot is connecting to."""

    venue: TradingVenue
    symbol: str
    #: `BOT-245`: the person asked the host to read now (the VPS tab's Refresh from host): the tab reads no
    #: exchange, so the remote backend asks the host through its `refresh-facts`, whatever the host has published.
    #: This computer's own backend reads the exchange at every read and does not look at it.
    ask_host_to_read: bool = False
