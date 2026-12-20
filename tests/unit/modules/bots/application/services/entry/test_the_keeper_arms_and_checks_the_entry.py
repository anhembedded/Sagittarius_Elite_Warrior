"""`EPIC-049D` — the keeper arms one order, reads it by client id, and never acts on what it could
not read (decision §5, D7–D10, D20, D23; probe R2, R6).

Each scenario is one thing that can happen to a resting entry. The exchange is a fake derived from
the port that behaves as the probe measured; it is evidence about the keeper's state machine and
never about Binance."""

from __future__ import annotations

import inspect

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry import (
    held_entry_keeper,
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
    HALF,
    INTENT,
    QTY,
    ZERO,
    N,
    World,
    armed_world,
    bare_world,
)

S = HeldEntryState
O = OrderStatus


def _sizes(world: World) -> tuple[int, int]:
    return len(world.exchange.placements), world.exchange.cancels


def test_arming_saves_the_record_before_it_sends_and_rests_one_order() -> None:
    world = bare_world()
    saved_before_send: list[S | None] = []
    place = world.exchange.place

    def spy(client_order_id: str, intent: object) -> object:
        record = world.host.record
        saved_before_send.append(record.state if record else None)
        return place(client_order_id, intent)  # type: ignore[arg-type]

    world.exchange.place = spy  # type: ignore[method-assign]
    assert world.keeper.arm(INTENT) is True
    assert saved_before_send == [S.SENDING]
    assert world.keeper.record is not None and world.keeper.record.state is S.RESTING
    assert len(world.exchange.placements) == 1
    assert world.keeper.blocks_the_sampled_gate


def test_an_order_the_exchange_refuses_is_not_kept_and_the_gate_is_back() -> None:
    world = bare_world()
    world.exchange.refuse_with = "Filter failure: PERCENT_PRICE_BY_SIDE"
    assert world.keeper.arm(INTENT) is False
    assert world.keeper.record is None and world.host.record is None
    assert not world.keeper.blocks_the_sampled_gate
    assert world.host.kinds == [N.FELL_BACK_REFUSED]


def test_a_second_arm_while_one_order_stands_sends_nothing() -> None:
    world = armed_world()
    world.keeper.arm(INTENT)
    assert len(world.exchange.placements) == 1


def test_a_bot_with_no_record_reads_and_sends_nothing() -> None:
    world = bare_world()
    world.beats(CHECK_EVERY_BEATS * 3)
    assert world.exchange.reads == 0 and world.exchange.placements == []
    assert not world.keeper.blocks_the_sampled_gate


def test_a_resting_order_is_read_every_forty_five_seconds_and_kept() -> None:
    world = armed_world()
    world.beats(CHECK_EVERY_BEATS * 2)
    assert world.exchange.reads == 2
    assert world.keeper.record is not None and world.keeper.record.state is S.RESTING


# --- what ends the order: the exchange, the owner -----------------------------------------


def test_an_order_cancelled_by_someone_else_is_never_replaced() -> None:
    world = armed_world()
    world.exchange.end(world.current_id, O.CANCELED)
    world.beats(CHECK_EVERY_BEATS)
    assert len(world.exchange.placements) == 1
    assert world.host.kinds == [N.FELL_BACK_CANCELLED_BY_OTHERS]
    assert world.keeper.record is None and not world.keeper.blocks_the_sampled_gate


def test_an_expiry_is_replaced_with_a_new_id_twice_then_the_bot_falls_back() -> None:
    world = armed_world()
    first = world.current_id
    ids = [first]
    for _ in range(2):
        world.exchange.end(world.current_id, O.EXPIRED)
        world.host.advance(61)
        world.beats(CHECK_EVERY_BEATS)
        ids.append(world.current_id)
    assert len(set(ids)) == 3
    assert world.host.kinds == [N.REPLACED, N.REPLACED]
    world.exchange.end(world.current_id, O.EXPIRED)
    world.host.advance(61)
    world.beats(CHECK_EVERY_BEATS)
    assert len(world.exchange.placements) == 3
    assert world.host.kinds[-1] is N.FELL_BACK_ENDED
    assert world.keeper.record is None


