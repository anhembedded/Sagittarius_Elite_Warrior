"""`EPIC-049D` — the keeper meets a send whose answer was lost, a read that could not be answered,
a vanished order and a store that fails (decision §5, D7, D9, D23; probe R2).
"""

from __future__ import annotations

import inspect

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry import (
    held_entry_keeper,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_keeper import (
    HeldEntryKeeper,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_outcomes import (
    BEAT_SECONDS,
    CHECK_EVERY_BEATS,
    UNREAD_RETRY_EVERY_BEATS,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.watches.bot_price_watch import (
    CHECK_EVERY_SECONDS,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

from .held_entry_world import (
    INTENT,
    QTY,
    ZERO,
    N,
    armed_world,
    bare_world,
    sizes,
)

S = HeldEntryState
O = OrderStatus


# --- a send whose answer was lost ----------------------------------------------------------


def test_a_lost_answer_is_read_and_never_resent_inside_the_window() -> None:
    world = bare_world()
    world.exchange.lose_next_answer = True
    world.keeper.arm(INTENT)
    assert world.keeper.record is not None and world.keeper.record.state is S.SENDING
    world.beats(1)  # 5 s: inside the 10 s window
    assert len(world.exchange.placements) == 1
    assert world.exchange.reads == 1


def test_after_the_window_two_reads_of_none_resend_the_same_id_once() -> None:
    world = bare_world()
    world.exchange.lose_next_answer = True
    world.keeper.arm(INTENT)
    saved = world.current_id
    world.beats(2)  # 10 s: first read after the window
    assert len(world.exchange.placements) == 1
    world.beats(1)  # the second read: now it resends
    assert world.exchange.placements == [saved, saved]
    assert world.keeper.record is not None and world.keeper.record.state is S.RESTING


def test_a_late_first_order_that_ended_is_not_answered_by_a_second_order() -> None:
    """The request was only in flight: it lands and the owner cancels it before any resend."""
    world = bare_world()
    world.exchange.lose_next_answer = True
    world.keeper.arm(INTENT)
    saved = world.current_id
    world.beats(2)  # window passed, one read of none
    world.exchange.deliver()
    world.exchange.end(saved, O.CANCELED)
    world.beats(1)
    assert world.exchange.placements == [saved]
    assert world.host.kinds == [N.FELL_BACK_CANCELLED_BY_OTHERS]


def test_a_resend_refused_as_a_duplicate_adopts_the_first_order() -> None:
    """The first request lands between the last read and the resend: the exchange refuses the
    duplicate (R2) and the keeper adopts the order that stands, sending no third."""
    world = bare_world()
    world.exchange.lose_next_answer = True
    world.keeper.arm(INTENT)
    saved = world.current_id
    world.beats(2)
    world.exchange.land_before_next_place = True
    world.beats(1)
    assert world.exchange.placements == [saved, saved]
    assert world.keeper.record is not None and world.keeper.record.state is S.RESTING
    assert world.host.kinds == []


def test_resends_are_bounded_then_the_bot_falls_back() -> None:
    world = bare_world()
    world.exchange.lose_next_answer = True
    world.keeper.arm(INTENT)
    for _ in range(40):
        world.exchange.lose_next_answer = True
        world.beats(1)
    assert len(world.exchange.placements) <= 3
    assert world.host.kinds.count(N.FELL_BACK_RESENDS_SPENT) <= 1


# --- unread never acts ---------------------------------------------------------------------


def test_a_read_that_could_not_be_answered_changes_nothing() -> None:
    world = armed_world()
    world.exchange.unreadable = True
    before = sizes(world)
    world.beats(CHECK_EVERY_BEATS * 3)
    assert sizes(world) == before
    assert world.keeper.record is not None and world.keeper.record.state is S.RESTING
    assert world.keeper.blocks_the_sampled_gate
    assert world.host.kinds == []


def test_the_sixth_unread_in_a_row_alerts_once_then_the_retry_is_every_thirty_minutes() -> (
    None
):
    world = armed_world()
    world.exchange.unreadable = True
    world.beats(CHECK_EVERY_BEATS * 6)
    assert world.host.kinds == [N.CANNOT_VERIFY]
    reads = world.exchange.reads
    world.beats(UNREAD_RETRY_EVERY_BEATS - 1)
    assert world.exchange.reads == reads  # nothing in the 30 minutes
    world.beats(1)
    assert world.exchange.reads == reads + 1
    assert world.host.kinds == [N.CANNOT_VERIFY, N.CANNOT_VERIFY]


def test_an_answered_read_ends_the_unread_streak() -> None:
    world = armed_world()
    world.exchange.unreadable = True
    world.beats(CHECK_EVERY_BEATS * 3)
    world.exchange.unreadable = False
    world.beats(CHECK_EVERY_BEATS)
    assert world.keeper.record is not None and world.keeper.record.unread_reads == 0


# --- a vanished order ----------------------------------------------------------------------


def test_an_acknowledged_order_that_vanishes_is_searched_cancelled_and_only_then_halted() -> (
    None
):
    world = armed_world()
    del world.exchange.orders[world.current_id]
    world.exchange.trades = ZERO
    world.beats(CHECK_EVERY_BEATS)  # none -> the trades show nothing
    assert world.keeper.record is not None and world.keeper.record.reconstruction_tried
    world.beats(CHECK_EVERY_BEATS)  # none -> cancel and read again
    assert world.exchange.cancels == 1
    world.beats(1)
    assert N.ENTRY_UNKNOWN in world.host.kinds
    assert len(world.exchange.placements) == 1


def test_a_vanished_order_that_the_trades_show_filled_is_a_fill() -> None:
    world = armed_world()
    del world.exchange.orders[world.current_id]
    world.exchange.trades = QTY
    world.beats(CHECK_EVERY_BEATS)
    assert world.keeper.record is not None and world.keeper.record.state is S.FILLED
    assert world.host.kinds == [N.FILLED]


def test_the_beat_is_the_price_watchs() -> None:
    assert BEAT_SECONDS == CHECK_EVERY_SECONDS


def test_five_waiting_bots_cost_at_most_seven_reads_a_minute() -> None:
    worlds = [armed_world() for _ in range(5)]
    for world in worlds:
        world.beats(12)  # one minute
    assert sum(world.exchange.reads for world in worlds) <= 7


def test_a_record_the_store_would_not_keep_sends_nothing() -> None:
    world = bare_world()
    world.host.store_fails = True
    assert world.keeper.arm(INTENT) is False
    assert world.exchange.placements == []
    assert world.host.kinds == [N.FELL_BACK_REFUSED]
    assert not world.keeper.blocks_the_sampled_gate


def test_a_cancel_the_store_would_not_record_is_not_asked() -> None:
    world = armed_world()
    world.host.store_fails = True
    world.keeper.cancel()
    assert world.exchange.cancels == 0


def test_a_cancel_that_never_ends_the_order_is_asked_again_once_never_in_a_burst() -> (
    None
):
    world = armed_world()
    world.exchange.cancel_leaves_it_open = True
    world.keeper.cancel()
    assert world.exchange.cancels == 2, (
        "the cancel, the read, one more cancel: no recursion"
    )
    world.beats(3)
    assert world.exchange.cancels == 5, "one more cancel per beat, after one read"


def test_a_vanished_order_is_told_once_and_then_read_every_thirty_minutes() -> None:
    world = armed_world()
    del world.exchange.orders[world.current_id]
    world.exchange.trades = ZERO
    world.beats(CHECK_EVERY_BEATS * 3)
    world.beats(200)
    assert world.host.kinds.count(N.ENTRY_UNKNOWN) == 1


def test_unread_reads_while_a_send_is_lost_are_alerted_at_the_sixth_not_every_beat() -> (
    None
):
    world = bare_world()
    world.exchange.lose_next_answer = True
    world.keeper.arm(INTENT)
    world.exchange.unreadable = True
    world.beats(40)
    assert world.host.kinds.count(N.CANNOT_VERIFY) <= 2
    assert world.exchange.reads <= 8


def test_a_restored_record_with_no_intent_says_so_once_instead_of_stalling_silently() -> (
    None
):
    world = bare_world()
    world.keeper.arm(INTENT)
    revived = HeldEntryKeeper(
        world.exchange, world.host
    )  # restored: no intent attached
    world.exchange.lose_next_answer = False
    record = revived.record
    assert record is not None
    world.host.record = record.__class__(
        client_order_id=record.client_order_id,
        episode_ids=record.episode_ids,
        price=record.price,
        quantity=record.quantity,
        sent_at=record.sent_at,
    )
    revived = HeldEntryKeeper(world.exchange, world.host)
    del world.exchange.orders[record.client_order_id]
    for _ in range(40):
        world.host.advance(5)
        revived.on_beat()
    assert world.host.kinds.count(N.ENTRY_UNKNOWN) == 1
    assert len(world.exchange.placements) == 1


def test_the_keeper_knows_no_kind() -> None:
    imports = [
        line
        for line in inspect.getsource(held_entry_keeper).splitlines()
        if line.startswith(("from ", "import "))
    ]
    assert imports and not any("grid" in line.lower() for line in imports)
