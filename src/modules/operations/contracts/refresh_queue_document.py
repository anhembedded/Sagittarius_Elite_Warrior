"""`EPIC-047L` — the host's refresh queue as one published file (`state/refresh-queue.json`).

@details The refresher's queue lives only in the worker's memory (`FactsRefresher`). At the end of each
step the worker builds an immutable, bounded `RefreshQueueView` from the same `ordered_ready_jobs` function
that picks the next read, and hands it to a `DocumentPublisher` under a lock. The publisher never waits
on the worker and writes atomically, owner-only, with the same `HostFactsHeader` and liveness rule as
`host-reads.json` and `venue-symbols.json`.

All timestamps are wall-clock UTC (converted from monotonic seconds when the view is built). Every
reason string is a fixed phrase from this module; exchange text never enters this document.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.operations.contracts.host_facts_document import (
    HostFactsHeader,
)

REFRESH_QUEUE_FILE_NAME = "refresh-queue.json"
#: Poll cadence for writing changed queue snapshots.
REFRESH_QUEUE_POLL_SECONDS = 2
REFRESH_QUEUE_HEARTBEAT_SECONDS = 30
MAX_QUEUE_JOBS = 50
MAX_QUEUE_BOTS = 100


@dataclass(frozen=True, slots=True)
class RefreshQueueSettings:
    refresh_interval_s: Decimal
    ceiling_pct: Decimal
    fills_every_rounds: int
    refresh_enabled: bool


@dataclass(frozen=True, slots=True)
class RefreshQueueCost:
    kind: str
    weight: int


@dataclass(frozen=True, slots=True)
class RefreshQueueVenue:
    venue: str
    ceiling_weight: int
    spent_weight: int
    held_until: datetime | None
    #: Fixed reason phrase: `hold`, `gate`, `ceiling`, `too_dear`, `unmeasured`, or `""`.
    held_because: str
    expected_costs: tuple[RefreshQueueCost, ...]
    static_due: datetime | None
    account_due: datetime | None


@dataclass(frozen=True, slots=True)
class RefreshQueueJob:
    position: int
    kind: str
    bot_id: str
    venue: str
    #: `asked` or `scheduled`.
    origin: str
    ready_at: datetime | None
    #: Fixed phrase explaining why this job waits; never exchange text.
    waits_because: str


@dataclass(frozen=True, slots=True)
class RefreshQueueBot:
    bot_id: str
    venue: str
    symbol: str
    exposed: bool
    round_remaining: tuple[str, ...]
    next_round_at: datetime | None


@dataclass(frozen=True, slots=True)
class RefreshQueueView:
    settings: RefreshQueueSettings
    venues: tuple[RefreshQueueVenue, ...]
    jobs: tuple[RefreshQueueJob, ...]
    more_jobs: int
    bots: tuple[RefreshQueueBot, ...]
    more_bots: int


@dataclass(frozen=True, slots=True)
class RefreshQueueDocument:
    header: HostFactsHeader
    queue: RefreshQueueView