def test_a_replacement_is_not_sent_when_the_price_turned() -> None:
    world = armed_world()
    world.host.replacement_wanted = False
    world.exchange.end(world.current_id, O.EXPIRED)
    world.host.advance(61)
    world.beats(CHECK_EVERY_BEATS)
    assert len(world.exchange.placements) == 1
    assert world.host.kinds == [N.FELL_BACK_ENDED]


def test_an_expiry_inside_the_sixty_second_gap_falls_back_instead_of_replacing() -> (
    None
):
    world = armed_world()
    world.exchange.end(world.current_id, O.EXPIRED)
    world.beats(CHECK_EVERY_BEATS)  # 45 s after the placement
    assert len(world.exchange.placements) == 1
    assert world.host.kinds == [N.FELL_BACK_ENDED]


def test_a_partly_filled_order_that_expires_is_held_and_never_replaced() -> None:
    world = armed_world()
    world.exchange.end(world.current_id, O.EXPIRED, HALF)
    world.host.advance(120)
    world.beats(CHECK_EVERY_BEATS)
    assert len(world.exchange.placements) == 1
    assert N.ENDED_HOLDING in world.host.kinds
    assert world.keeper.blocks_the_sampled_gate


# --- a fill, however it is learned ---------------------------------------------------------


def test_a_filled_order_is_never_placed_again_whatever_the_open_list_says() -> None:
    world = armed_world()
    world.exchange.end(world.current_id, O.FILLED, QTY)
    world.beats(CHECK_EVERY_BEATS)
    assert len(world.exchange.placements) == 1
    assert world.host.kinds == [N.FILLED]
    assert world.keeper.record is not None and world.keeper.record.state is S.FILLED
    assert world.keeper.blocks_the_sampled_gate


def test_a_cancel_that_loses_the_race_to_a_fill_is_a_fill_not_a_cancel() -> None:
    world = armed_world()
    world.exchange.fill_before_cancel = True
    world.keeper.cancel()
    assert world.exchange.cancels == 1
    assert world.keeper.record is not None and world.keeper.record.state is S.FILLED
    assert world.host.kinds == [N.FILLED]
    assert len(world.exchange.placements) == 1


def test_a_cancel_the_exchange_accepts_ends_the_entry_with_nothing_filled() -> None:
    world = armed_world()
    world.keeper.cancel()
    assert world.keeper.record is None
    assert not world.keeper.blocks_the_sampled_gate


def test_the_stream_books_a_partial_fill_once() -> None:
    world = armed_world()
    world.keeper.on_stream_event(world.current_id, O.PARTIALLY_FILLED, HALF)
    world.keeper.on_stream_event(world.current_id, O.PARTIALLY_FILLED, HALF)
    assert world.keeper.record is not None
    assert (
        world.keeper.record.state is S.PARTIAL and world.keeper.record.executed == HALF
    )
    assert world.host.kinds == [N.PARTIAL_FILL]


def test_a_stream_event_for_an_id_that_is_not_the_bots_is_ignored() -> None:
    world = armed_world()
    world.keeper.on_stream_event("SEW-zzzzzz-0000000000", O.FILLED, QTY)
    assert world.keeper.record is not None and world.keeper.record.state is S.RESTING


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
    before = _sizes(world)
    world.beats(CHECK_EVERY_BEATS * 3)
    assert _sizes(world) == before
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


def test_the_keeper_knows_no_kind() -> None:
    imports = [
        line
        for line in inspect.getsource(held_entry_keeper).splitlines()
        if line.startswith(("from ", "import "))
    ]
    assert imports and not any("grid" in line.lower() for line in imports)
