"""`EPIC-049E` — a held entry that fills is booked once, and the bot lays its ladder over what it
holds with no second market opening; below the range it holds and does nothing; a partial fill
holds exposure under the stop loss and lays no ladder (decision D11, D18, D19, O1b = A).

The real executor runs over the simulated venue; the entry order's fill reaches the bot as the
stream reports it and as the status read answers it."""

from __future__ import annotations

from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.bot_order_events import (
    BotOrderFill,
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

D = Decimal
S = BotLifecycleState
QTY = D("0.1")


def _armed() -> tuple[GridWorld, str]:
    world = _world(_TriggerSource())
    world.executor.start()
    (client_id,) = list(world.book.open)
    return world, client_id


def _the_stream_reports(
    world: GridWorld, client_id: str, quantity: Decimal, trade: int
) -> None:
    world.executor.facts.on_fill(
        BotOrderFill(client_id, OrderSide.BUY, D(125), quantity, trade_id=trade)
    )


def _market_orders(world: GridWorld) -> list[object]:
    return [r for r in world.book.requests if r.order_type is OrderType.MARKET]


def test_a_whole_fill_inside_the_range_lays_the_ladder_over_the_holding() -> None:
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)

    _the_stream_reports(world, client_id, QTY, 1)

    assert world.state() is S.RUNNING
    assert world.runtime().inventory == QTY
    assert world.runtime().held_entry is None
    assert _market_orders(world) == [], (
        "the position was bought by the held order alone"
    )
    assert any(
        r.order_type is OrderType.LIMIT and r.side is OrderSide.SELL
        for r in world.book.requests
    ), "the SELL levels are sized to what the entry bought"


def test_the_same_fill_reported_twice_is_counted_once() -> None:
    world, client_id = _armed()
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)

    _the_stream_reports(world, client_id, QTY, 1)
    _the_stream_reports(world, client_id, QTY, 1)

    assert world.runtime().inventory == QTY


def test_a_fill_below_the_range_is_held_and_left_alone_until_the_price_returns() -> (
    None
):
    world, client_id = _armed()
    quote_at(world, D(95))
    end_order(world.book, client_id, OrderStatus.FILLED, QTY)
    _the_stream_reports(world, client_id, QTY, 1)

    assert world.state() is S.AWAITING_RANGE, (
        "no event: the position is left alone (D18)"
    )
    assert world.runtime().inventory == QTY
    record = world.runtime().held_entry
    assert record is not None and record.state is HeldEntryState.FILLED
    sent = len(world.book.requests)

    _price_is(world, D(121))  # back inside the range

    assert world.state() is S.RUNNING
    assert _market_orders(world) == [], "no opening over the first buy (O1b = A)"
    assert len(world.book.requests) > sent
    assert world.runtime().inventory == QTY


def test_a_partial_fill_holds_and_lays_no_ladder_while_the_rest_may_fill() -> None:
    world, client_id = _armed()
    part_fill_order(world.book, client_id, D("0.04"))
    _the_stream_reports(world, client_id, D("0.04"), 1)
    _price_is(world, D(121))  # inside the range

    assert world.state() is S.AWAITING_RANGE
    record = world.runtime().held_entry
    assert record is not None and record.state is HeldEntryState.PARTIAL
    assert record.executed == D("0.04")
    assert len(world.book.requests) == 1, "only the entry order: no ladder yet (D19)"
    assert world.runtime().inventory == D("0.04")


def test_a_waiting_bot_that_holds_a_fill_is_watched_by_its_stop_loss() -> None:
    world = _world(_TriggerSource(), config={**CONFIG, "stop_loss": "price:90"})
    world.executor.start()
    (client_id,) = list(world.book.open)
    part_fill_order(world.book, client_id, D("0.08"))
    _the_stream_reports(world, client_id, D("0.08"), 1)
    # What trading derives as the bot's inventory from the exchange's trades by its tag.
    world.book.bought_base += D("0.08")
    world.book.bought_quote += D(5)

    _price_is(world, D(89))

    assert world.state() in (S.STOPPING, S.STOPPED)
    assert [r for r in _market_orders(world) if r.side is OrderSide.SELL], (
        "what filled is sold"
    )


def test_a_waiting_bot_with_nothing_filled_is_not_stopped_by_a_falling_price() -> None:
    world = _world(_TriggerSource(), config={**CONFIG, "stop_loss": "price:90"})
    world.executor.start()

    _price_is(world, D(89))

    assert world.state() is S.AWAITING_RANGE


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
