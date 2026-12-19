"""`BOT-242` - the account read the host's facts share between the bots of one venue.

@details The host reads each bot's exchange facts for the VPS tab, and each read began with the venue's account
(`check_connection`: ping, time, balances) and, on Futures, its open positions, though they are the venue's and
not the bot's. `SharedAccountSnapshot` serves those two reads to the bots of one venue from one reading while it is
younger than `max_age` (`BoundedAgeReading`, the mechanism the bots' own watches share), so five bots of a venue ask
the exchange once.

**Only the host's routine reads.** It stands in front of the facts readers built for the refresh and for nothing else:
Start and Resume read through the venue's own ports and are never served from here (a read that confirms something
never comes from a shared reading). An `EXIT_GUARD` positions read is passed to the inner port untouched, so a guard
never meets a stale answer or the reserve's rules. A connection check that failed is not kept: the next bot asks again.

**What it assumes, and what it still shows.** The host's refresh runs on one worker, so no second bot reads between a failed
check being stored and being dropped. A positions read that came back empty while the check says the account holds positions
(`open_position_count`) is dropped too, since "empty" is also how a venue that could not be reached answers
(`IAccountSnapshot.open_positions`); an empty read the check cannot contradict is kept as any other. A bot's facts are therefore
as old as the reading they took the account from (up to `SHARED_ACCOUNT_MAX_AGE_S` older than their own `read_at`), and an
order or a fill does not drop the reading: the bots' own watches share theirs with `invalidate()`, the tab's figures are not
a confirmation and wait for the next read.
"""

from __future__ import annotations

import threading
from dataclasses import replace

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.risk.bounded_age_reading import (
    BoundedAgeReading,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_monotonic_clock import (
    IMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_connection_status import (
    ExchangeConnectionStatus,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_account_snapshot import (
    IAccountSnapshot,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_trading_ports import (
    IVenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.live_position import (
    LivePosition,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.request_priority import (
    RequestPriority,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.venue_trading_ports import (
    VenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

#: How long one account reading serves the bots of a venue: the host's rounds are spread over its refresh interval,
#: so a bot read within this of another shares its account, and the tab is never more than this older than it was.
SHARED_ACCOUNT_MAX_AGE_S = 30.0


class SharedAccountSnapshot(IAccountSnapshot):
    """@brief `IAccountSnapshot` whose routine reads of one venue are shared while fresh."""

    def __init__(
        self, inner: IAccountSnapshot, monotonic: IMonotonicClock, max_age_s: float
    ) -> None:
        self._inner = inner
        self._connection = BoundedAgeReading[ExchangeConnectionStatus](
            inner.check_connection, monotonic, max_age_s
        )
        self._positions = BoundedAgeReading[tuple[LivePosition, ...]](
            inner.open_positions, monotonic, max_age_s
        )

    def check_connection(self) -> ExchangeConnectionStatus:
        status = self._connection.current()
        if status.failure is not None or not status.reachable:
            self._connection.invalidate()
        return status

    def open_positions(
        self, priority: RequestPriority = RequestPriority.ROUTINE
    ) -> tuple[LivePosition, ...]:
        if priority is not RequestPriority.ROUTINE:
            return self._inner.open_positions(priority)
        positions = self._positions.current()
        count = self.check_connection().open_position_count
        if not positions and count:
            self._positions.invalidate()
        return positions


class SharedAccountPorts(IVenueTradingPorts):
    """@brief A venue's ports with the account snapshot shared, for the facts readers of the host's refresh."""

    def __init__(
        self, inner: IVenueTradingPorts, monotonic: IMonotonicClock, max_age_s: float
    ) -> None:
        self._inner = inner
        self._monotonic = monotonic
        self._max_age_s = max_age_s
        self._lock = threading.Lock()
        self._shared: dict[TradingVenue, VenueTradingPorts] = {}

    def enabled(self) -> tuple[TradingVenue, ...]:
        return self._inner.enabled()

    def get(self, venue: TradingVenue) -> VenueTradingPorts:
        with self._lock:
            held = self._shared.get(venue)
            if held is None:
                ports = self._inner.get(venue)
                held = replace(
                    ports,
                    account_snapshot=SharedAccountSnapshot(
                        ports.account_snapshot, self._monotonic, self._max_age_s
                    ),
                )
                self._shared[venue] = held
            return held

    def primary(self) -> VenueTradingPorts:
        return self._inner.primary()
