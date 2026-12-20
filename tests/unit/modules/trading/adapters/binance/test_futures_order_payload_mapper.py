from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.trading.adapters.binance.futures_order_payload_mapper import (
    InvalidOrderForSubmissionError,
    map_futures_order_payload_to_order,
    map_futures_position_payload_to_live_position,
    map_order_to_futures_params,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.client_order_id import (
    ClientOrderId,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_connection_status import (
    MarginType,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order import Order
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_type import OrderType
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.symbol_order_metadata import (
    SymbolOrderMetadata,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.time_in_force import (
    TimeInForce,
)


def _metadata() -> SymbolOrderMetadata:
    return SymbolOrderMetadata(
        symbol="BTCUSDT",
        status="TRADING",
        step_size=Decimal("0.001"),
        tick_size=Decimal("0.01"),
        min_notional=Decimal(100),
        quantity_precision=3,
        price_precision=2,
        fetched_at=datetime(2026, 8, 27, tzinfo=UTC),
    )


def _market_order(**overrides: object) -> Order:
    defaults: dict[str, object] = {
        "client_order_id": ClientOrderId("SEW-a91f4c72e0b8"),
        "symbol": "BTCUSDT",
        "side": OrderSide.BUY,
        "order_type": OrderType.MARKET,
        "quantity": Decimal("0.002"),
    }
    defaults.update(overrides)
    return Order(**defaults)  # type: ignore[arg-type]


class TestMarketOrder:
    def test_generates_the_expected_field_set(self) -> None:
        params = map_order_to_futures_params(_market_order(), _metadata())

        assert params == {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "quantity": "0.002",
            "newClientOrderId": "SEW-a91f4c72e0b8",
            "positionSide": "BOTH",
            "reduceOnly": False,
        }

    def test_rejects_a_quantity_not_aligned_to_step_size(self) -> None:
        order = _market_order(quantity=Decimal("0.0021"))
        with pytest.raises(InvalidOrderForSubmissionError, match="step size"):
            map_order_to_futures_params(order, _metadata())


class TestLimitOrder:
    def test_generates_price_and_time_in_force(self) -> None:
        order = _market_order(
            order_type=OrderType.LIMIT,
            price=Decimal("64000.00"),
            time_in_force=TimeInForce.GTC,
        )
        params = map_order_to_futures_params(order, _metadata())

        assert params["type"] == "LIMIT"
        assert params["price"] == "64000.00"
        assert params["timeInForce"] == "GTC"

    def test_missing_time_in_force_is_rejected(self) -> None:
        order = _market_order(order_type=OrderType.LIMIT, price=Decimal("64000.00"))
        with pytest.raises(InvalidOrderForSubmissionError, match="time_in_force"):
            map_order_to_futures_params(order, _metadata())

    def test_missing_price_is_rejected(self) -> None:
        order = _market_order(order_type=OrderType.LIMIT, time_in_force=TimeInForce.GTC)
        with pytest.raises(InvalidOrderForSubmissionError, match="price"):
            map_order_to_futures_params(order, _metadata())

    def test_price_not_aligned_to_tick_size_is_rejected(self) -> None:
        order = _market_order(
            order_type=OrderType.LIMIT,
            price=Decimal("64000.001"),
            time_in_force=TimeInForce.GTC,
        )
        with pytest.raises(InvalidOrderForSubmissionError, match="step size"):
            map_order_to_futures_params(order, _metadata())


class TestConditionalOrdersAreRefused:
    """`EPIC-028O` — Binance serves every conditional type through its Algo
    Order API, never `POST /fapi/v1/order`, so this regular-order mapper
    refuses them all. `EPIC-028R` sends the stop-limit through
    `futures_algo_order_mapper.py` instead
    (`test_futures_algo_order_mapper.py`); this replaced a test that mapped
    `STOP_MARKET`'s `stopPrice` for an order nothing upstream could build."""

    @pytest.mark.parametrize(
        "order_type",
        [OrderType.STOP_MARKET, OrderType.TAKE_PROFIT_MARKET, OrderType.STOP_LIMIT],
    )
    def test_a_conditional_type_is_refused_before_anything_is_sent(
        self, order_type: OrderType
    ) -> None:
        order = _market_order(
            order_type=order_type,
            price=Decimal("64100.00"),
            stop_price=Decimal("63000.00"),
            time_in_force=TimeInForce.GTC,
        )
        with pytest.raises(InvalidOrderForSubmissionError, match="Algo Order API"):
            map_order_to_futures_params(order, _metadata())


class TestReverseOrderMapping:
    def test_maps_a_market_order_response(self) -> None:
        payload = {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "origQty": "0.002",
            "status": "NEW",
            "clientOrderId": "SEW-a91f4c72e0b8",
            "price": "0",
            "stopPrice": "0",
            "reduceOnly": False,
        }
        order = map_futures_order_payload_to_order(payload)

        assert order.order_type is OrderType.MARKET
        assert order.status is OrderStatus.NEW
        assert order.price is None
        assert order.stop_price is None
        assert order.time_in_force is None

    def test_maps_a_limit_order_response(self) -> None:
        payload = {
            "symbol": "BTCUSDT",
            "side": "SELL",
            "type": "LIMIT",
            "origQty": "0.002",
            "status": "PARTIALLY_FILLED",
            "clientOrderId": "SEW-a91f4c72e0b8",
            "price": "64000.00",
            "stopPrice": "0",
            "timeInForce": "GTC",
            "reduceOnly": True,
        }
        order = map_futures_order_payload_to_order(payload)

        assert order.price == Decimal("64000.00")
        assert order.time_in_force is TimeInForce.GTC
        assert order.status is OrderStatus.PARTIALLY_FILLED
        assert order.reduce_only is True

    def test_an_unrecognized_type_and_status_fall_back_to_unknown_not_a_raise(
        self,
    ) -> None:
        """`BUG-091` — the same risk `test_user_data_event_parser.py`
        guards for the websocket shape, here for the REST reconciliation
        shape `EnsureSessionReadyCommand.get_open_orders()` feeds: an order
        this app didn't place itself (a manually-placed testnet order)
        must not vanish from reconciliation just because its `type`/
        `status` isn't one of this app's own narrow set."""
        payload = {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "TRAILING_STOP_MARKET",
            "origQty": "0.002",
            "status": "NEW_ADL",
            "clientOrderId": "manually-placed-1",
            "price": "0",
            "stopPrice": "0",
            "timeInForce": "GTX",
            "reduceOnly": False,
        }
        order = map_futures_order_payload_to_order(payload)

        assert order.order_type is OrderType.UNKNOWN
        assert order.status is OrderStatus.UNKNOWN
        assert order.time_in_force is None
        assert str(order.client_order_id) == "manually-placed-1"
        assert order.quantity == Decimal("0.002")


#: `BUG-114` — real `/fapi/v3/positionRisk` payload a user's own Testnet
#: account sent back, captured verbatim by the diagnostic log this bug's
#: own fix temporarily added (`futures_trading_client.py`). No
#: `leverage`/`marginType` keys at all — confirmed 20x on Binance's own
#: Testnet UI at the time this was captured.
_REAL_V3_PAYLOAD_20X_CROSS = {
    "symbol": "ETHUSDT",
    "positionSide": "BOTH",
    "positionAmt": "0.010",
    "entryPrice": "2489.88",
    "breakEvenPrice": "2490.8759520000003",
    "markPrice": "2492.02649225",
    "unRealizedProfit": "0.02146492",
    "liquidationPrice": "0",
    "isolatedMargin": "0",
    "notional": "24.92026492",
    "marginAsset": "USDT",
    "isolatedWallet": "0",
    "initialMargin": "1.24601325",
    "maintMargin": "0.12460132",
    "positionInitialMargin": "1.24601325",
    "openOrderInitialMargin": "0",
    "adl": 1,
    "bidNotional": "0",
    "askNotional": "0",
    "updateTime": 1788967154080,
}


class TestPositionMapping:
    def test_maps_a_long_position(self) -> None:
        payload = {
            "symbol": "BTCUSDT",
            "positionAmt": "0.5",
            "entryPrice": "60000",
            "markPrice": "60100",
            "unRealizedProfit": "50",
            "notional": "30050",
            "initialMargin": "3005",
            "isolatedMargin": "0",
            "liquidationPrice": "45000",
            "updateTime": 1735689600000,
        }
        position = map_futures_position_payload_to_live_position(payload)

        assert position.position_amt == Decimal("0.5")
        assert position.leverage == 10
        assert position.margin_type is MarginType.CROSSED
        assert position.liquidation_price == Decimal(45000)

    def test_zero_liquidation_price_maps_to_none(self) -> None:
        payload = {
            "symbol": "BTCUSDT",
            "positionAmt": "0.5",
            "entryPrice": "60000",
            "markPrice": "60100",
            "unRealizedProfit": "50",
            "notional": "30050",
            "initialMargin": "3005",
            "isolatedMargin": "30050",
            "liquidationPrice": "0",
        }
        position = map_futures_position_payload_to_live_position(payload)

        assert position.liquidation_price is None
        assert position.margin_type is MarginType.ISOLATED

    def test_real_v3_payload_with_no_leverage_or_margin_type_fields_maps_cleanly(
        self,
    ) -> None:
        """`BUG-114` — `map_futures_position_payload_to_live_position`
        used to raise `KeyError('leverage')` on this exact real payload,
        breaking `GetOpenPositionsQuery`/`EnsureSessionReadyCommand` for any
        account with a real open position. Leverage recovered from
        `notional`/`initialMargin`'s own ratio (Binance's own margin
        formula), independently confirmed as 20x on Binance's Testnet UI
        at capture time."""
        position = map_futures_position_payload_to_live_position(
            _REAL_V3_PAYLOAD_20X_CROSS
        )

        assert position.leverage == 20
        assert position.margin_type is MarginType.CROSSED
        assert position.symbol == "ETHUSDT"
        assert position.position_amt == Decimal("0.010")


def test_a_short_positions_leverage_is_positive() -> None:
    """`positionRisk` v3 signs `notional` (negative for a short), so
    `notional / initialMargin` read a 20x short as -20x. Found when
    `EPIC-028O`'s fake started filling market orders."""
    payload = {
        **_REAL_V3_PAYLOAD_20X_CROSS,
        "positionAmt": "-0.010",
        "notional": "-24.92026492",
        "unRealizedProfit": "-0.02146492",
    }

    position = map_futures_position_payload_to_live_position(payload)

    assert position.leverage == 20
    assert position.position_amt == Decimal("-0.010")


class TestStopLimitOrder:
    """`EPIC-028O` — no quote sizing on USD-M; a `STOP` read back is a
    stop-limit."""

    def test_a_quote_sized_order_is_refused(self) -> None:
        order = _market_order(quote_quantity=Decimal(100))
        with pytest.raises(InvalidOrderForSubmissionError, match="quote-sized"):
            map_order_to_futures_params(order, _metadata())

    def test_a_stop_payload_reads_back_as_a_stop_limit(self) -> None:
        payload = {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "STOP",
            "origQty": "0.002",
            "status": "NEW",
            "clientOrderId": "SEW-a91f4c72e0b8",
            "price": "64100.00",
            "stopPrice": "64050.00",
            "timeInForce": "GTC",
            "reduceOnly": False,
        }

        order = map_futures_order_payload_to_order(payload)

        assert order.order_type is OrderType.STOP_LIMIT
        assert order.stop_price == Decimal("64050.00")


def test_a_futures_order_keeps_the_quantity_that_executed() -> None:
    """`EPIC-049D` - a status read says how much of the order filled."""
    payload = {
        "symbol": "ETHUSDT",
        "side": "BUY",
        "type": "LIMIT",
        "origQty": "0.050",
        "executedQty": "0.020",
        "status": "PARTIALLY_FILLED",
        "clientOrderId": "SEW-a91f4c72e0b8",
        "price": "1395.26",
        "timeInForce": "GTC",
    }
    assert map_futures_order_payload_to_order(payload).executed_quantity == Decimal(
        "0.020"
    )
    del payload["executedQty"]
    assert map_futures_order_payload_to_order(payload).executed_quantity == 0
