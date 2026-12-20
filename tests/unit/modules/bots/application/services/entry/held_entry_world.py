"""`EPIC-049D` — an exchange and a host for the held-entry keeper, built from the ports.

`FakeHeldEntryExchange` follows what the probe measured (R2, R6): a duplicate id is refused while
the first order is open, an id whose order ended is accepted again as a new order, a cancel of an
order that filled answers "gone", and a request can be in flight (its answer lost) and land later.
It is derived from `IHeldEntryExchange`, so a method the keeper starts to call that the fake lacks
fails here (`pitfalls/tests.md` 5).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_keeper import (
    HeldEntryKeeper,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_outcomes import (
    BEAT_SECONDS,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_exchange import (
    CancelAnswer,
    IHeldEntryExchange,
    OrderReading,
    PlaceAnswer,
    PlaceResult,
    ReadKind,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_host import (
    HeldEntryNotice,
    HeldEntryNoticeKind,
    IHeldEntryHost,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

T0 = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
QTY = Decimal("0.0100")
HALF = Decimal("0.0050")
ZERO = Decimal(0)
INTENT = HeldEntryIntent(
    side=OrderSide.BUY,
    price=Decimal("1346.00"),
    quantity=QTY,
    locked_capital=Decimal("13.46"),
)
N = HeldEntryNoticeKind


@dataclass
class _Order:
    status: OrderStatus
    executed: Decimal = ZERO


@dataclass
class FakeHeldEntryExchange(IHeldEntryExchange):
    """One symbol's orders by client id, with the failures the probe saw."""

    orders: dict[str, _Order] = field(default_factory=dict)
    placements: list[str] = field(default_factory=list)
    reads: int = 0
    cancels: int = 0
    #: The next placement answers `UNANSWERED`.
    lose_next_answer: bool = False
    #: The lost request is still in flight: the order exists only after `deliver()`.
    in_flight: str | None = None
    #: A placement answers this instead of placing, while set.
    refuse_with: str | None = None
    unreadable: bool = False
    trades: Decimal | None = None
    #: A cancel finds the order filled first (R6).
    fill_before_cancel: bool = False
    #: A cancel is accepted but the order stays open (the probe never saw it; the keeper must not
    #: loop on it).
    cancel_leaves_it_open: bool = False
    #: The in-flight request lands just before the next placement is judged (a duplicate then).
    land_before_next_place: bool = False

    def place(self, client_order_id: str, intent: HeldEntryIntent) -> PlaceResult:
        self.placements.append(client_order_id)
        if self.land_before_next_place and self.in_flight is not None:
            self.land_before_next_place = False
            self.deliver()
        if self.refuse_with is not None:
            return PlaceResult(PlaceAnswer.REFUSED, self.refuse_with)
        existing = self.orders.get(client_order_id)
        if existing is not None and existing.status in (
            OrderStatus.NEW,
            OrderStatus.PARTIALLY_FILLED,
        ):
            return PlaceResult(PlaceAnswer.REFUSED, "Duplicate order sent.")
        if self.lose_next_answer:
            self.lose_next_answer = False
            self.in_flight = client_order_id
            return PlaceResult(PlaceAnswer.UNANSWERED)
        self.orders[client_order_id] = _Order(OrderStatus.NEW)
        return PlaceResult(PlaceAnswer.PLACED)

    def deliver(self) -> None:
        """The lost request reaches the exchange and the order is placed."""
        assert self.in_flight is not None
        self.orders[self.in_flight] = _Order(OrderStatus.NEW)
        self.in_flight = None

    def read(self, client_order_id: str) -> OrderReading:
        self.reads += 1
        if self.unreadable:
            return OrderReading(ReadKind.UNREAD)
        order = self.orders.get(client_order_id)
        if order is None:
            return OrderReading(ReadKind.ABSENT)
        return OrderReading(ReadKind.FOUND, order.status, order.executed)

    def cancel(self, client_order_id: str) -> CancelAnswer:
        self.cancels += 1
        order = self.orders.get(client_order_id)
        if self.fill_before_cancel and order is not None:
            order.status, order.executed = OrderStatus.FILLED, QTY
        if order is None or order.status not in (
            OrderStatus.NEW,
            OrderStatus.PARTIALLY_FILLED,
        ):
            return CancelAnswer.GONE
        if not self.cancel_leaves_it_open:
            order.status = OrderStatus.CANCELED
        return CancelAnswer.ACCEPTED

    def traded_quantity(self, client_order_id: str, since: datetime) -> Decimal | None:
        return self.trades

    # --- what happens on the exchange without the bot ---------------------------------

    def end(
        self, client_order_id: str, status: OrderStatus, executed: Decimal = ZERO
    ) -> None:
        self.orders[client_order_id] = _Order(status, executed)


class FakeHeldEntryHost(IHeldEntryHost):
    """A clock, an id source, a store and a list of what the owner was told."""

    def __init__(self, record: HeldEntryRecord | None = None) -> None:
        self.moment = T0
        self.record = record
        self.saves: list[HeldEntryRecord | None] = []
        self.notices: list[HeldEntryNotice] = []
        self.replacement_wanted = True
        #: The store refuses every write (a full disk).
        self.store_fails = False
        self._ids = 0
        #: What the exchange held at the moment of each save (record-then-send proof).
        self.on_save: list[object] = []

    def now(self) -> datetime:
        return self.moment

    def advance(self, seconds: float) -> None:
        self.moment += timedelta(seconds=seconds)

    def new_client_order_id(self) -> str:
        self._ids += 1
        return f"SEW-abc123-{self._ids:010x}"

    def replacement_allowed(self) -> bool:
        return self.replacement_wanted

    def load_record(self) -> HeldEntryRecord | None:
        return self.record

    def save_record(self, record: HeldEntryRecord | None) -> bool:
        self.saves.append(record)
        if self.store_fails:
            return False
        self.record = record
        return True

    def tell(self, notice: HeldEntryNotice) -> None:
        self.notices.append(notice)

    @property
    def kinds(self) -> list[HeldEntryNoticeKind]:
        return [notice.kind for notice in self.notices]


@dataclass
class World:
    keeper: HeldEntryKeeper
    exchange: FakeHeldEntryExchange
    host: FakeHeldEntryHost

    def beats(self, count: int) -> None:
        """`count` beats of the price watch, the clock moving with each."""
        for _ in range(count):
            self.host.advance(BEAT_SECONDS)
            self.keeper.on_beat()

    @property
    def current_id(self) -> str:
        record = self.keeper.record
        assert record is not None
        return record.client_order_id


def armed_world() -> World:
    """A keeper that has armed `INTENT`: one order resting on the exchange."""
    world = bare_world()
    world.keeper.arm(INTENT)
    return world


def bare_world() -> World:
    exchange = FakeHeldEntryExchange()
    host = FakeHeldEntryHost()
    return World(HeldEntryKeeper(exchange, host), exchange, host)


def sizes(world: World) -> tuple[int, int]:
    """How many orders were sent and how many cancels asked of the exchange so far."""
    return len(world.exchange.placements), world.exchange.cancels
