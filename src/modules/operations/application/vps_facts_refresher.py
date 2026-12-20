"""`EPIC-047H` — scheduled, ceiling-bounded reads. Threads: worker calls `step()`; poller calls `request()` (drops `_state.lock` for `targets()`); publisher reads immutable `queue_view()` under `_state.lock`."""

from __future__ import annotations

import logging
from collections.abc import Callable

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_read_refresh import (
    IBotReadRefresh,
    RefreshOutcome,
    RefreshTarget,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_budget import (
    VenueBudget,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_costs import (
    UNMEASURED_KINDS,
    ReadKind,
    measured_weight,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_order import (
    QueueSnapshotInput,
    build_refresh_queue_view,
    empty_queue_view,
    ordered_ready_jobs,
    round_of_slot,
    sleep_until_next_due,
    slot_spacing_s,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_report import (
    RefreshReport,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_work import (
    ASKED_ROUND,
    ASKED_STATIC_MIN_S,
    BETWEEN_READS_S,
    CANDLES_EVERY_S,
    IDLE_S,
    SCOPE_OF,
    SLOW_KINDS,
    STARTUP_GRACE_S,
    STATIC_EVERY_S,
    Job,
    Meters,
    Read,
    Slot,
    State,
    VenueDues,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.i_facts_refresh_requests import (
    ON_DEMAND_MIN_INTERVAL_S,
    IFactsRefreshRequests,
    RefreshRequestAnswer,
    RefreshRequestVerdict,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.refresh_queue_document import (
    RefreshQueueView,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.vps_feed_settings import (
    VpsFeedSettings,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_weight_meter import (
    IVenueWeightMeter,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

logger = logging.getLogger("App.Operations.VpsRefresh")
_READ_RAISED = "the read raised"


class FactsRefresher(IFactsRefreshRequests):
    def __init__(
        self,
        source: IBotReadRefresh,
        meters: Meters,
        settings: VpsFeedSettings,
        clock: Callable[[], float],
        wall: Callable[[], float],
        wake: Callable[[], None] = lambda: None,
    ) -> None:
        """@param clock Monotonic seconds. @param wall Epoch seconds, for the minute the gate closes to.
        @param wake Asked when a request is queued, so the worker does not sleep through it."""
        self._source = source
        self._meters = meters
        self._settings = settings
        self._clock = clock
        self._wall = wall
        self._wake = wake
        self._state = State()
        self._slots: dict[str, Slot] = {}
        # Asked-for rounds, targets, last candle sync per symbol, and deferred slow reads.
        self._asked: dict[str, list[ReadKind]] = {}
        self._targets: dict[str, RefreshTarget] = {}
        self._candles_at: dict[tuple[TradingVenue, str], float] = {}
        self._deferred: dict[tuple[str, bool], float] = {}
        self._budgets: dict[TradingVenue, VenueBudget] = {}
        self._venue_limits: dict[TradingVenue, int] = {}
        self._held_reasons: dict[TradingVenue, str] = {}
        self._static_due: dict[TradingVenue, float] = {}
        self._account_due = VenueDues()
        self._report = RefreshReport(settings.ceiling_pct)
        self._queue_snapshot: RefreshQueueView = empty_queue_view(settings)

    def queue_view(self) -> RefreshQueueView:
        with self._state.lock:
            return self._queue_snapshot

    # -- the requesting thread -------------------------------------------------------------

    def request(self, bot_id: str) -> RefreshRequestAnswer:
        if not self._settings.refresh_enabled:
            return RefreshRequestAnswer(RefreshRequestVerdict.OFF)
        with self._state.lock:
            unknown = bot_id not in self._state.known
        # Ask the store directly rather than refusing a bot added since the worker's last step (BUG-282).
        if unknown and not any(
            target.bot_id == bot_id for target in self._source.targets()
        ):
            return RefreshRequestAnswer(RefreshRequestVerdict.UNKNOWN_BOT)
        with self._state.lock:
            last = self._state.last_read.get(bot_id)
            if (
                last is not None
                and self._clock() - last.at_s < ON_DEMAND_MIN_INTERVAL_S
            ):
                return RefreshRequestAnswer(
                    RefreshRequestVerdict.ALREADY_FRESH, last.read_at
                )
            if bot_id not in self._state.pending:
                self._state.pending.append(bot_id)
        self._wake()
        return RefreshRequestAnswer(
            RefreshRequestVerdict.QUEUED, None if last is None else last.read_at
        )

    # -- the worker --------------------------------------------------------------------------

    def step(self) -> float:
        """At most one read; the seconds to sleep before the next step."""
        now = self._clock()
        if not self._settings.refresh_enabled:
            return IDLE_S
        targets = {target.bot_id: target for target in self._source.targets()}
        self._targets = targets
        self._sync(targets, now)
        job = self._next_job(targets, now)
        sleep_s = (
            self._sleep_until_next_due(now) if job is None else self._attempt(job, now)
        )
        view = build_refresh_queue_view(self._snap(self._clock()))
        with self._state.lock:
            self._queue_snapshot = view
        return sleep_s

    def _sync(self, targets: dict[str, RefreshTarget], now: float) -> None:
        with self._state.lock:
            self._state.known = dict(targets)
            self._state.pending = [b for b in self._state.pending if b in targets]
        self._report.sync_bots(set(targets.keys()))
        for gone in self._asked.keys() - targets.keys():
            del self._asked[gone]
        exposed = [t for t in targets.values() if t.exposure]
        for gone in self._slots.keys() - {t.bot_id for t in exposed}:
            del self._slots[gone]
            self._report.forget(gone)
        newcomers = [t for t in exposed if t.bot_id not in self._slots]
        spacing = self._spacing(len(exposed))
        for index, target in enumerate(newcomers):
            self._slots[target.bot_id] = Slot(now + STARTUP_GRACE_S + index * spacing)
        for venue in {t.venue for t in exposed} | set(self._source.venues()):
            self._static_due.setdefault(venue, now + STARTUP_GRACE_S)
        self._account_due.track(targets.values(), now + STARTUP_GRACE_S)

    def _next_job(self, targets: dict[str, RefreshTarget], now: float) -> Job | None:
        self._take_requests(now)
        job = self._candidate(targets, now)
        while job is not None and self._candles_are_recent(job, now):
            self._advance_over(job, now)
            job = self._candidate(targets, now)
        return job

    def _candidate(self, targets: dict[str, RefreshTarget], now: float) -> Job | None:
        jobs = ordered_ready_jobs(
            targets=targets,
            asked=self._asked,
            slots=self._slots,
            static_due=self._static_due,
            account_due=self._account_due,
            is_ready=lambda b, v, a: self._ready(b, v, now, asked=a),
            is_venue_free=lambda v: self._venue_free(v, now),
            now=now,
            round_of=self._round_of,
        )
        if not jobs:
            return None
        first = jobs[0]
        if first.bot_id and not first.asked and not self._slots[first.bot_id].queue:
            self._slots[first.bot_id].queue = self._round_of(self._slots[first.bot_id])
        return first

    def _take_requests(self, now: float) -> None:
        with self._state.lock:
            asked, self._state.pending = self._state.pending, []
        for bot_id in asked:
            if bot_id not in self._asked:
                self._asked[bot_id] = list(ASKED_ROUND)
                self._report.start_asked(bot_id, now)
            self._ask_for_the_rules(self._targets[bot_id].venue, now)
            self._account_due.done(self._targets[bot_id].venue, now)

    def _ask_for_the_rules(self, venue: TradingVenue, now: float) -> None:
        """Bring the venue's static read forward unless one ran within `ASKED_STATIC_MIN_S` (`BUG-281`)."""
        due = self._static_due.get(venue)
        if due is None or (
            due > now and due - STATIC_EVERY_S <= now - ASKED_STATIC_MIN_S
        ):
            self._static_due[venue] = now

    def _round_of(self, slot: Slot) -> list[ReadKind]:
        return round_of_slot(slot, self._settings.fills_every_rounds)

    def _ready(
        self, bot_id: str, venue: TradingVenue, now: float, *, asked: bool
    ) -> bool:
        deferred = self._deferred.get((bot_id, asked), 0.0)
        return self._venue_free(venue, now) and now >= deferred

    def _venue_free(self, venue: TradingVenue, now: float) -> bool:
        return now >= self._budget(venue).held_until

    def _budget(self, venue: TradingVenue) -> VenueBudget:
        if venue not in self._budgets:
            self._budgets[venue] = VenueBudget(self._settings.ceiling_pct)
        return self._budgets[venue]

    def _attempt(self, job: Job, now: float) -> float:
        meter = self._meters(job.venue)
        if meter is None:
            self._hold_unmeasured(job.venue, now)
            return IDLE_S
        reading = meter.read()
        self._venue_limits[job.venue] = reading.limit
        budget = self._budget(job.venue)
        verdict = budget.judge(job.kind, reading, now, self._wall())
        if not verdict.may_go:
            if job.asked:
                self._report.note_asked_wait(
                    job.bot_id, job.kind.value, verdict.wait_s, verdict.reason
                )
            if verdict.reason == "ceiling" and job.kind in SLOW_KINDS:
                self._deferred[(job.bot_id, job.asked)] = now + verdict.wait_s
                return BETWEEN_READS_S
            if verdict.reason == "too_dear":
                budget.reprobe(job.kind, now)
            self._hold(job.venue, verdict.wait_s, verdict.reason, now)
            return min(verdict.wait_s, IDLE_S)
        self._read(job, meter, now)
        return BETWEEN_READS_S

    def _read(
        self,
        job: Job,
        meter: IVenueWeightMeter,
        now: float,
    ) -> None:
        budget = self._budget(job.venue)
        before = meter.read()
        outcome = self._do_charged(job)
        after = meter.read()
        planned = budget.costs.expected(job.kind)
        measured = job.kind not in UNMEASURED_KINDS
        cost = planned if not measured else measured_weight(before, after, planned)
        budget.ledger.charge(cost, self._clock())
        budget.costs.observe(job.kind, cost)
        self._held_reasons[job.venue] = "hold"
        budget.pace(cost, after, self._clock())
        finished_at = self._clock()
        self._report.spent(cost, now_s=finished_at)
        if outcome.read_at is None and not after.routine_open:
            self._hold(
                job.venue,
                budget.judge(job.kind, after, now, self._wall()).wait_s,
                "gate",
                now,
            )
            return
        if job.asked:
            self._report.note_asked_read(
                job.bot_id, job.kind.value, finished_at, cost, measured=measured
            )
        self._deferred.pop((job.bot_id, job.asked), None)
        self._settle(job, outcome, now)

    def _do_charged(self, job: Job) -> RefreshOutcome:
        """A raising read still spent weight: return a failed outcome so it is charged and paced."""
        try:
            return self._do(job)
        except Exception as failure:  # noqa: BLE001 - the seam to the exchange reads: a raise is a word, and the weight spent is still charged
            # the exception's words may carry what a key store or a URL said: DEBUG only; the report logs the cause once
            logger.debug(
                "a %s read of %s raised: %s",
                job.kind.value,
                job.bot_id or job.venue.value,
                failure,
            )
            return RefreshOutcome(None, _READ_RAISED)

    def _do(self, job: Job) -> RefreshOutcome:
        if job.kind is ReadKind.STATIC:
            return self._source.refresh_static(job.venue)
        if job.kind is ReadKind.ACCOUNT:
            return self._source.refresh_account(job.venue)
        return self._source.refresh(job.bot_id, SCOPE_OF[job.kind])

    def _settle(self, job: Job, outcome: RefreshOutcome, now: float) -> None:
        key = job.bot_id or job.venue.value
        if job.kind is ReadKind.STATIC:
            self._static_due[job.venue] = now + STATIC_EVERY_S
        elif job.kind is ReadKind.ACCOUNT:
            every = self._settings.account_every_s(job.venue)
            self._account_due.done(job.venue, now + every)
        else:
            self._advance(job, outcome, now)
        if job.kind is ReadKind.CANDLES and outcome.read_at is not None:
            self._candles_at[(job.venue, self._targets[job.bot_id].symbol)] = now
        if job.kind is ReadKind.FACTS and outcome.read_at is not None:
            with self._state.lock:
                self._state.last_read[job.bot_id] = Read(self._clock(), outcome.read_at)
        self._report.read(key, job.kind.value, outcome.problem, outcome.read_at)

    def _advance(self, job: Job, outcome: RefreshOutcome, now: float) -> None:
        """The read is done, well or badly: the round moves on, or ends when its facts could not be read."""
        self._advance_over(
            job,
            now,
            facts_failed=job.kind is ReadKind.FACTS and outcome.read_at is None,
        )

    def _advance_over(
        self, job: Job, now: float, *, facts_failed: bool = False
    ) -> None:
        asked = self._asked.get(job.bot_id) if job.asked else None
        queue = asked if asked is not None else self._slots[job.bot_id].queue
        queue.pop(0)
        if facts_failed:
            queue.clear()
        if queue:
            return
        if asked is not None:
            del self._asked[job.bot_id]
            self._report.finish_asked(
                job.bot_id, self._clock(), facts_failed=facts_failed
            )
            return
        slot = self._slots[job.bot_id]
        slot.due_s = now + self._settings.refresh_interval_s
        if not facts_failed:
            slot.rounds += 1

    def _candles_are_recent(self, job: Job, now: float) -> bool:
        if job.kind is not ReadKind.CANDLES:
            return False
        last = self._candles_at.get((job.venue, self._targets[job.bot_id].symbol))
        return last is not None and now - last < CANDLES_EVERY_S

    def _hold(
        self, venue: TradingVenue, wait_s: float, reason: str, now: float
    ) -> None:
        self._held_reasons[venue] = reason
        self._budget(venue).hold(wait_s, now)
        self._report.held(venue, wait_s, reason)

    def _snap(self, now: float) -> QueueSnapshotInput:
        return QueueSnapshotInput(
            self._settings,
            dict(self._targets),
            dict(self._asked),
            dict(self._slots),
            dict(self._static_due),
            self._account_due,
            dict(self._deferred),
            dict(self._budgets),
            dict(self._venue_limits),
            dict(self._held_reasons),
            now,
            self._wall(),
        )

    def _hold_unmeasured(self, venue: TradingVenue, now: float) -> None:
        self._report.unmeasured(venue)
        self._hold(venue, IDLE_S * 12, "unmeasured", now)

    def _spacing(self, count: int) -> float:
        return slot_spacing_s(self._settings.refresh_interval_s, count)

    def _sleep_until_next_due(self, now: float) -> float:
        return sleep_until_next_due(
            now, self._slots, self._static_due, self._account_due, self._deferred
        )
