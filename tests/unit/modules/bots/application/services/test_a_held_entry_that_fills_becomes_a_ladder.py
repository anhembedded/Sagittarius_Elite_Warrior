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
