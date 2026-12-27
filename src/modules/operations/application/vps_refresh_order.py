"""`EPIC-047L` — single ordering function and bounded queue-view builder for `FactsRefresher`.

@details Both `FactsRefresher._candidate` (taking `[0]`) and the published `RefreshQueueView` (taking up
to `MAX_QUEUE_JOBS`) derive job order from `ordered_ready_jobs`, so the view can never drift from what the
worker actually reads next.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_bot_read_refresh import (
    RefreshTarget,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_budget import (
    VenueBudget,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_costs import (
    ReadKind,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_work import (
    IDLE_S,
    MIN_SPACING_S,
    Job,
    Slot,
    VenueDues,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.refresh_queue_document import (
    MAX_QUEUE_BOTS,
    MAX_QUEUE_JOBS,
    RefreshQueueBot,
    RefreshQueueCost,
    RefreshQueueJob,
    RefreshQueueSettings,
    RefreshQueueVenue,
    RefreshQueueView,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.vps_feed_settings import (
    VpsFeedSettings,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)


@dataclass(frozen=True, slots=True)
class QueueSnapshotInput:
    settings: VpsFeedSettings
    targets: dict[str, RefreshTarget]
    asked: dict[str, list[ReadKind]]
    slots: dict[str, Slot]
    static_due: dict[TradingVenue, float]
    account_due: VenueDues
    deferred: dict[tuple[str, bool], float]
    budgets: dict[TradingVenue, VenueBudget]
    limits: dict[TradingVenue, int]
    held_reasons: dict[TradingVenue, str]
    now_mono: float
    now_wall: float


def round_of_slot(slot: Slot, fills_every_rounds: int) -> list[ReadKind]:
    return (
        [ReadKind.FACTS, ReadKind.CANDLES, ReadKind.PLANNER, ReadKind.FILLS]
        if slot.rounds % fills_every_rounds == fills_every_rounds - 1
        else [ReadKind.FACTS]
    )


def slot_spacing_s(refresh_interval_s: float, count: int) -> float:
    return max(refresh_interval_s / max(count, 1), MIN_SPACING_S)


def sleep_until_next_due(
    now: float,
    slots: dict[str, Slot],
    static_due: dict[TradingVenue, float],
    account_due: VenueDues,
    deferred: dict[tuple[str, bool], float],
) -> float:
    dues = [slot.due_s for slot in slots.values()]
    dues += list(static_due.values()) + account_due.times()
    dues += list(deferred.values())
    return IDLE_S if not dues else max(min(min(dues) - now, IDLE_S), MIN_SPACING_S / 2)


def _wall_dt(mono_s: float | None, now_mono: float, now_wall: float) -> datetime | None:
    if mono_s is None:
        return None
    return datetime.fromtimestamp(now_wall - (now_mono - mono_s), tz=UTC)


def has_older_deferred_bot(
    venue: TradingVenue,
    due: float,
    *,
    targets: dict[str, RefreshTarget],
    slots: dict[str, Slot],
    deferred: dict[tuple[str, bool], float],
    now: float,
) -> bool:
    """Whether `venue` has an older scheduled bot round currently deferred for ceiling
    headroom, so a due `ACCOUNT` read yields instead of re-filling the window and
    pushing the deferral out forever (`BUG-290`). Asked refreshes are excluded so
    an operator's on-demand refresh still brings `ACCOUNT` forward (`BOT-241` E6)."""
    return any(
        bot_id in targets
        and targets[bot_id].venue is venue
        and slot.due_s < due
        and deferred.get((bot_id, False), 0.0) > now
        for bot_id, slot in slots.items()
    )


