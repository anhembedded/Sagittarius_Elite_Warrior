"""`EPIC-049E` — a held entry's fill is counted before a ladder is laid over it, and what the
review of #799 found: the history path, the throttle, the fee tolerance, a halted or refused
ladder, the stop loss and the exposure watches of a waiting bot that holds a fill."""

from __future__ import annotations

from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_price_tick import (
    PriceTick,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.bot_lifecycle_fsm_matrix import (
    BotLifecycleState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_type import OrderType

from .grid_world import GridWorld, quote_at
from .simulated_venue import end_order, part_fill_order
from .test_a_grid_holds_its_entry_when_its_kind_declares_one import (
    CONFIG,
    _price_is,
    _TriggerSource,
    _world,
)
from .test_a_held_entry_that_fills_becomes_a_ladder import (
    QTY,
    _armed,
    _market_orders,
    _the_stream_reports,
)

D = Decimal
S = BotLifecycleState

# --- review round 1 of #799 ------------------------------------------------------------


def _the_history_holds_the_fill(
    world: GridWorld, client_id: str, quantity: Decimal
) -> None:
    """The exchange's own record of the order and its trade, as the history reads give it."""
    from datetime import UTC, datetime

    from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order import Order
    from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_record import (
        OrderRecord,
    )
    from Sagittarius_Elite_Warrior.src.modules.trading.contracts.trade_record import (
        TradeRecord,
    )

    at = datetime(2026, 12, 20, 12, 5, tzinfo=UTC)
    order = Order(
        client_order_id=client_id,  # type: ignore[arg-type]
        symbol="BTCUSDT",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        quantity=quantity,
        status=OrderStatus.FILLED,
        executed_quantity=quantity,
    )
    world.activity.orders.append(
        OrderRecord(order, quantity, D(125), at, exchange_order_id=77)
    )
    world.activity.trades.append(
        TradeRecord(
            symbol="BTCUSDT",
            trade_id=900,
            order_id=77,
            side=OrderSide.BUY,
            price=D(125),
            quantity=quantity,
            quote_quantity=D(125) * quantity,
            fee=D(0),
            fee_asset="BTC",
            time=at,
        )
    )


def test_a_fill_the_exchange_announces_but_nothing_booked_lays_no_ladder_yet() -> None:
    """The order reads FILLED, the stream has not reported it and the history does not hold it:
    a ladder sized to the whole capital over a position the run does not know would buy again."""
    from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_order_events import (
        BotOrderEnd,
    )

    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    sent = len(world.book.requests)

    world.executor.facts.on_end(BotOrderEnd(client_id))

    assert world.state() is S.AWAITING_RANGE
    assert len(world.book.requests) == sent, "no ladder over an unbooked fill"
    assert world.runtime().held_entry is not None, (
        "the record stays until the fill is counted"
    )

    _the_stream_reports(world, client_id, QTY, 1)
    world.executor.facts.on_end(BotOrderEnd(client_id))
    _price_is(world, D(121))

    assert world.state() is S.RUNNING
    assert world.runtime().inventory == QTY
    sells = [r for r in world.book.requests if r.side is OrderSide.SELL]
    assert sells, "the SELL levels exist once the fill is counted"
    assert _market_orders(world) == []


def test_a_fill_only_the_history_holds_is_booked_from_it_and_the_ladder_is_laid() -> (
    None
):
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    _the_history_holds_the_fill(world, client_id, QTY)
    for _ in range(10):  # the keeper's 45 s read finds the order filled
        world.monotonic.advance(5)
        world.executor.facts.on_price_age_check()

    _price_is(world, D(121))

    assert world.state() is S.RUNNING
    assert world.runtime().inventory == QTY, (
        "booked from the order history, by trade id"
    )
    assert _market_orders(world) == []


def test_a_settled_fill_below_the_range_is_still_under_its_stop_loss() -> None:
    world = _world(_TriggerSource(), config={**CONFIG, "stop_loss": "price:90"})
    world.executor.start()
    (client_id,) = list(world.book.open)
    quote_at(world, D(95))
    end_order(world.book, client_id, OrderStatus.FILLED, D("0.1"))
    _the_stream_reports(world, client_id, D("0.1"), 1)
    world.book.bought_base += D("0.1")
    world.book.bought_quote += D("12.5")
    assert world.state() is S.AWAITING_RANGE

    _price_is(world, D(89))

    assert world.state() in (S.STOPPING, S.STOPPED)
    assert [r for r in _market_orders(world) if r.side is OrderSide.SELL]


def test_a_ladder_the_exchange_refuses_after_a_fill_leaves_the_position_booked_and_the_bot_halted() -> (
    None
):
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    world.book.raise_next.append(RuntimeError("the exchange is not answering"))

    _the_stream_reports(
        world, client_id, QTY, 1
    )  # the price is inside the range: it lays now

    assert world.state() is not S.RUNNING
    assert world.runtime().inventory == QTY, "what the entry bought is still booked"
    assert world.runtime().held_entry is None


def test_a_ladder_under_the_exchange_minimum_is_refused_before_any_order() -> None:
    config = {**CONFIG, "capital_quote": "6"}
    world = _world(_TriggerSource(), config=config)
    world.executor.start()
    (client_id,) = list(world.book.open)
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    _the_stream_reports(world, client_id, QTY, 1)
    sent = len(world.book.requests)

    _price_is(world, D(121))

    assert world.state() is not S.RUNNING
    assert len(world.book.requests) == sent, "no ladder order was sent"


def test_a_waiting_bot_that_holds_a_fill_is_halted_by_a_silent_price_feed() -> None:
    """`exposure_watched` now covers it: the feed's silence halts a bot that holds a position."""
    world = _world(_TriggerSource())
    world.executor.start()
    (client_id,) = list(world.book.open)
    part_fill_order(world.book, client_id, D("0.04"))
    _the_stream_reports(world, client_id, D("0.04"), 1)

    world.monotonic.advance(3600)
    world.executor.facts.on_price_age_check()

    assert world.state() in (S.HALTED, S.AWAITING_RECOVERY)


def test_a_waiting_bot_with_nothing_filled_is_not_halted_by_a_silent_price_feed() -> (
    None
):
    world = _world(_TriggerSource())
    world.executor.start()

    world.monotonic.advance(3600)
    world.executor.facts.on_price_age_check()

    assert world.state() is S.AWAITING_RANGE


def test_the_range_exit_close_does_not_sell_a_position_the_entry_bought_below_the_range() -> (
    None
):
    """O1b = A on a position venue (the range-exit close reads the mark): the bot holds what
    its held entry bought, the mark is below the range, `on_range_exit = close` is set, and
    nothing is closed (only a stop loss acts, decision D18)."""
    from datetime import UTC, datetime

    from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
        HeldEntryRecord,
    )
    from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_runtime import (
        GridRuntime,
    )

    from .position_world import Marks, a_position_world
    from .waiting_world import WITH_NO_EXITS, Wait

    record = HeldEntryRecord(
        client_order_id="SEW-a3f9c1-held000001",
        episode_ids=("SEW-a3f9c1-held000001",),
        price=D(125),
        quantity=D("0.1"),
        sent_at=datetime(2026, 12, 20, 12, 0, tzinfo=UTC),
        state=HeldEntryState.FILLED,
        executed=D("0.1"),
    )
    marks = Marks("95")
    world, _gate = a_position_world(
        marks=marks,
        state=S.AWAITING_RANGE,
        config={
            **WITH_NO_EXITS,
            "direction": "LONG",
            "leverage": "1",
            "on_range_exit": "close",
        },
        last_price=D(95),
        runtime=GridRuntime(
            levels=(), inventory=D("0.1"), cost=D("12.5"), held_entry=record
        ),
    )
    case = Wait(world, marks)

    case.price_is(D(94))

    assert world.state() is S.AWAITING_RANGE
    assert [r for r in world.book.requests if r.order_type is OrderType.MARKET] == []


def test_a_fee_in_base_is_tolerated_but_a_half_booked_fill_is_not() -> None:
    """A Spot buy pays at most 0.1 % in base: 99.5 % of the executed quantity is a counted fill.
    Half of it is not."""
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    _the_stream_reports(world, client_id, D("0.05"), 1)
    assert world.state() is S.AWAITING_RANGE, (
        "half of the executed quantity is booked: wait"
    )

    world2, client_id2 = _armed()
    end_order(world2.book, client_id2, OrderStatus.FILLED, QTY)
    _the_stream_reports(world2, client_id2, D("0.0995"), 1)
    assert world2.state() is S.RUNNING, (
        "99.5 % is booked: the fee in base explains the rest"
    )


def test_a_busy_feed_does_not_become_a_burst_of_history_reads() -> None:
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    reads: list[int] = []
    order_records = world.activity.order_history

    def counting(request):  # type: ignore[no-untyped-def]
        reads.append(1)
        return order_records(request)

    world.activity.order_history = counting  # type: ignore[method-assign]
    for _ in range(10):  # beats: the keeper reads the order and finds it filled
        world.monotonic.advance(15)
        world.executor.facts.on_price_age_check()
    reads.clear()

    for price in range(120, 130):  # ten ticks in the same instant, nothing booked yet
        quote_at(world, D(price))
        world.executor.facts.on_tick(PriceTick.at(D(price)))

    assert len(reads) <= 2, (
        "the history is asked once per throttle window, not once per tick"
    )


def test_a_ladder_laid_from_the_beat_arms_the_range_exit_skip_like_any_entry() -> None:
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    _the_stream_reports(world, client_id, QTY, 1)
    assert world.state() is S.RUNNING
    assert world.executor._prices._range_exit_skips == 1
