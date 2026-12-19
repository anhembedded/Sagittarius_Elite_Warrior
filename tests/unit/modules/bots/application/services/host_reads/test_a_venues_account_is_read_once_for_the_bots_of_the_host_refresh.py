"""`BOT-242` - the account the host's facts read is the venue's, so the bots of one venue ask the exchange once.

The decision record of 2026-12-19 (D1, E7): the facts of each bot began with the venue's connection check and its open positions.
`SharedAccountSnapshot` serves them to every bot of a venue while the reading is young, never serves an exit guard's read, and
never keeps a check that failed."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.host_reads.shared_account_snapshot import (
    SHARED_ACCOUNT_MAX_AGE_S,
    SharedAccountPorts,
    SharedAccountSnapshot,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.testing.fake_monotonic_clock import (
    FakeMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_connection_status import (
    ConnectionFailureKind,
    ExchangeConnectionStatus,
    MarginType,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.live_position import (
    LivePosition,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.request_priority import (
    RequestPriority,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_account_snapshot import (
    FakeAccountSnapshot,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_venue_trading_ports import (
    FakeVenueTradingPorts,
    fake_venue_ports,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

VENUE = TradingVenue.FUTURES_TESTNET
OTHER = TradingVenue.SPOT_TESTNET
_AT = datetime(2026, 12, 19, tzinfo=UTC)


def _status(*, reachable: bool = True, holding: int = 0) -> ExchangeConnectionStatus:
    return ExchangeConnectionStatus(
        venue=VENUE,
        reachable=reachable,
        failure=None if reachable else ConnectionFailureKind.NETWORK,
        server_time_skew_ms=0,
        usdt_balance=Decimal(100),
        position_mode=None,
        margin_type=None,
        open_position_count=holding,
    )


def _position() -> LivePosition:
    return LivePosition(
        symbol="BTCUSDT",
        position_amt=Decimal(1),
        entry_price=Decimal(100),
        mark_price=Decimal(100),
        unrealized_pnl=Decimal(0),
        leverage=3,
        margin_type=MarginType.ISOLATED,
        liquidation_price=None,
        updated_at=_AT,
    )


def _shared(
    account: FakeAccountSnapshot, clock: FakeMonotonicClock
) -> SharedAccountSnapshot:
    return SharedAccountSnapshot(account, clock, SHARED_ACCOUNT_MAX_AGE_S)


def test_five_bots_of_a_venue_ask_the_exchange_for_the_account_once() -> None:
    account = FakeAccountSnapshot(_status(), [_position()])
    shared = _shared(account, FakeMonotonicClock())

    answers = [shared.check_connection() for _ in range(5)]
    positions = [shared.open_positions() for _ in range(5)]

    assert (account.connection_checks, account.position_reads) == (1, 1)
    assert all(answer == answers[0] for answer in answers)
    assert all(read == (_position(),) for read in positions)


def test_a_reading_older_than_the_bound_is_read_again() -> None:
    account = FakeAccountSnapshot(_status())
    clock = FakeMonotonicClock()
    shared = _shared(account, clock)

    shared.check_connection()
    clock.advance(SHARED_ACCOUNT_MAX_AGE_S - 1)
    shared.check_connection()
    clock.advance(2)
    shared.check_connection()

    assert account.connection_checks == 2


def test_a_check_that_failed_is_not_kept_for_the_next_bot() -> None:
    account = FakeAccountSnapshot(_status(reachable=False))
    shared = _shared(account, FakeMonotonicClock())

    shared.check_connection()
    shared.check_connection()

    assert account.connection_checks == 2


def test_an_exit_guards_positions_read_is_never_served_from_the_reading() -> None:
    account = FakeAccountSnapshot(_status(), [_position()])
    shared = _shared(account, FakeMonotonicClock())
    shared.open_positions()

    shared.open_positions(RequestPriority.EXIT_GUARD)
    shared.open_positions(RequestPriority.EXIT_GUARD)

    assert account.position_priorities[-2:] == [RequestPriority.EXIT_GUARD] * 2
    assert account.position_reads == 3


def test_each_venue_has_its_own_reading_and_the_ports_are_the_inner_ones_otherwise() -> (
    None
):
    first, second = FakeAccountSnapshot(_status()), FakeAccountSnapshot(_status())
    inner = FakeVenueTradingPorts(
        fake_venue_ports(VENUE, account_snapshot=first),
        fake_venue_ports(OTHER, account_snapshot=second),
    )
    ports = SharedAccountPorts(inner, FakeMonotonicClock(), SHARED_ACCOUNT_MAX_AGE_S)

    for venue in (VENUE, VENUE, OTHER, OTHER, OTHER):
        ports.get(venue).account_snapshot.check_connection()

    assert (first.connection_checks, second.connection_checks) == (1, 1)
    assert ports.enabled() == inner.enabled()
    assert ports.get(VENUE).order_submission is inner.get(VENUE).order_submission


def test_an_empty_positions_read_the_check_contradicts_is_not_kept() -> None:
    account = FakeAccountSnapshot(_status(holding=1), [])
    shared = _shared(account, FakeMonotonicClock())

    shared.open_positions()
    shared.open_positions()

    assert account.position_reads == 2, "the account says it holds a position"


def test_an_empty_positions_read_the_check_does_not_contradict_is_kept() -> None:
    account = FakeAccountSnapshot(_status(holding=0), [])
    shared = _shared(account, FakeMonotonicClock())

    shared.open_positions()
    shared.open_positions()

    assert account.position_reads == 1