def ordered_ready_jobs(
    *,
    targets: dict[str, RefreshTarget],
    asked: dict[str, list[ReadKind]],
    slots: dict[str, Slot],
    static_due: dict[TradingVenue, float],
    account_due: VenueDues,
    is_ready: Callable[[str, TradingVenue, bool], bool],
    is_venue_free: Callable[[TradingVenue], bool],
    now: float,
    round_of: Callable[[Slot], list[ReadKind]],
    deferred: dict[tuple[str, bool], float] | None = None,
) -> tuple[Job, ...]:
    """Every job eligible to run now, in the exact order `FactsRefresher` picks them."""
    jobs: list[Job] = []
    for bot_id, queue in asked.items():
        if (
            queue
            and bot_id in targets
            and is_ready(bot_id, targets[bot_id].venue, True)
        ):
            jobs.append(Job(queue[0], targets[bot_id].venue, bot_id, asked=True))
    for venue, due in sorted(static_due.items(), key=lambda item: item[1]):
        if due <= now and is_venue_free(venue):
            jobs.append(Job(ReadKind.STATIC, venue))
    # Order due account reads and ready bot rounds together by due time so a
    # frequent/heavy account read cannot starve an overdue bot round (`BUG-290`).
    # Exact ties keep account first (preserving startup and asked-refresh order),
    # and a due account read yields when an older bot round on its venue is
    # deferred waiting for ceiling headroom.
    waiting = deferred or {}
    scheduled: list[tuple[float, int, str, Job]] = [
        (due, 0, venue.value, Job(ReadKind.ACCOUNT, venue))
        for venue, due in account_due.due_map().items()
        if due <= now
        and is_venue_free(venue)
        and not has_older_deferred_bot(
            venue,
            due,
            targets=targets,
            slots=slots,
            deferred=waiting,
            now=now,
        )
    ]
    for bot_id, slot in slots.items():
        if (
            bot_id in targets
            and (slot.queue or slot.due_s <= now)
            and is_ready(bot_id, targets[bot_id].venue, False)
        ):
            kind = slot.queue[0] if slot.queue else round_of(slot)[0]
            scheduled.append(
                (slot.due_s, 1, bot_id, Job(kind, targets[bot_id].venue, bot_id))
            )
    scheduled.sort(key=lambda item: (item[0], item[1], item[2]))
    jobs.extend(job for _due_s, _tie, _key, job in scheduled)
    return tuple(jobs)


def _venue_rows(data: QueueSnapshotInput) -> tuple[RefreshQueueVenue, ...]:
    venues = sorted(
        set(data.budgets.keys())
        | set(data.static_due.keys())
        | {t.venue for t in data.targets.values()},
        key=lambda v: v.value,
    )
    account_map = data.account_due.due_map()
    rows: list[RefreshQueueVenue] = []
    for venue in venues:
        budget = data.budgets.get(venue)
        limit = data.limits.get(venue, 0)
        ceiling = int(limit * data.settings.ceiling_pct / 100) if limit > 0 else 0
        spent = budget.ledger.spent(data.now_mono) if budget is not None else 0
        held_until_mono = (
            budget.held_until
            if budget is not None and budget.held_until > data.now_mono
            else None
        )
        held_because = (
            data.held_reasons.get(venue, "hold") if held_until_mono is not None else ""
        )
        costs = (
            tuple(
                RefreshQueueCost(kind.value, budget.costs.expected(kind))
                for kind in ReadKind
            )
            if budget is not None
            else ()
        )
        rows.append(
            RefreshQueueVenue(
                venue=venue.value,
                ceiling_weight=ceiling,
                spent_weight=spent,
                held_until=_wall_dt(held_until_mono, data.now_mono, data.now_wall),
                held_because=held_because,
                expected_costs=costs,
                static_due=_wall_dt(
                    data.static_due.get(venue), data.now_mono, data.now_wall
                ),
                account_due=_wall_dt(
                    account_map.get(venue), data.now_mono, data.now_wall
                ),
            )
        )
    return tuple(rows)


def empty_queue_view(settings: VpsFeedSettings) -> RefreshQueueView:
    """Initial immutable view before the worker's first `step()` completes (`EPIC-047L`)."""
    return RefreshQueueView(
        settings=RefreshQueueSettings(
            refresh_interval_s=Decimal(str(settings.refresh_interval_s)),
            ceiling_pct=Decimal(str(settings.ceiling_pct)),
            fills_every_rounds=settings.fills_every_rounds,
            refresh_enabled=settings.refresh_enabled,
        ),
        venues=(),
        jobs=(),
        more_jobs=0,
        bots=(),
        more_bots=0,
    )


