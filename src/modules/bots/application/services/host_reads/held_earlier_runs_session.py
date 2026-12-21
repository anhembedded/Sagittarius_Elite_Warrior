"""`EPIC-047` (`E5b-2`) - a Spot bot's earlier-runs history, held for five minutes on the host's
refresh facts reader so routine refreshes do not spend ~80 weight every round.

@details Mirrors `HeldOrderEntryTerms` (`BOT-244`) over the same `BoundedAgeReading` mechanism:
only `earlier_runs_inventory` is held, keyed by `(request.tag, request.symbol, request.since)` per
venue (`request.until` advances every refresh round as `clock.now()`, so it is never part of the
cache key; each refresh after `max_age_s` always passes the latest `request`).
Every other `ITradingSession` method passes straight through. `Start`, `Resume`, and the Bots
tab use the container's own unheld ports and always read fresh.

An answer carrying `unavailable` or raising an exception is never kept: the next round asks again.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, replace
from datetime import datetime

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.risk.bounded_age_reading import (
    BoundedAgeReading,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_monotonic_clock import (
    IMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.earlier_runs_inventory import (
    EarlierRunsInventory,
    EarlierRunsRequest,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.emergency_stop_result import (
    EmergencyStopResult,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_trading_session import (
    ITradingSession,
    TradingSessionSnapshot,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_trading_ports import (
    IVenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.owner_budget_registration import (
    OwnerBudgetRegistration,
    OwnerBudgetRegistrationResult,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.owner_position_claim import (
    OwnerPositionClaim,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.session_opener import (
    SessionOpener,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.session_ready_result import (
    SessionReadyResult,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.venue_trading_ports import (
    VenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

#: Five minutes: cuts Spot earlier-runs weight (~80/86 per round) while keeping the VPS Checks
#: panel reasonably current. Start and Resume always read fresh from unheld ports.
HELD_EARLIER_RUNS_MAX_AGE_S = 5 * 60.0

type _CacheKey = tuple[str, str, datetime]


class _NotKeptEarlierRunsError(Exception):
    """Carries an `unavailable` answer out of `BoundedAgeReading` so it is never cached."""

    def __init__(self, answer: EarlierRunsInventory) -> None:
        super().__init__("earlier-runs answer that is not kept")
        self.answer = answer


@dataclass(slots=True)
class _Slot:
    """Pairs one bounded reading with the newest request so post-TTL refreshes never reuse a
    stale `request.until` captured by a closure."""

    reading: BoundedAgeReading[EarlierRunsInventory]
    latest: EarlierRunsRequest


class HeldEarlierRunsSession(ITradingSession):
    """@brief `ITradingSession` holding `earlier_runs_inventory` per `(tag, symbol, since)` for the
    host's routine facts reader; every other method delegates untouched."""

    def __init__(
        self, inner: ITradingSession, monotonic: IMonotonicClock, max_age_s: float
    ) -> None:
        self._inner = inner
        self._monotonic = monotonic
        self._max_age_s = max_age_s
        self._lock = threading.Lock()
        self._held: dict[_CacheKey, _Slot] = {}

    def earlier_runs_inventory(
        self, request: EarlierRunsRequest
    ) -> EarlierRunsInventory:
        key: _CacheKey = (request.tag, request.symbol, request.since)
        with self._lock:
            slot = self._held.get(key)
            if slot is None:
                reading = BoundedAgeReading[EarlierRunsInventory](
                    lambda: self._ask(key),
                    self._monotonic,
                    self._max_age_s,
                )
                slot = _Slot(reading, request)
                self._held[key] = slot
            else:
                slot.latest = request
        try:
            return slot.reading.current()
        except _NotKeptEarlierRunsError as not_kept:
            return not_kept.answer

    def _ask(self, key: _CacheKey) -> EarlierRunsInventory:
        with self._lock:
            request = self._held[key].latest
        answer = self._inner.earlier_runs_inventory(request)
        if answer.unavailable:
            raise _NotKeptEarlierRunsError(answer)
        return answer

    def snapshot(self) -> TradingSessionSnapshot:
        return self._inner.snapshot()

    def ensure_ready(
        self,
        opened_for: SessionOpener = None,
        claims: tuple[OwnerPositionClaim, ...] = (),
    ) -> SessionReadyResult:
        return self._inner.ensure_ready(opened_for=opened_for, claims=claims)

    def claim_symbol(self, symbol: str, owner_id: str) -> bool:
        return self._inner.claim_symbol(symbol, owner_id)

    def lease_holder(self, symbol: str) -> str | None:
        return self._inner.lease_holder(symbol)

    def release_symbol(self, symbol: str, owner_id: str) -> None:
        self._inner.release_symbol(symbol, owner_id)

    def register_owner_budget(
        self, registration: OwnerBudgetRegistration
    ) -> OwnerBudgetRegistrationResult:
        return self._inner.register_owner_budget(registration)

    def owner_position_agrees_with_the_stream(self, owner_id: str, tag: str) -> bool:
        return self._inner.owner_position_agrees_with_the_stream(owner_id, tag)

    def clear_owner_budget(self, owner_id: str) -> None:
        self._inner.clear_owner_budget(owner_id)

    def emergency_stop(self) -> EmergencyStopResult:
        return self._inner.emergency_stop()


class HeldEarlierRunsPorts(IVenueTradingPorts):
    """@brief Venue ports wrapping `trading_session` with `HeldEarlierRunsSession` for the host's
    routine facts reader only."""

    def __init__(
        self, inner: IVenueTradingPorts, monotonic: IMonotonicClock, max_age_s: float
    ) -> None:
        self._inner = inner
        self._monotonic = monotonic
        self._max_age_s = max_age_s
        self._lock = threading.Lock()
        self._held: dict[TradingVenue, VenueTradingPorts] = {}

    def enabled(self) -> tuple[TradingVenue, ...]:
        return self._inner.enabled()

    def get(self, venue: TradingVenue) -> VenueTradingPorts:
        with self._lock:
            held = self._held.get(venue)
            if held is None:
                ports = self._inner.get(venue)
                held = replace(
                    ports,
                    trading_session=HeldEarlierRunsSession(
                        ports.trading_session, self._monotonic, self._max_age_s
                    ),
                )
                self._held[venue] = held
            return held

    def primary(self) -> VenueTradingPorts:
        return self._inner.primary()
