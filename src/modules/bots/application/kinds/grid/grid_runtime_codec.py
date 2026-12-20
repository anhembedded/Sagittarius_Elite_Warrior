"""`EPIC-029E` — a Grid's runtime as the store keeps it (ADR D4).

`StoredBot.runtime` is opaque JSON to everything but the kind that wrote it.
This is the Grid's reading and writing of it. Money is written as strings, so
no float ever touches a price or a quantity on the way to disk and back. A
runtime that does not parse raises `GridRuntimeCodecError` naming the field:
the executor then refuses to act on the bot rather than guess its ladder.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal, InvalidOperation

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_codec import (
    HeldEntryCodecError,
    decode_held_entry,
    encode_held_entry,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_store import JsonValue
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_level_fsm_matrix import (
    LevelState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_runtime import (
    GridReason,
    GridRuntime,
    HeldOrder,
    LevelOrder,
    RuntimeLevel,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.protective_stop import (
    ProtectiveStop,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.protective_stop_fsm_matrix import (
    ProtectiveStopState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_side import OrderSide


class GridRuntimeCodecError(ValueError):
    """A stored Grid runtime that cannot be read; names the field."""


def encode_runtime(runtime: GridRuntime) -> dict[str, JsonValue]:
    return {
        "levels": [_encode_level(level) for level in runtime.levels],
        "inventory": str(runtime.inventory),
        "cost": str(runtime.cost),
        "realised_profit": str(runtime.realised_profit),
        "completed_cycles": runtime.completed_cycles,
        "realised_total": str(runtime.realised_total),
        "start_price": _optional(runtime.start_price),
        "mark_price": _optional(runtime.mark_price),
        "mark_price_at": (
            runtime.mark_price_at.isoformat() if runtime.mark_price_at else None
        ),
        "waiting_best_price": _optional(runtime.waiting_best_price),
        "maker_fee": _optional(runtime.maker_fee),
        "unpriced_fees": runtime.unpriced_fees,
        "commissions": str(runtime.commissions),
        "funding_total": str(runtime.funding_total),
        "earlier_runs_base": str(runtime.earlier_runs_base),
        "earlier_runs_cost": str(runtime.earlier_runs_cost),
        "held": [_encode_held(held) for held in runtime.held],
        "reason": runtime.reason.value if runtime.reason else None,
        "reason_detail": runtime.reason_detail,
        "sell_base_on_stop": runtime.sell_base_on_stop,
        **_entry_side_key(runtime),
        **_protective_stops_key(runtime),
        **_held_entry_key(runtime),
    }


def decode_runtime(data: Mapping[str, JsonValue]) -> GridRuntime:
    """@raise GridRuntimeCodecError A field is missing or malformed."""
    reason = data.get("reason")
    return GridRuntime(
        levels=tuple(
            _decode_level(_mapping(item, "level")) for item in _list(data, "levels")
        ),
        inventory=_decimal(data, "inventory"),
        cost=_decimal(data, "cost"),
        realised_profit=_decimal(data, "realised_profit"),
        completed_cycles=_int(data, "completed_cycles"),
        # The earnings fields (`EPIC-035M`) are absent from a file an earlier
        # build wrote: that is "nothing known yet", not a damaged file.
        realised_total=_realised_total(data),
        start_price=_optional_decimal(data, "start_price"),
        mark_price=_optional_decimal(data, "mark_price"),
        mark_price_at=(
            _moment(data["mark_price_at"]) if data.get("mark_price_at") else None
        ),
        # Absent from a file an earlier build wrote: nothing heard while waiting (`BUG-276`).
        waiting_best_price=_optional_decimal(data, "waiting_best_price"),
        # Absent from a file an earlier build wrote: no rate recorded (`BOT-194`).
        maker_fee=_optional_decimal(data, "maker_fee"),
        unpriced_fees=_int(data, "unpriced_fees") if "unpriced_fees" in data else 0,
        # Absent from a file an earlier build wrote: nothing counted yet (`EPIC-039G`).
        commissions=_optional_decimal(data, "commissions") or Decimal(0),
        funding_total=_optional_decimal(data, "funding_total") or Decimal(0),
        # Absent from a file an earlier build wrote: nothing known (`BUG-196`).
        earlier_runs_base=_optional_decimal(data, "earlier_runs_base") or Decimal(0),
        earlier_runs_cost=_optional_decimal(data, "earlier_runs_cost") or Decimal(0),
        held=tuple(
            _decode_held(_mapping(item, "held")) for item in _list(data, "held")
        ),
        reason=_enum(GridReason, reason, "reason") if reason is not None else None,
        reason_detail=_text(data, "reason_detail"),
        sell_base_on_stop=_flag(data, "sell_base_on_stop"),
        # Absent from a file an earlier build wrote, and from every Spot and LONG one: BUY.
        entry_side=_entry_side(data),
        # Absent from a file an earlier build wrote, and from every Spot one: none standing.
        protective_stops=_protective_stops(data),
        # Absent from a file an earlier build wrote, and from every bot that holds no entry order
        # on the exchange: a sampled bot (`EPIC-049C`, decision D15).
        held_entry=_held_entry(data),
    )


def _encode_level(level: RuntimeLevel) -> dict[str, JsonValue]:
    return {
        "index": level.index,
        "price": str(level.price),
        "buy_quantity": str(level.buy_quantity),
        "state": level.state.value,
        "order": _encode_order(level.order) if level.order else None,
        "ended_at": [moment.isoformat() for moment in level.ended_at],
    }


def _encode_order(order: LevelOrder) -> dict[str, JsonValue]:
    return {
        "client_order_id": order.client_order_id,
        "side": order.side.value,
        "price": str(order.price),
        "quantity": str(order.quantity),
        "executed": str(order.executed),
        "base_fee": str(order.base_fee),
        "quote_fee": str(order.quote_fee),
        "carried_executed": str(order.carried_executed),
        "carried_base_fee": str(order.carried_base_fee),
        "paired_buy_price": _optional(order.paired_buy_price),
        "paired_buy_fee_quote": str(order.paired_buy_fee_quote),
    }


def _encode_held(held: HeldOrder) -> dict[str, JsonValue]:
    return {
        "level_index": held.level_index,
        "side": held.side.value,
        "quantity": str(held.quantity),
        "paired_buy_price": _optional(held.paired_buy_price),
        "paired_buy_fee_quote": str(held.paired_buy_fee_quote),
        "carried_executed": str(held.carried_executed),
        "carried_base_fee": str(held.carried_base_fee),
    }


def _decode_level(data: Mapping[str, JsonValue]) -> RuntimeLevel:
    order = data.get("order")
    return RuntimeLevel(
        index=_int(data, "index"),
        price=_decimal(data, "price"),
        buy_quantity=_decimal(data, "buy_quantity"),
        state=_enum(LevelState, data.get("state"), "state"),
        order=_decode_order(_mapping(order, "order")) if order is not None else None,
        ended_at=tuple(_moment(item) for item in _list(data, "ended_at")),
    )


def _decode_order(data: Mapping[str, JsonValue]) -> LevelOrder:
    return LevelOrder(
        client_order_id=_text(data, "client_order_id"),
        side=_enum(OrderSide, data.get("side"), "side"),
        price=_decimal(data, "price"),
        quantity=_decimal(data, "quantity"),
        executed=_decimal(data, "executed"),
        base_fee=_decimal(data, "base_fee"),
        quote_fee=_decimal(data, "quote_fee"),
        carried_executed=_decimal(data, "carried_executed"),
        carried_base_fee=_decimal(data, "carried_base_fee"),
        paired_buy_price=_optional_decimal(data, "paired_buy_price"),
        paired_buy_fee_quote=_decimal(data, "paired_buy_fee_quote"),
    )


def _decode_held(data: Mapping[str, JsonValue]) -> HeldOrder:
    return HeldOrder(
        level_index=_int(data, "level_index"),
        side=_enum(OrderSide, data.get("side"), "side"),
        quantity=_decimal(data, "quantity"),
        paired_buy_price=_optional_decimal(data, "paired_buy_price"),
        paired_buy_fee_quote=_decimal(data, "paired_buy_fee_quote"),
        carried_executed=_decimal(data, "carried_executed"),
        carried_base_fee=_decimal(data, "carried_base_fee"),
    )


def _realised_total(data: Mapping[str, JsonValue]) -> Decimal:
    """The total earned; for a file written before it existed, the grid profit
    already booked, a floor that keeps the total from reading below its own part."""
    stored = _optional_decimal(data, "realised_total")
    return stored if stored is not None else _decimal(data, "realised_profit")


def _entry_side_key(runtime: GridRuntime) -> dict[str, JsonValue]:
    """The entry side, written only when it is not the default, so a Spot or LONG runtime
    reads and writes exactly what it did before `EPIC-039I`."""
    if runtime.entry_side is OrderSide.BUY:
        return {}
    return {
        "entry_side": _EITHER_SIDE
        if runtime.entry_side is None
        else runtime.entry_side.value
    }


_EITHER_SIDE = "EITHER"


def _entry_side(data: Mapping[str, JsonValue]) -> OrderSide | None:
    """Absent (a Spot or LONG file, or one an earlier build wrote): BUY. `EITHER` is a NEUTRAL
    grid's, whose entries are on both sides."""
    if "entry_side" not in data:
        return OrderSide.BUY
    if data["entry_side"] == _EITHER_SIDE:
        return None
    return _enum(OrderSide, data["entry_side"], "entry_side")


