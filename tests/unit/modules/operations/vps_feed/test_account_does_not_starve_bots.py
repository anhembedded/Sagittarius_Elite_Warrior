"""`BUG-290` — a venue's `ACCOUNT` read whose weight + cadence fill the 60 s ledger window
must never permanently starve an overdue bot round (like `q4ndgx` on `spot_mainnet`, where
`ACCOUNT_DEFAULT_SPOT_S == WINDOW_S == 60`)."""

from __future__ import annotations

from datetime import UTC, datetime

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_read_refresh import (
    IBotReadRefresh,
    RefreshOutcome,
    RefreshScope,
    RefreshTarget,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_facts_refresher import (
    FactsRefresher,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_costs import (
    ReadKind,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_order import (
    ordered_ready_jobs,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_work import (
    Slot,
    VenueDues,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.vps_feed_settings import (
    VpsFeedSettings,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.weight_reading import (
    WeightReading,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

_WALL_START = 1_800_000_000.0
_SPOT_LIMIT = 6000


class _Clock:
    def __init__(self) -> None:
        self.seconds = 0.0

    def monotonic(self) -> float:
        return self.seconds

    def wall(self) -> float:
        return _WALL_START + self.seconds


class _SpotMeter:
    def __init__(self, clock: _Clock) -> None:
        self._clock = clock
        self._minute = -1
        self._used = 0
        self._seen_at: float | None = None

    def spend(self, weight: int) -> None:
        minute = int(self._clock.wall() // 60)
        if minute != self._minute:
            self._minute = minute
            self._used = 0
        self._used += weight
        self._seen_at = self._clock.wall()

    def read(self) -> WeightReading:
        return WeightReading(
            self._used if self._seen_at is not None else None,
            _SPOT_LIMIT,
            self._seen_at,
            True,
        )


class _SpotSource(IBotReadRefresh):
    """Models `spot_mainnet` with `ceiling=180`, `fills=100`, and an `account` read whose
    measured weight (`90`, e.g. from a minute-boundary crossing or busy IP minute) leaves
    less room than `fills` needs inside the 60 s window."""

    def __init__(self, clock: _Clock, meter: _SpotMeter) -> None:
        self._clock = clock
        self._meter = meter
        self.calls: list[tuple[float, str, str]] = []

    def targets(self) -> tuple[RefreshTarget, ...]:
        return (
            RefreshTarget(
                "q4ndgx", TradingVenue.SPOT_MAINNET, "ETHUSDT", exposure=True
            ),
        )

    def venues(self) -> tuple[TradingVenue, ...]:
        return (TradingVenue.SPOT_MAINNET,)

    def refresh(self, bot_id: str, scope: RefreshScope) -> RefreshOutcome:
        self.calls.append((self._clock.seconds, bot_id, scope.value))
        weight = {"facts": 30, "planner": 25, "fills": 100, "candles": 0}[scope.value]
        if weight:
            self._meter.spend(weight)
        self._clock.seconds += 0.5
        return RefreshOutcome(datetime(2026, 12, 27, tzinfo=UTC))

    def refresh_static(self, venue: TradingVenue) -> RefreshOutcome:
        self.calls.append((self._clock.seconds, venue.value, "static"))
        self._meter.spend(20)
        return RefreshOutcome(datetime(2026, 12, 27, tzinfo=UTC))

    def refresh_account(self, venue: TradingVenue) -> RefreshOutcome:
        self.calls.append((self._clock.seconds, venue.value, "account"))
        self._meter.spend(90)
        return RefreshOutcome(datetime(2026, 12, 27, tzinfo=UTC))


def test_account_read_matching_ledger_window_never_starves_overdue_bot_fills() -> None:
    clock = _Clock()
    meter = _SpotMeter(clock)
    source = _SpotSource(clock, meter)
    settings = VpsFeedSettings.judged(120, 3.0, True)
    refresher = FactsRefresher(
        source, lambda _venue: meter, settings, clock.monotonic, clock.wall
    )

    while clock.seconds < 3600.0:
        clock.seconds += max(refresher.step(), 0.01)

    late_bot_calls = [
        call for call in source.calls if call[0] >= 3000.0 and call[1] == "q4ndgx"
    ]
    fills_calls = [call for call in source.calls if call[2] == "fills"]
    account_calls = [call for call in source.calls if call[2] == "account"]

    late_account_calls = [
        call for call in source.calls if call[0] >= 3000.0 and call[2] == "account"
    ]
    assert account_calls, "sanity: the venue's account read still ran"
    assert late_account_calls, "sanity: account reads were not starved either"
    assert len(fills_calls) >= 4, (
        f"q4ndgx fills stalled after {len(fills_calls)} read(s); "
        f"last 10 calls: {source.calls[-10:]}"
    )
    assert late_bot_calls, (
        f"q4ndgx was starved during [3000s, 3600s); last 10 calls: {source.calls[-10:]}"
    )


def test_ordered_ready_jobs_breaks_account_vs_bot_order_by_due_time() -> None:
    target = RefreshTarget(
        "q4ndgx", TradingVenue.SPOT_MAINNET, "ETHUSDT", exposure=True
    )
    targets = {"q4ndgx": target}
    account_due = VenueDues()
    account_due.done(TradingVenue.SPOT_MAINNET, 100.0)

    overdue_bot = ordered_ready_jobs(
        targets=targets,
        asked={},
        slots={"q4ndgx": Slot(due_s=50.0, queue=[ReadKind.FILLS])},
        static_due={},
        account_due=account_due,
        is_ready=lambda _b, _v, _a: True,
        is_venue_free=lambda _v: True,
        now=100.0,
        round_of=lambda _s: [ReadKind.FACTS],
    )
    assert [(j.kind, j.bot_id) for j in overdue_bot] == [
        (ReadKind.FILLS, "q4ndgx"),
        (ReadKind.ACCOUNT, ""),
    ]

    tied = ordered_ready_jobs(
        targets=targets,
        asked={},
        slots={"q4ndgx": Slot(due_s=100.0)},
        static_due={},
        account_due=account_due,
        is_ready=lambda _b, _v, _a: True,
        is_venue_free=lambda _v: True,
        now=100.0,
        round_of=lambda _s: [ReadKind.FACTS],
    )
    assert [(j.kind, j.bot_id) for j in tied] == [
        (ReadKind.ACCOUNT, ""),
        (ReadKind.FACTS, "q4ndgx"),
    ]
