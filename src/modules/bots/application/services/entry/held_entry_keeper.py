"""`EPIC-049D` — the keeper of one bot's held entry order (decision §4.1, D7–D10, D12, D23).

It arms the order (record, then send), reads it by client id on a cadence and when the stream
prompts it, and carries out what `held_entry_verdict` answers. Kind-neutral, touched only on the
bot's worker. Delivered dark: no production kind returns an intent. The fill path, the restart and
Stop are `EPIC-049E`; here a fill is recorded and told, not turned into a ladder.

**H1.** While `blocks_the_sampled_gate` is true the sampled entry gate stays off: a record that is
live, filled, or ended holding a quantity owns the entry; only a record that is gone gives it back.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_outcomes import (
    after_end_holding,
    after_fill,
    after_partial_fill,
    beats_between_reads,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.entry.held_entry_reading import (
    evidence_of,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_intent import (
    HeldEntryIntent,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryEndCause,
    HeldEntryRecord,
    HeldEntryTiming,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_exchange import (
    CancelAnswer,
    IHeldEntryExchange,
    PlaceAnswer,
    ReadKind,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_host import (
    HeldEntryNotice,
    HeldEntryNoticeKind,
    IHeldEntryHost,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryEvent,
    HeldEntryState,
    is_terminal,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_verdict import (
    HeldEntryAction,
    HeldEntryEvidence,
    held_entry_verdict,
    stream_event,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

logger = logging.getLogger("App.Bots.HeldEntry")


_S = HeldEntryState
_A = HeldEntryAction
_Handler = Callable[[HeldEntryRecord, HeldEntryEvidence], None]


class HeldEntryKeeper:
    """Holds one bot's entry order on the exchange and keeps checking that it is still there."""

    def __init__(
        self,
        exchange: IHeldEntryExchange,
        host: IHeldEntryHost,
        timing: HeldEntryTiming | None = None,
    ) -> None:
        self._exchange = exchange
        self._host = host
        self._timing = timing or HeldEntryTiming()
        self._record: HeldEntryRecord | None = host.load_record()
        self._intent: HeldEntryIntent | None = None
        self._beats = 0
        self._unknown_told: str | None = None

    @property
    def record(self) -> HeldEntryRecord | None:
        return self._record

    @property
    def is_live(self) -> bool:
        """An order may still stand on the exchange: the record exists and is not terminal."""
        return self._record is not None and not is_terminal(self._record.state)

    @property
    def blocks_the_sampled_gate(self) -> bool:
        """H1: the record owns the entry, so the sampled gate must not open a second one."""
        record = self._record
        if record is None:
            return False
        if not is_terminal(record.state):
            return True
        return record.state is _S.FILLED or record.executed > 0

    def attach(self, intent: HeldEntryIntent) -> None:
        """Give a restored record the intent its order was sent from (a resend or a replacement
        needs the side)."""
        self._intent = intent

    def arm(self, intent: HeldEntryIntent) -> bool:
        """Save the record, then send the order. Answers whether an order may now stand."""
        if self.blocks_the_sampled_gate:
            return self.is_live
        self._intent = intent
        now = self._host.now()
        client_id = self._host.new_client_order_id()
        record = HeldEntryRecord(
            client_order_id=client_id,
            episode_ids=(client_id,),
            price=intent.price,
            quantity=intent.quantity,
            sent_at=now,
            placed_at=now,
        )
        if not self._save(record):
            # Record, then send (D7): an order must not stand on a record only memory holds.
            self.release()
            self._host.tell(
                HeldEntryNotice(
                    HeldEntryNoticeKind.FELL_BACK_REFUSED,
                    "the record could not be saved",
                )
            )
            return False
        self._send(record, intent, resend=False)
        return self.is_live

    def on_prompt(self) -> None:
        """The stream mentioned the order, in a way that carries no status (a fill report, an end
        report): ask the exchange now, and let the answer decide (decision D9)."""
        record = self._record
        if record is not None and not is_terminal(record.state):
            self._read_and_carry_out()

    def on_beat(self) -> None:
        """One beat of the bot's price watch: read the order when it is due."""
        record = self._record
        if record is None or is_terminal(record.state):
            self._beats = 0
            return
        self._beats += 1
        if self._beats >= beats_between_reads(record, self._timing):
            self._beats = 0
            self._read_and_carry_out()

    def cancel(self) -> None:
        """Ask for the cancel (a Stop, a switch-off): the record is `ENDING` before it is sent,
        and the order is read afterwards, whatever the cancel answered (R6)."""
        record = self._record
        if record is None or is_terminal(record.state):
            return
        if self._save(record.moved(HeldEntryEvent.CANCEL_ASKED)):
            self._cancel_and_read()

    def _read_and_carry_out(self) -> None:
        record = self._record
        if record is None:
            return
        reading = self._exchange.read(record.client_order_id)
        self._carry_out(evidence_of(reading))
        kept = self._record
        if kept is not None:
            # After the verdict: it counts this read as the Nth of the streak itself.
            self._save(
                kept.read_unread()
                if reading.kind is ReadKind.UNREAD
                else kept.read_answered()
            )

    def _carry_out(self, evidence: HeldEntryEvidence) -> None:
        record = self._record
        if record is None:
            return
        now = self._host.now()
        action = held_entry_verdict(record, evidence, now, self._timing)
        logger.debug(
            "Bot entry: %s -> %s [held-entry-verdict]",
            evidence.kind.value,
            action.value,
        )
        handler = self._handlers().get(action)
        if handler is not None:
            handler(record, evidence)

    def _handlers(self) -> dict[HeldEntryAction, _Handler]:
        return {
            _A.ADOPT_RESTING: self._adopt_resting,
            _A.ADOPT_PARTIAL: self._book_partial,
            _A.BOOK_PARTIAL: self._book_partial,
            _A.FILL: self._fill,
            _A.HOLD_WHAT_FILLED: self._hold_what_filled,
            _A.READ_AGAIN: self._read_again,
            _A.RESEND_SAME_ID: self._resend,
            _A.REPLACE: self._replace,
            _A.FALL_BACK: self._fall_back_spent,
            _A.FALL_BACK_NOT_REPLACED: self._fall_back_cancelled,
            _A.RETRY_CANCEL: self._retry_cancel,
            _A.END_NOTHING_FILLED: self._end_nothing_filled,
            _A.READ_TRADES_FIRST: self._read_trades,
            _A.CANCEL_AND_REREAD: self._cancel_and_reread,
            _A.HALT_ENTRY_UNKNOWN: lambda record, _: self._tell_unknown_once(record),
            _A.ALERT_UNREAD: self._notice(HeldEntryNoticeKind.CANNOT_VERIFY),
        }

    def _adopt_resting(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        self._save(record.acknowledged_at(self._host.now()))

    def _book_partial(
        self, record: HeldEntryRecord, evidence: HeldEntryEvidence
    ) -> None:
        booked, notice = after_partial_fill(record, evidence.executed, self._host.now())
        self._save(booked)
        self._tell(notice)

    def _fill(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        filled, notice = after_fill(record)
        self._save(filled)
        self._tell(notice)

    def _hold_what_filled(
        self, record: HeldEntryRecord, evidence: HeldEntryEvidence
    ) -> None:
        ended, notice = after_end_holding(record, evidence.status, evidence.executed)
        self._save(ended)
        self._tell(notice)

    def _tell(self, notice: HeldEntryNotice | None) -> None:
        if notice is not None:
            self._host.tell(notice)

    def _read_again(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        self._save(record.read_none_after_window())

    def _resend(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        intent = self._intent
        if intent is None:
            self._tell_unknown_once(record)
            return
        resent = record.resent(self._host.now())
        if self._save(resent):
            self._send(resent, intent, resend=True)

    def _replace(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        intent = self._intent
        if intent is None:
            self._tell_unknown_once(record)
            return
        if not self._host.replacement_allowed():
            self._fall_back(HeldEntryNoticeKind.FELL_BACK_ENDED)
            return
        replacement = record.replaced_by(
            self._host.new_client_order_id(), self._host.now()
        )
        if not self._save(replacement):
            return
        self._host.tell(
            HeldEntryNotice(HeldEntryNoticeKind.REPLACED, replacement.client_order_id)
        )
        self._send(replacement, intent, resend=False)

    def _tell_unknown_once(self, record: HeldEntryRecord) -> None:
        """An order that may still stand and that the bot cannot act on (no intent to resend or
        replace it from, or the search for it ended): said once per record, never every beat."""
        if self._unknown_told != record.client_order_id:
            self._unknown_told = record.client_order_id
            self._host.tell(
                HeldEntryNotice(
                    HeldEntryNoticeKind.ENTRY_UNKNOWN, record.client_order_id
                )
            )

    def _fall_back_spent(
        self, record: HeldEntryRecord, evidence: HeldEntryEvidence
    ) -> None:
        """The bound of D7 or D10 is spent: the resends of a lost answer (nothing found), or the
        replacements of an order the exchange ended."""
        kind = (
            HeldEntryNoticeKind.FELL_BACK_RESENDS_SPENT
            if evidence.status is None
            else HeldEntryNoticeKind.FELL_BACK_ENDED
        )
        self._fall_back(kind)

    def _fall_back_cancelled(
        self, record: HeldEntryRecord, _: HeldEntryEvidence
    ) -> None:
        kind = HeldEntryNoticeKind.FELL_BACK_CANCELLED_BY_OTHERS
        self._fall_back(kind)

    def _retry_cancel(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        """The cancel did not end the order: ask again, once. The read is the next beat's, so a
        cancel that never works cannot become a burst of requests."""
        self._exchange.cancel(record.client_order_id)

    def _end_nothing_filled(
        self, record: HeldEntryRecord, _: HeldEntryEvidence
    ) -> None:
        self._save(record.ended(HeldEntryEndCause.BOT_CANCELLED))
        self.release()

    def _read_trades(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        traded = self._exchange.traded_quantity(record.client_order_id, record.sent_at)
        if traded is None:
            return
        if traded >= record.quantity:
            self._fill(record, stream_event(OrderStatus.FILLED, traded))
        elif traded > 0:
            self._hold_what_filled(record, stream_event(OrderStatus.CANCELED, traded))
        else:
            self._save(record.reconstruction_done())

    def _cancel_and_reread(self, record: HeldEntryRecord, _: HeldEntryEvidence) -> None:
        if self._save(record.moved(HeldEntryEvent.CANCEL_ASKED)):
            self._cancel_and_read()

    def _notice(self, kind: HeldEntryNoticeKind) -> _Handler:
        """A handler that only tells the owner `kind` (the bot's halt for it is `EPIC-049E`)."""
        return lambda record, _: self._host.tell(
            HeldEntryNotice(kind, record.client_order_id)
        )

    # --- the exchange -----------------------------------------------------------------

    def _send(
        self, record: HeldEntryRecord, intent: HeldEntryIntent, *, resend: bool
    ) -> None:
        result = self._exchange.place(record.client_order_id, intent)
        if result.answer is PlaceAnswer.PLACED:
            self._save(record.acknowledged_at(self._host.now()))
        elif result.answer is PlaceAnswer.UNANSWERED:
            logger.warning(
                "Bot entry: the answer to %s was lost; the order is read, never resent blind "
                "[held-entry-unanswered]",
                record.client_order_id,
            )
        elif result.answer is PlaceAnswer.RATE_LIMITED:
            if not resend:
                self._fall_back(HeldEntryNoticeKind.FELL_BACK_REFUSED)
        elif resend:
            self._read_after_a_refused_resend()
        else:
            self._fall_back(HeldEntryNoticeKind.FELL_BACK_REFUSED, result.detail)

    def _read_after_a_refused_resend(self) -> None:
        """A resend the exchange refused is most likely a duplicate: the first order stands, and
        a read says so (R2: `-2010` on Spot, `-4116` on Futures); anything else falls back."""
        record = self._record
        if record is None:
            return
        reading = self._exchange.read(record.client_order_id)
        if reading.kind is ReadKind.FOUND:
            self._carry_out(evidence_of(reading))
        elif reading.kind is ReadKind.ABSENT:
            self._fall_back(HeldEntryNoticeKind.FELL_BACK_REFUSED)

    def _cancel_and_read(self) -> None:
        record = self._record
        if record is None:
            return
        answer = self._exchange.cancel(record.client_order_id)
        logger.info(
            "Bot entry: cancel of %s answered %s; the order is read [held-entry-cancel]",
            record.client_order_id,
            answer.value,
        )
        if answer is CancelAnswer.UNANSWERED:
            return
        self._read_and_carry_out()

    # --- the record -------------------------------------------------------------------

    def _fall_back(self, kind: HeldEntryNoticeKind, detail: str = "") -> None:
        """The order is proven gone with nothing filled: the record is dropped, the sampled gate
        is back, and the owner is told once."""
        logger.warning(
            "Bot entry: falling back to the sampled gate, %s [held-entry-fallback]",
            kind.value,
        )
        self._host.tell(HeldEntryNotice(kind, detail))
        self.release()

    def release(self) -> None:
        """Drop the record: the order is proven gone with nothing filled, or the bot took over
        what it bought."""
        self._record = None
        self._host.save_record(None)

    def _save(self, record: HeldEntryRecord) -> bool:
        """Keep the record in memory and in the store; answers whether the store took it."""
        self._record = record
        return self._host.save_record(record)