def _protective_stops_key(runtime: GridRuntime) -> dict[str, JsonValue]:
    """The protective stops, written only when there are some, so a runtime that has none
    reads and writes exactly what it did before `EPIC-039L`."""
    if not runtime.protective_stops:
        return {}
    return {
        "protective_stops": [
            {
                "client_order_id": stop.client_order_id,
                "side": stop.side.value,
                "trigger_price": str(stop.trigger_price),
                "state": stop.state.value,
            }
            for stop in runtime.protective_stops
        ]
    }


def _protective_stops(data: Mapping[str, JsonValue]) -> tuple[ProtectiveStop, ...]:
    if "protective_stops" not in data:
        return ()
    return tuple(
        ProtectiveStop(
            client_order_id=_text(item, "client_order_id"),
            side=_enum(OrderSide, item.get("side"), "side"),
            trigger_price=_decimal(item, "trigger_price"),
            state=_enum(ProtectiveStopState, item.get("state"), "state"),
        )
        for item in (
            _mapping(entry, "protective stop")
            for entry in _list(data, "protective_stops")
        )
    )


def _held_entry_key(runtime: GridRuntime) -> dict[str, JsonValue]:
    """The held entry, written only when there is one, so a runtime that holds none reads and
    writes exactly what it did before `EPIC-049C`."""
    if runtime.held_entry is None:
        return {}
    return {"held_entry": encode_held_entry(runtime.held_entry)}


