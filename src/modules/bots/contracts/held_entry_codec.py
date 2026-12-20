"""`EPIC-049C` — a held-entry record as the store keeps it (decision D4, D15).

Kind-neutral: a kind stores the record under one optional key of its own runtime and calls these
two functions, so the second kind to hold an entry writes no codec. Money is written as strings,
so no float ever touches a price or a quantity on the way to disk and back. A record that does
not parse raises `HeldEntryCodecError` naming the field; the kind's codec turns that into its own
error, and the executor then refuses to act on the bot rather than guess its order.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal, InvalidOperation

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryEndCause,
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_store import JsonValue
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)


class HeldEntryCodecError(ValueError):
    """A stored held-entry record that cannot be read; names the field."""


def encode_held_entry(record: HeldEntryRecord) -> dict[str, JsonValue]:
    """The record as plain JSON values."""
    return {
        "client_order_id": record.client_order_id,
        "episode_ids": list(record.episode_ids),
        "price": str(record.price),
        "quantity": str(record.quantity),
        "sent_at": record.sent_at.isoformat(),
        "state": record.state.value,
        "executed": str(record.executed),
        "resends": record.resends,
        "replacements": record.replacements,
        "placed_at": _moment_text(record.placed_at),
        "partial_since": _moment_text(record.partial_since),
        "unread_reads": record.unread_reads,
        "none_reads_after_window": record.none_reads_after_window,
        "reconstruction_tried": record.reconstruction_tried,
        "range_entered_once": record.range_entered_once,
        "end_cause": record.end_cause.value if record.end_cause else None,
    }


def decode_held_entry(data: Mapping[str, JsonValue]) -> HeldEntryRecord:
    """@raise HeldEntryCodecError A field is missing or malformed."""
    cause = data.get("end_cause")
    try:
        return HeldEntryRecord(
            client_order_id=_text(data, "client_order_id"),
            episode_ids=tuple(_text_item(item) for item in _list(data, "episode_ids")),
            price=_decimal(data, "price"),
            quantity=_decimal(data, "quantity"),
            sent_at=_moment(data, "sent_at"),
            state=_enum(HeldEntryState, data.get("state"), "state"),
            executed=_decimal(data, "executed"),
            resends=_int(data, "resends"),
            replacements=_int(data, "replacements"),
            placed_at=_optional_moment(data, "placed_at"),
            partial_since=_optional_moment(data, "partial_since"),
            unread_reads=_int(data, "unread_reads"),
            none_reads_after_window=_int(data, "none_reads_after_window"),
            reconstruction_tried=_flag(data, "reconstruction_tried"),
            range_entered_once=_flag(data, "range_entered_once"),
            end_cause=_enum(HeldEntryEndCause, cause, "end_cause")
            if cause is not None
            else None,
        )
    except ValueError as invalid:
        if isinstance(invalid, HeldEntryCodecError):
            raise
        raise HeldEntryCodecError(f"the held entry is not valid: {invalid}") from None


def _moment_text(moment: datetime | None) -> str | None:
    return None if moment is None else moment.isoformat()


def _text(data: Mapping[str, JsonValue], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str):
        raise HeldEntryCodecError(f"{field} is not text")
    return value


def _text_item(value: JsonValue) -> str:
    if not isinstance(value, str):
        raise HeldEntryCodecError("episode_ids holds a value that is not text")
    return value


def _list(data: Mapping[str, JsonValue], field: str) -> list[JsonValue]:
    value = data.get(field)
    if not isinstance(value, list):
        raise HeldEntryCodecError(f"{field} is not a list")
    return value


def _int(data: Mapping[str, JsonValue], field: str) -> int:
    value = data.get(field)
    if not isinstance(value, int) or isinstance(value, bool):
        raise HeldEntryCodecError(f"{field} is not a whole number")
    return value


def _flag(data: Mapping[str, JsonValue], field: str) -> bool:
    value = data.get(field)
    if not isinstance(value, bool):
        raise HeldEntryCodecError(f"{field} is not true or false")
    return value


def _decimal(data: Mapping[str, JsonValue], field: str) -> Decimal:
    text = _text(data, field)
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise HeldEntryCodecError(f"{field} is not a number: {text!r}") from None
    if not value.is_finite():
        raise HeldEntryCodecError(f"{field} is not a finite number: {text!r}")
    return value


def _moment(data: Mapping[str, JsonValue], field: str) -> datetime:
    text = _text(data, field)
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise HeldEntryCodecError(f"{field} is not a moment: {text!r}") from None
    if moment.tzinfo is None:
        raise HeldEntryCodecError(f"{field} is not timezone-aware: {text!r}")
    return moment


def _optional_moment(data: Mapping[str, JsonValue], field: str) -> datetime | None:
    return None if data.get(field) is None else _moment(data, field)


def _enum[E: (HeldEntryState, HeldEntryEndCause)](
    kind: type[E], value: JsonValue, field: str
) -> E:
    try:
        return kind(value)
    except ValueError:
        raise HeldEntryCodecError(
            f"{field} is not one of {kind.__name__}: {value!r}"
        ) from None
