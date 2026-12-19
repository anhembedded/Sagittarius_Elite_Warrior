"""`BUG-281` — the Connect step's answer when the host has not read the bot yet, as a value.

@details The VPS tab reads no exchange, so for it "the account could not be read" has a second cause that the
`ConnectFailure` vocabulary (`ConnectionFailureKind`, which names what an *exchange* did) must not carry: the host
has not published the bot's facts, planner inputs or symbol rules, because its schedule reaches only bots with
exposure and nobody asked. It is its own type, so no table of exchange failures grows a member the exchange never
produces, and the screen can word it with the action that fixes it.

`host_said` is the host's own sentence in answer to the tab's `refresh-facts` ("queued", "already fresh", "off",
"unknown bot"); empty when the host was not asked (the link is down).
"""

from __future__ import annotations

from dataclasses import dataclass

from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.account_source import (
    AccountSource,
)


@dataclass(frozen=True, slots=True)
class HostNotRead:
    source: AccountSource
    host_said: str = ""