def _held_entry(data: Mapping[str, JsonValue]) -> HeldEntryRecord | None:
    if "held_entry" not in data:
        return None
    try:
        return decode_held_entry(_mapping(data["held_entry"], "held entry"))
    except HeldEntryCodecError as unreadable:
        raise GridRuntimeCodecError(f"held_entry: {unreadable}") from None


def _optional(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def _mapping(value: JsonValue, field: str) -> Mapping[str, JsonValue]:
    if not isinstance(value, dict):
        raise GridRuntimeCodecError(f"{field} is not an object")
    return value


def _list(data: Mapping[str, JsonValue], field: str) -> list[JsonValue]:
    value = data.get(field)
    if not isinstance(value, list):
        raise GridRuntimeCodecError(f"{field} is not a list")
    return value


def _text(data: Mapping[str, JsonValue], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str):
        raise GridRuntimeCodecError(f"{field} is not text")
    return value


def _flag(data: Mapping[str, JsonValue], field: str) -> bool:
    value = data.get(field)
    if not isinstance(value, bool):
        raise GridRuntimeCodecError(f"{field} is not true or false")
    return value


def _int(data: Mapping[str, JsonValue], field: str) -> int:
    value = data.get(field)
    if not isinstance(value, int) or isinstance(value, bool):
        raise GridRuntimeCodecError(f"{field} is not a whole number")
    return value


def _decimal(data: Mapping[str, JsonValue], field: str) -> Decimal:
    text = _text(data, field)
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise GridRuntimeCodecError(f"{field} is not a number: {text!r}") from None
    if not value.is_finite():
        raise GridRuntimeCodecError(f"{field} is not a finite number: {text!r}")
    return value


def _optional_decimal(data: Mapping[str, JsonValue], field: str) -> Decimal | None:
    return None if data.get(field) is None else _decimal(data, field)


def _moment(value: JsonValue) -> datetime:
    if not isinstance(value, str):
        raise GridRuntimeCodecError("ended_at holds a value that is not text")
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        raise GridRuntimeCodecError(f"ended_at is not a moment: {value!r}") from None
    if moment.tzinfo is None:
        raise GridRuntimeCodecError(f"ended_at is not timezone-aware: {value!r}")
    return moment


def _enum[E: (LevelState, OrderSide, GridReason, ProtectiveStopState)](
    kind: type[E], value: JsonValue, field: str
) -> E:
    try:
        return kind(value)
    except ValueError:
        raise GridRuntimeCodecError(
            f"{field} is not one of {kind.__name__}: {value!r}"
        ) from None
