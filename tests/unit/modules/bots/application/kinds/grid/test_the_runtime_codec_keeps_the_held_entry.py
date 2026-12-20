"""`EPIC-049C` — the held-entry record survives the store, and a bot without one is a sampled bot
(decision D4, D15): the key is written only when there is a record, and an old file decodes as
`None`."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.application.kinds.grid.grid_runtime_codec import (
    GridRuntimeCodecError,
    decode_runtime,
    encode_runtime,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryEndCause,
    HeldEntryRecord,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_runtime import (
    GridRuntime,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryEvent,
)

SENT = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def _record() -> HeldEntryRecord:
    first = HeldEntryRecord(
        client_order_id="SEW-abc-0000000001",
        episode_ids=("SEW-abc-0000000001",),
        price=Decimal("1346.00"),
        quantity=Decimal("0.0100"),
        sent_at=SENT,
        placed_at=SENT,
        executed=Decimal("0.0040"),
        partial_since=SENT,
        unread_reads=2,
        range_entered_once=True,
    )
    return first.moved(HeldEntryEvent.PARTIALLY_FILLED).ended(HeldEntryEndCause.EXPIRED)


def test_a_record_round_trips_equal() -> None:
    runtime = GridRuntime(levels=(), held_entry=_record())
    assert decode_runtime(encode_runtime(runtime)).held_entry == _record()


def test_a_runtime_without_a_record_writes_no_key() -> None:
    assert "held_entry" not in encode_runtime(GridRuntime(levels=()))


def test_a_file_an_earlier_build_wrote_decodes_as_a_sampled_bot() -> None:
    data = encode_runtime(GridRuntime(levels=(), held_entry=_record()))
    del data["held_entry"]
    assert decode_runtime(data).held_entry is None


def test_a_key_the_codec_does_not_know_does_not_fail_the_decode() -> None:
    data = encode_runtime(GridRuntime(levels=()))
    data["a_field_a_later_build_adds"] = "x"
    assert decode_runtime(data).held_entry is None


@pytest.mark.parametrize(
    "damage",
    [
        {"price": "not a number"},
        {"state": "flying"},
        {"sent_at": "2026-12-20T12:00:00"},
        {"episode_ids": ["another-id"]},
    ],
)
def test_a_damaged_record_is_refused_naming_the_field(
    damage: dict[str, object],
) -> None:
    data = encode_runtime(GridRuntime(levels=(), held_entry=_record()))
    held = data["held_entry"]
    assert isinstance(held, dict)
    held.update(damage)  # type: ignore[arg-type]
    with pytest.raises(GridRuntimeCodecError, match="held_entry"):
        decode_runtime(data)
