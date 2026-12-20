"""`EPIC-047M` — read-only picture of the host's refresh queue carried inside `HostWorld`.

@details Mirrors `operations.contracts.refresh_queue_document.RefreshQueueView` inside `bots/contracts/`
so the VPS tab UI never imports `operations` directly. Every field is immutable and carries only fixed
reason phrases and UTC timestamps published by the host.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class HostQueueVenue:
    venue: str
    ceiling_weight: int
    spent_weight: int
    held_until: datetime | None
    held_because: str
    static_due: datetime | None
    account_due: datetime | None


@dataclass(frozen=True, slots=True)
class HostQueueJob:
    position: int
    kind: str
    bot_id: str
    venue: str
    origin: str
    ready_at: datetime | None
    waits_because: str


@dataclass(frozen=True, slots=True)
class HostQueueBot:
    bot_id: str
    venue: str
    symbol: str
    exposed: bool
    round_remaining: tuple[str, ...]
    next_round_at: datetime | None


@dataclass(frozen=True, slots=True)
class HostRefreshQueue:
    venues: tuple[HostQueueVenue, ...] = ()
    jobs: tuple[HostQueueJob, ...] = ()
    more_jobs: int = 0
    bots: tuple[HostQueueBot, ...] = ()
    more_bots: int = 0
