"""`EPIC-049D` — a Grid waiting for its trigger holds its entry as an order when its kind declares
one, and is exactly the sampled bot it was when it does not (decision D4, D6, D8, D15).

The real executor runs over the simulated venue. No production kind declares an entry (the opt-in
is `EPIC-049E`), so the source here is a test double of `IHeldEntrySource`."""

from __future__ import annotations

from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_source import (
    IHeldEntrySource,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_lifecycle_fsm_matrix import (
    BotLifecycleState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_connection_status import (
    ExchangeConnectionStatus,
    SpotHolding,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_type import OrderType
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.tests.unit.modules.bots.application.services.grid_world import (
    GridWorld,
    grid_world,
    quote_at,
)
from Sagittarius_Elite_Warrior.tests.unit.modules.bots.application.services.waiting_world import (
    WITH_NO_EXITS,
)

D = Decimal
S = BotLifecycleState
#: Range 100-140, trigger 125: a LONG at 135 is inside its range and short of its trigger.
CONFIG = {**WITH_NO_EXITS, "trigger_price": "125"}
BEAT = 5


class _TriggerSource(IHeldEntrySource):
    """A kind that holds a buy limit at the trigger."""

    def intent_at(self, price: Decimal) -> HeldEntryIntent | None:
        return HeldEntryIntent(
            side=OrderSide.BUY,
            price=D(125),
            quantity=D("0.1"),
            locked_capital=D("12.5"),
        )


def _world(
    source: IHeldEntrySource | None,
    state: BotLifecycleState = S.STARTING,
    config: dict[str, str] | None = None,
) -> GridWorld:
    world = grid_world(
        state=state, last_price=D(135), config=config or CONFIG, held_entry=source
    )
    world.snapshot.answer_with(
        ExchangeConnectionStatus(
            venue=TradingVenue.SPOT_TESTNET,
            reachable=True,
            failure=None,
            server_time_skew_ms=0,
            usdt_balance=D(10000),
            position_mode=None,
            margin_type=None,
            open_position_count=None,
            holdings=(SpotHolding("USDT", D(10000), D(0), D(0)),),
        )
    )
    return world


def _limit_buys(world: GridWorld) -> list[object]:
    return [
        r
        for r in world.book.requests
        if r.order_type is OrderType.LIMIT and r.side is OrderSide.BUY
    ]


def _market_orders(world: GridWorld) -> list[object]:
    return [r for r in world.book.requests if r.order_type is OrderType.MARKET]


def _price_is(world: GridWorld, price: Decimal) -> None:
    from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_price_tick import (
        PriceTick,
    )

    quote_at(world, price)
    world.monotonic.advance(10)
    world.executor.facts.on_tick(PriceTick.at(price))


def test_a_bot_that_waits_on_the_worse_side_holds_one_order_under_a_saved_id() -> None:
    world = _world(_TriggerSource())
    world.executor.start()

    assert world.state() is S.AWAITING_RANGE
    (order,) = _limit_buys(world)
    assert order.reference_price == D(125) and order.quantity == D("0.1")
    assert order.client_order_id is not None, "the id was saved before it was sent"
    record = world.runtime().held_entry
    assert record is not None and record.state is HeldEntryState.RESTING
    assert record.client_order_id == order.client_order_id
    assert list(world.book.open) == [order.client_order_id]


def test_the_sampled_gate_stays_off_while_the_order_owns_the_entry() -> None:
    world = _world(_TriggerSource())
    world.executor.start()

    _price_is(
        world, D(124)
    )  # the trigger is met: the sampled gate would enter at market

    assert _market_orders(world) == [], "no market entry beside the held order"
    assert world.state() is S.AWAITING_RANGE
    assert len(_limit_buys(world)) == 1


def test_a_bot_whose_kind_declares_nothing_is_the_sampled_bot_it_was() -> None:
    world = _world(None)
    world.executor.start()

    assert world.state() is S.AWAITING_RANGE
    assert world.book.requests == []
    assert world.runtime().held_entry is None

    _price_is(world, D(124))

    assert world.state() is S.RUNNING, "the sampled gate entered, as before"


def test_a_bot_that_would_fill_at_once_places_no_order() -> None:
    world = grid_world(last_price=D(124), config=CONFIG, held_entry=_TriggerSource())
    world.executor.start()

    assert world.state() is S.RUNNING, (
        "the gate is open, the bot starts as it always did"
    )
    assert world.runtime().held_entry is None


def test_a_balance_too_short_leaves_the_bot_on_the_sampled_gate() -> None:
    world = _world(_TriggerSource())
    world.snapshot.answer_with(
        ExchangeConnectionStatus(
            venue=TradingVenue.SPOT_TESTNET,
            reachable=True,
            failure=None,
            server_time_skew_ms=0,
            usdt_balance=D(1),
            position_mode=None,
            margin_type=None,
            open_position_count=None,
            holdings=(SpotHolding("USDT", D(1), D(0), D(0)),),
        )
    )
    world.executor.start()

    assert world.book.requests == []
    assert world.runtime().held_entry is None
    assert world.state() is S.AWAITING_RANGE


def test_an_order_that_vanished_is_never_placed_again_and_the_gate_stays_off() -> None:
    """The exchange answers "no such order" for an acknowledged order: it is searched for, a cancel
    and a second read follow, and the bot says it cannot find it. Replacing it could buy twice."""
    world = _world(_TriggerSource())
    world.executor.start()
    (order,) = _limit_buys(world)
    del world.book.open[order.client_order_id]

    for _ in range(60):
        world.monotonic.advance(BEAT)
        world.executor.facts.on_price_age_check()

    assert len(_limit_buys(world)) == 1, "nothing was placed again"
    record = world.runtime().held_entry
    assert record is not None, "the record stays: the entry may still stand"
    _price_is(world, D(124))
    assert _market_orders(world) == [], (
        "the sampled gate stays off while the entry is unknown"
    )
    told = [getattr(event, "kind", None) for event in world.events.events]
    assert "entry_unknown" in told


def test_a_flat_resume_that_waits_holds_its_entry_exactly_as_a_start_does() -> None:
    world = _world(_TriggerSource(), S.HALTED)
    world.derive("0")

    world.executor.resume()

    assert world.state() is S.AWAITING_RANGE
    (order,) = _limit_buys(world)
    record = world.runtime().held_entry
    assert record is not None and record.client_order_id == order.client_order_id
    _price_is(world, D(124))
    assert _market_orders(world) == []


def test_the_stream_mentioning_the_order_makes_the_bot_ask_the_exchange() -> None:
    from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_order_events import (
        BotOrderFill,
    )

    world = _world(_TriggerSource())
    world.executor.start()
    (order,) = _limit_buys(world)
    asked: list[str] = []
    find_order = world.activity.find_order

    def spy(symbol: str, client_order_id: str):  # type: ignore[no-untyped-def]
        asked.append(client_order_id)
        return find_order(symbol, client_order_id)

    world.activity.find_order = spy  # type: ignore[method-assign]

    world.executor.facts.on_fill(
        BotOrderFill(order.client_order_id, OrderSide.BUY, D(125), D("0.1"))
    )

    assert asked == [order.client_order_id]