def _all_jobs(data: QueueSnapshotInput) -> list[RefreshQueueJob]:
    """Ready jobs in exact worker order followed by waiting asked entries."""

    def is_venue_free(venue: TradingVenue) -> bool:
        budget = data.budgets.get(venue)
        return budget is None or data.now_mono >= budget.held_until

    def is_ready(bot_id: str, venue: TradingVenue, asked: bool) -> bool:
        deferred = data.deferred.get((bot_id, asked), 0.0)
        return is_venue_free(venue) and data.now_mono >= deferred

    ready = ordered_ready_jobs(
        targets=data.targets,
        asked=data.asked,
        slots=data.slots,
        static_due=data.static_due,
        account_due=data.account_due,
        is_ready=is_ready,
        is_venue_free=is_venue_free,
        now=data.now_mono,
        round_of=lambda slot: round_of_slot(slot, data.settings.fills_every_rounds),
        deferred=data.deferred,
    )
    rows: list[RefreshQueueJob] = []
    seen_asked: set[tuple[str, str]] = set()
    for index, job in enumerate(ready):
        if job.asked:
            seen_asked.add((job.bot_id, job.kind.value))
        rows.append(
            RefreshQueueJob(
                position=index + 1,
                kind=job.kind.value,
                bot_id=job.bot_id,
                venue=job.venue.value,
                origin="asked" if job.asked else "scheduled",
                ready_at=_wall_dt(data.now_mono, data.now_mono, data.now_wall),
                waits_because="next" if index == 0 else "queued",
            )
        )
    for bot_id, queue in data.asked.items():
        if bot_id not in data.targets:
            continue
        venue = data.targets[bot_id].venue
        budget = data.budgets.get(venue)
        wait_mono = max(
            data.deferred.get((bot_id, True), 0.0),
            budget.held_until if budget is not None else 0.0,
        )
        reason = (
            data.held_reasons.get(venue, "hold")
            if budget is not None and budget.held_until > data.now_mono
            else "deferred"
            if data.deferred.get((bot_id, True), 0.0) > data.now_mono
            else ""
        )
        prev = ""
        for kind in queue:
            if (bot_id, kind.value) in seen_asked:
                prev = kind.value
                continue
            rows.append(
                RefreshQueueJob(
                    position=len(rows) + 1,
                    kind=kind.value,
                    bot_id=bot_id,
                    venue=venue.value,
                    origin="asked",
                    ready_at=_wall_dt(
                        wait_mono if wait_mono > data.now_mono else None,
                        data.now_mono,
                        data.now_wall,
                    ),
                    waits_because=f"after {prev}"
                    if prev
                    else (f"held: {reason}" if reason else "queued"),
                )
            )
            prev = kind.value
    return rows


def build_refresh_queue_view(data: QueueSnapshotInput) -> RefreshQueueView:
    """Build an immutable, bounded `RefreshQueueView` using fixed phrases only."""
    all_jobs = _all_jobs(data)
    shown_jobs = tuple(all_jobs[:MAX_QUEUE_JOBS])
    more_jobs = max(0, len(all_jobs) - len(shown_jobs))
    sorted_bots = sorted(data.targets.values(), key=lambda t: t.bot_id)
    shown_bots: list[RefreshQueueBot] = []
    for target in sorted_bots[:MAX_QUEUE_BOTS]:
        asked_q = data.asked.get(target.bot_id, [])
        slot = data.slots.get(target.bot_id)
        remaining = tuple(
            k.value for k in (asked_q if asked_q else (slot.queue if slot else ()))
        )
        next_at = _wall_dt(
            slot.due_s if slot is not None else None, data.now_mono, data.now_wall
        )
        shown_bots.append(
            RefreshQueueBot(
                bot_id=target.bot_id,
                venue=target.venue.value,
                symbol=target.symbol,
                exposed=target.exposure,
                round_remaining=remaining,
                next_round_at=next_at,
            )
        )
    more_bots = max(0, len(sorted_bots) - len(shown_bots))
    return RefreshQueueView(
        settings=RefreshQueueSettings(
            refresh_interval_s=Decimal(str(data.settings.refresh_interval_s)),
            ceiling_pct=Decimal(str(data.settings.ceiling_pct)),
            fills_every_rounds=data.settings.fills_every_rounds,
            refresh_enabled=data.settings.refresh_enabled,
        ),
        venues=_venue_rows(data),
        jobs=shown_jobs,
        more_jobs=more_jobs,
        bots=tuple(shown_bots),
        more_bots=more_bots,
    )
