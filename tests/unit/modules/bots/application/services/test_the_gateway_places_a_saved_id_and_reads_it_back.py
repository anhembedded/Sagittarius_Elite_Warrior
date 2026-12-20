"""`EPIC-049D` — the gateway sends an entry under the id the bot saved first, and reads one order by
that id keeping "no such order" apart from "could not ask" (decision D7, §5; probe R2, R5)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from unittest.mock import Mock

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.gateway_held_entry_exchange import (
    GatewayHeldEntryExchange,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.orders.bot_order_gateway import (
    BotIdentity,
    BotOrderGateway,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_exchange import (
    CancelAnswer,
    PlaceAnswer,
    ReadKind,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.cancel_order_result import (
    CancelOrderResult,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.client_order_id import (
    ClientOrderId,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_rate_limited_error import (
    ExchangeRateLimitedError,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.execute_order_result import (
    ExecuteOrderResult,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order import Order
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_outcome_unknown import (
    OrderOutcomeUnknownError,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_rejection_reason import (
    OrderRejectedByExchangeError,
    OrderRejectionReason,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_type import OrderType
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.testing.fake_order_submission import (
    FakeOrderSubmission,
)

_ID = "SEW-abc123-0123456789"
_INTENT = HeldEntryIntent(
    side=OrderSide.BUY,
    price=Decimal("1346.00"),
    quantity=Decimal("0.0100"),
    locked_capital=Decimal("13.46"),
)


def _gateway(
    submission: FakeOrderSubmission | None = None,
) -> tuple[BotOrderGateway, Mock]:
    ports = Mock()
    ports.order_submission = submission or FakeOrderSubmission()
    gateway = BotOrderGateway(
        ports, BotIdentity("bot:abc123", "abc123", "BTCUSDT"), Mock()
    )
    return gateway, ports


def test_an_entry_is_sent_as_a_limit_gtc_under_the_saved_id() -> None:
    submission = FakeOrderSubmission()
    submission.submit_answers(
        ExecuteOrderResult(None, None, (), _order(OrderStatus.NEW))
    )
    gateway, _ = _gateway(submission)

    result = GatewayHeldEntryExchange(gateway).place(_ID, _INTENT)

    (request,) = submission.submitted_live
    assert request.client_order_id == ClientOrderId(_ID)
    assert request.order_type is OrderType.LIMIT and request.side is OrderSide.BUY
    assert request.reduce_only is False
    assert result.answer is PlaceAnswer.PLACED


def test_an_answer_that_was_lost_is_unanswered_not_refused() -> None:
    submission = FakeOrderSubmission()
    submission.submit_raises(OrderOutcomeUnknownError("BTCUSDT", _ID, "no answer"))
    gateway, _ = _gateway(submission)

    assert (
        GatewayHeldEntryExchange(gateway).place(_ID, _INTENT).answer
        is PlaceAnswer.UNANSWERED
    )


def test_a_fault_with_no_id_may_have_reached_the_exchange_so_it_is_unanswered() -> None:
    """A transport error after the request left is not a refusal: the order may stand, and
    dropping the record on it would give the sampled gate back beside a live order."""
    submission = FakeOrderSubmission()
    submission.submit_raises(RuntimeError("connection reset"))
    gateway, _ = _gateway(submission)

    assert (
        GatewayHeldEntryExchange(gateway).place(_ID, _INTENT).answer
        is PlaceAnswer.UNANSWERED
    )


def test_an_order_the_exchange_refuses_is_refused() -> None:
    submission = FakeOrderSubmission()
    submission.submit_raises(
        OrderRejectedByExchangeError(
            OrderRejectionReason.NEW_ORDER_REJECTED, "Duplicate order sent."
        )
    )
    gateway, _ = _gateway(submission)

    assert (
        GatewayHeldEntryExchange(gateway).place(_ID, _INTENT).answer
        is PlaceAnswer.REFUSED
    )


def _order(status: OrderStatus, executed: str = "0") -> Order:
    return Order(
        client_order_id=ClientOrderId(_ID),
        symbol="BTCUSDT",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        quantity=Decimal("0.01"),
        status=status,
        executed_quantity=Decimal(executed),
    )


def test_a_found_order_carries_its_status_and_executed_quantity() -> None:
    gateway, ports = _gateway()
    ports.account_activity.find_order.return_value = _order(
        OrderStatus.CANCELED, "0.004"
    )

    reading = GatewayHeldEntryExchange(gateway).read(_ID)

    assert reading.kind is ReadKind.FOUND
    assert reading.status is OrderStatus.CANCELED and reading.executed == Decimal(
        "0.004"
    )


def test_no_such_order_is_absent() -> None:
    gateway, ports = _gateway()
    ports.account_activity.find_order.return_value = None

    assert GatewayHeldEntryExchange(gateway).read(_ID).kind is ReadKind.ABSENT


@pytest.mark.parametrize(
    "failure",
    [
        OrderOutcomeUnknownError("BTCUSDT", _ID, "no answer"),
        ExchangeRateLimitedError(
            timedelta(seconds=30), banned=False, raw_message="Too many requests"
        ),
        RuntimeError("boom"),
    ],
    ids=["unknown", "rate-limited", "any-other"],
)
def test_a_read_that_could_not_be_asked_is_unread_never_absent(
    failure: Exception,
) -> None:
    gateway, ports = _gateway()
    ports.account_activity.find_order.side_effect = failure

    assert GatewayHeldEntryExchange(gateway).read(_ID).kind is ReadKind.UNREAD


def test_a_cancel_of_an_order_the_exchange_no_longer_holds_is_gone_and_proves_nothing() -> (
    None
):
    submission = FakeOrderSubmission()
    submission.cancel_raises(
        OrderRejectedByExchangeError(
            OrderRejectionReason.UNKNOWN_ORDER, "Unknown order sent."
        )
    )
    gateway, _ = _gateway(submission)

    assert GatewayHeldEntryExchange(gateway).cancel(_ID) is CancelAnswer.GONE


def test_a_cancel_the_exchange_accepts_is_accepted() -> None:
    submission = FakeOrderSubmission()
    submission.cancel_answers(CancelOrderResult(None, _order(OrderStatus.CANCELED)))
    gateway, _ = _gateway(submission)

    assert GatewayHeldEntryExchange(gateway).cancel(_ID) is CancelAnswer.ACCEPTED
