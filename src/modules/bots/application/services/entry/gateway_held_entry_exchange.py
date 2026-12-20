"""`EPIC-049D` — the keeper's exchange, backed by the bot's order gateway (decision D7, D9).

The only adapter of `IHeldEntryExchange`: it turns the gateway's named outcomes into the keeper's
closed vocabulary and keeps "no such order" apart from "could not ask". Every read is a plain
`find_order` by client id, at the routine priority, so a closed weight gate yields `UNREAD` and
never an action (decision §5).
"""

from __future__ import annotations

import logging
from datetime import datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.orders.bot_order_gateway import (
    BotOrderGateway,
    OrderOutcome,
    OrderOutcomeKind,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_exchange import (
    CancelAnswer,
    IHeldEntryExchange,
    OrderReading,
    PlaceAnswer,
    PlaceResult,
)

logger = logging.getLogger("App.Bots.HeldEntry")


class GatewayHeldEntryExchange(IHeldEntryExchange):
    """One bot's held entry, on its venue."""

    def __init__(self, gateway: BotOrderGateway) -> None:
        self._gateway = gateway

    def place(self, client_order_id: str, intent: HeldEntryIntent) -> PlaceResult:
        outcome = self._gateway.place_limit(
            intent.side,
            intent.price,
            intent.quantity,
            saved_id=client_order_id,
        )
        return _place_result(outcome)

    def read(self, client_order_id: str) -> OrderReading:
        return self._gateway.account_reads.read_order(client_order_id)

    def cancel(self, client_order_id: str) -> CancelAnswer:
        outcome = self._gateway.cancel(client_order_id)
        if outcome.kind is OrderOutcomeKind.DONE:
            return CancelAnswer.ACCEPTED
        if outcome.kind is OrderOutcomeKind.GONE:
            return CancelAnswer.GONE
        return CancelAnswer.UNANSWERED

    def traded_quantity(self, client_order_id: str, since: datetime) -> Decimal | None:
        try:
            record = self._gateway.order_record(client_order_id, since)
        except Exception:  # converted at this seam: an unread history is `None`
            logger.exception(
                "Bot entry: the trades of %s could not be read [held-entry-trades]",
                client_order_id,
            )
            return None
        return Decimal(0) if record is None else record.executed_quantity


def _place_result(outcome: OrderOutcome) -> PlaceResult:
    """Only an answer that names a refusal is a refusal. A fault, with or without an id, may have
    reached the exchange (a transport error after the request left): the keeper reads the order by
    its saved id before it concludes anything (decision §5, unknown never acts)."""
    if outcome.kind is OrderOutcomeKind.DONE:
        return PlaceResult(PlaceAnswer.PLACED)
    if outcome.kind in (OrderOutcomeKind.RATE_LIMITED, OrderOutcomeKind.PACED):
        return PlaceResult(
            PlaceAnswer.RATE_LIMITED, outcome.detail, outcome.retry_after
        )
    if outcome.kind is OrderOutcomeKind.FAULT:
        return PlaceResult(PlaceAnswer.UNANSWERED, outcome.detail)
    return PlaceResult(PlaceAnswer.REFUSED, outcome.detail)
