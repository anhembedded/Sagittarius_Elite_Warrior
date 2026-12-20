"""`EPIC-021E` — one live order, sent or about to be sent, to the exchange.

@details Distinct from `Trade` (`domain/backtesting/trade.py`): `Trade` is
the *result* of a backtest — always closed, always instant-fill by
definition. `Order` is the vocabulary a real exchange interaction needs
that backtesting never did: something that can sit `NEW`, get
`PARTIALLY_FILLED`, or be `REJECTED` outright. `architecture-rule.md` §5.5's
quick test — "does changing `Trade` force a change to `Order`?" — answers
no, which is why this lives in its own `domain/trading/` package rather
than beside `Trade`.

`frozen=True`: an `Order` is a value, not a mutable record this app edits
in place. A status change (per `order_status.is_valid_transition`) produces
a *new* `Order` via `dataclasses.replace`, so nothing can observe a
half-updated order.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.trading.contracts.client_order_id import (
    ClientOrderId,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_type import OrderType
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.time_in_force import (
    TimeInForce,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.working_type import (
    WorkingType,
)


@dataclass(frozen=True)
class Order:
    """Immutable description of one order this app has built (and may or
    may not have sent yet — see `status`).

    @details `price` is required for `OrderType.LIMIT`, ignored for
    `MARKET`; `stop_price` is required for `STOP_MARKET`/
    `TAKE_PROFIT_MARKET`, ignored otherwise. `time_in_force` is only
    meaningful for `LIMIT` (see `TimeInForce`'s own docstring). None of
    these per-type requirements are enforced here — `Order` is a plain data
    holder; `EPIC-021F`'s submission path is where "does this order type
    have what it needs" gets checked, against the exchange's own filters.
    """

    client_order_id: ClientOrderId
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: Decimal
    status: OrderStatus = OrderStatus.NEW
    price: Decimal | None = None
    stop_price: Decimal | None = None
    time_in_force: TimeInForce | None = None
    reduce_only: bool = False
    #: The exchange's own account of when this order was last updated
    #: (`updateTime`/`"T"` on the wire) — `None` only for an `Order` this
    #: app has built locally and not yet sent (`EPIC-021I` §3.1: the
    #: exchange's time, never a locally-stamped `datetime.now()`, so it
    #: matches Binance's own order history exactly).
    order_time: datetime | None = None
    #: `EPIC-028O` — the quote amount a Spot market buy spends
    #: (`quoteOrderQty`). When set, the Spot mapper sends it instead of
    #: `quantity`, which then holds the preview's estimate of what it buys;
    #: Futures has no such parameter and refuses it.
    quote_quantity: Decimal | None = None
    #: `EPIC-039L` — a Futures `STOP_MARKET`/`TAKE_PROFIT_MARKET` that closes the whole
    #: position of the symbol when it triggers (Binance `closePosition=true`). It has no
    #: quantity (`quantity` is zero) and is never `reduce_only`: the exchange refuses both
    #: beside it, so the mapper sends neither.
    close_position: bool = False
    #: `EPIC-039L` — the price a conditional order triggers on; the last price unless the
    #: caller chose otherwise (`WorkingType`).
    working_type: WorkingType = WorkingType.LAST_PRICE
    #: `EPIC-049D` — the cumulative base quantity the exchange reports as filled (`executedQty`),
    #: zero where the payload carries none (a locally built order, a conditional order). A status
    #: read of an order that filled in part, expired or was cancelled needs it: the status alone
    #: cannot tell "ended with nothing" from "ended holding a position" (probe R5). Only the REST
    #: payload mappers fill it: an order built from a user-stream update leaves it zero, so such an
    #: order must never feed a decision that reads it (the held-entry check reads by client id).
    executed_quantity: Decimal = Decimal(0)
