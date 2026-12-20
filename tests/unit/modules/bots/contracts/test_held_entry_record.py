"""`EPIC-049C` — the held-entry record keeps its episode, never loses what executed, and its
resend window is the exchange's `recvWindow` plus the margin (decision D7, review round 1)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryEndCause,
    HeldEntryRecord,
    HeldEntryTiming,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryEvent,
    HeldEntryState,
    InvalidHeldEntryTransitionError,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.binance_endpoints import (
    SIGNED_REQUEST_RECV_WINDOW_MS,
)

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def _record(**changes: object) -> HeldEntryRecord:
    values: dict[str, object] = {
        "client_order_id": "SEW-abc-0000000001",
        "episode_ids": ("SEW-abc-0000000001",),
        "price": Decimal("1346.00"),
        "quantity": Decimal("0.0100"),
        "sent_at": NOW,
    }
    values.update(changes)
    return HeldEntryRecord(**values)  # type: ignore[arg-type]


def test_the_resend_window_is_the_exchanges_recv_window_plus_a_five_second_margin() -> (
    None
):
    expected = timedelta(milliseconds=SIGNED_REQUEST_RECV_WINDOW_MS) + timedelta(
        seconds=5
    )
    assert HeldEntryTiming().resend_after == expected


def test_a_new_record_is_sending_with_nothing_executed() -> None:
    record = _record()
    assert record.state is HeldEntryState.SENDING
    assert record.executed == 0


def test_moved_follows_the_table_and_refuses_what_it_does_not_declare() -> None:
    assert _record().moved(HeldEntryEvent.ACKNOWLEDGED).state is HeldEntryState.RESTING
    done = _record().moved(HeldEntryEvent.FILLED)
    with pytest.raises(InvalidHeldEntryTransitionError):
        done.moved(HeldEntryEvent.ACKNOWLEDGED)


def test_the_executed_quantity_only_grows_and_never_passes_the_order() -> None:
    record = _record().with_executed(Decimal("0.0040"))
    assert record.with_executed(Decimal("0.0010")).executed == Decimal("0.0040")
    assert record.with_executed(Decimal(5)).executed == Decimal("0.0100")


def test_a_record_whose_current_id_is_not_in_its_episode_is_refused() -> None:
    with pytest.raises(ValueError):
        _record(episode_ids=("SEW-abc-other",))


def test_ending_the_record_names_the_cause() -> None:
    record = (
        _record().moved(HeldEntryEvent.ACKNOWLEDGED).ended(HeldEntryEndCause.EXPIRED)
    )
    assert record.state is HeldEntryState.ENDED
    assert record.end_cause is HeldEntryEndCause.EXPIRED


def test_a_replacement_is_a_new_id_that_keeps_the_episode_and_counts_itself() -> None:
    later = NOW + timedelta(seconds=90)
    replacement = _record(replacements=1).replaced_by("SEW-abc-0000000002", later)
    assert replacement.client_order_id == "SEW-abc-0000000002"
    assert replacement.episode_ids == ("SEW-abc-0000000001", "SEW-abc-0000000002")
    assert replacement.replacements == 2
    assert replacement.state is HeldEntryState.SENDING
    assert replacement.placed_at == later and replacement.sent_at == later
    assert replacement.executed == 0


def test_a_resend_keeps_the_id_and_starts_the_window_again() -> None:
    later = NOW + timedelta(seconds=30)
    resent = _record(none_reads_after_window=2).resent(later)
    assert resent.client_order_id == "SEW-abc-0000000001"
    assert resent.resends == 1 and resent.sent_at == later
    assert resent.none_reads_after_window == 0


def test_an_answered_read_ends_the_unread_streak() -> None:
    assert _record().read_unread().read_unread().unread_reads == 2
    assert _record(unread_reads=5).read_answered().unread_reads == 0


def test_the_helpers_the_keeper_advances_the_record_with() -> None:
    later = NOW + timedelta(seconds=5)
    resting = _record(unread_reads=3).acknowledged_at(later)
    assert resting.state is HeldEntryState.RESTING
    assert resting.placed_at == later and resting.unread_reads == 0
    assert _record().read_none_after_window().none_reads_after_window == 1
    assert _record().reconstruction_done().reconstruction_tried is True


def test_an_order_that_is_seen_again_starts_the_search_over() -> None:
    lost = _record(
        unread_reads=2, none_reads_after_window=1, reconstruction_tried=True
    ).order_seen()
    assert (lost.unread_reads, lost.none_reads_after_window) == (0, 0)
    assert lost.reconstruction_tried is False
