"""`EPIC-047H` — what the refresher tells the host's log, once per cause (`logging-rule.md`, tag `[vps-refresh]`).

@details A refresh that fails every two minutes must not write a line every two minutes: a failure is told once per
cause until a read succeeds (then once that it reads again), a venue that is too dear or unmeasured is told once, and
a summary line says how much weight the reads spent every fifty reads. The reason is a fixed phrase naming the part
that failed (`ExchangeBotReadRefresh`), never an exchange's own words, which may carry what a key or a URL carried.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

logger = logging.getLogger("App.Operations.VpsRefresh")

#: A summary line every this many reads.
SUMMARY_EVERY_READS = 50
#: An exposed bot silent past `max(interval * multiplier, floor)` logs one stale WARNING.
STALE_MULTIPLIER = 5
STALE_FLOOR_S = 600.0


@dataclass(slots=True)
class AskedRoundTrace:
    """Timings and costs recorded for one asked-for round, logged once when it ends (`D5`)."""

    queued_at_s: float
    entries: list[str] = field(default_factory=list)
    waits: dict[str, tuple[float, str]] = field(default_factory=dict)

    def note_wait(self, kind: str, wait_s: float, reason: str) -> None:
        if kind not in self.waits:
            self.waits[kind] = (wait_s, reason)

    def note_read(self, kind: str, now_s: float, cost: int, *, measured: bool) -> None:
        elapsed = now_s - self.queued_at_s
        origin = "measured" if measured else "planned"
        wait = self.waits.pop(kind, None)
        if wait is None:
            self.entries.append(f"{kind} +{elapsed:.1f} s ({cost} weight {origin})")
        else:
            self.entries.append(
                f"{kind} +{elapsed:.1f} s ({cost} weight {origin}, waited {wait[0]:.1f} s: {wait[1]})"
            )

    def format_parts(
        self, now_s: float, *, facts_failed: bool
    ) -> tuple[float, str, str]:
        total = now_s - self.queued_at_s
        outcome = "stopped: facts failed" if facts_failed else "done"
        body = ", ".join(self.entries) if self.entries else "no reads"
        return total, body, outcome


class RefreshReport:
    def __init__(self, ceiling_pct: float) -> None:
        self._ceiling_pct = ceiling_pct
        self._failing: dict[str, str] = {}
        self._unmeasured: set[TradingVenue] = set()
        self._too_dear: set[TradingVenue] = set()
        self._reads = 0
        self._spent = 0
        self._window_started_s: float | None = None
        self._booted = False
        self._seen_bots: set[str] = set()
        self._asked_traces: dict[str, AskedRoundTrace] = {}
        self._last_facts_at: dict[str, float] = {}
        self._stale_warned: set[str] = set()

    def sync_bots(
        self,
        bot_ids: set[str],
        exposed_ids: set[str] | None = None,
        now_s: float | None = None,
        refresh_interval_s: float = 0.0,
    ) -> None:
        """Log newly added bots after startup, drop traces for deleted bots (`D5`),
        and warn once when an exposed bot goes stale without a fresh `facts` read."""
        if self._booted:
            for bot_id in sorted(bot_ids - self._seen_bots):
                self.bot_known(bot_id)
        else:
            self._booted = True
        self._seen_bots = set(bot_ids)
        for gone in self._asked_traces.keys() - bot_ids:
            del self._asked_traces[gone]
        if exposed_ids is not None and now_s is not None:
            self._check_stale(exposed_ids, now_s, refresh_interval_s)

    def _check_stale(
        self, exposed_ids: set[str], now_s: float, refresh_interval_s: float
    ) -> None:
        for gone in self._last_facts_at.keys() - exposed_ids:
            del self._last_facts_at[gone]
            self._stale_warned.discard(gone)
        threshold = max(refresh_interval_s * STALE_MULTIPLIER, STALE_FLOOR_S)
        for bot_id in sorted(exposed_ids):
            last = self._last_facts_at.setdefault(bot_id, now_s)
            age_s = now_s - last
            if (
                age_s >= threshold
                and bot_id not in self._stale_warned
                and f"{bot_id}/facts" not in self._failing
            ):
                self._stale_warned.add(bot_id)
                logger.warning(
                    "[vps-refresh] %s: no fresh facts read for %.0f s [vps-refresh-stale]",
                    bot_id,
                    age_s,
                )

    def start_asked(self, bot_id: str, now_s: float) -> None:
        self._asked_traces[bot_id] = AskedRoundTrace(queued_at_s=now_s)

    def note_asked_wait(
        self, bot_id: str, kind: str, wait_s: float, reason: str
    ) -> None:
        if (trace := self._asked_traces.get(bot_id)) is not None:
            trace.note_wait(kind, wait_s, reason)

    def note_asked_read(
        self, bot_id: str, kind: str, now_s: float, cost: int, *, measured: bool
    ) -> None:
        if (trace := self._asked_traces.get(bot_id)) is not None:
            trace.note_read(kind, now_s, cost, measured=measured)

    def finish_asked(self, bot_id: str, now_s: float, *, facts_failed: bool) -> None:
        if (trace := self._asked_traces.pop(bot_id, None)) is not None:
            self.asked_finished(bot_id, trace, now_s, facts_failed=facts_failed)

    def bot_known(self, bot_id: str) -> None:
        """One INFO line when a bot added after startup is first seen by the refresher (`D5`)."""
        logger.info(
            "[vps-refresh] bot %s is known to the refresher [vps-refresh-known]",
            bot_id,
        )

    def asked_finished(
        self,
        bot_id: str,
        trace: AskedRoundTrace,
        now_s: float,
        *,
        facts_failed: bool,
    ) -> None:
        """One INFO line when an asked-for round ends (`D5`)."""
        total, body, outcome = trace.format_parts(now_s, facts_failed=facts_failed)
        logger.info(
            "[vps-refresh] %s: queued %.1f s ago; %s; %s [vps-refresh-asked]",
            bot_id,
            total,
            body,
            outcome,
        )

    def read(
        self,
        key: str,
        kind: str,
        problem: str,
        read_at: object,
        now_s: float | None = None,
    ) -> None:
        """One read of `kind` for `key` (a bot id or a venue) ended: `problem` is empty when it was read."""
        slot = f"{key}/{kind}"
        if problem:
            if self._failing.get(slot) != problem:
                self._failing[slot] = problem
                logger.warning(
                    "[vps-refresh] %s %s: %s; the last good read is kept [read-failed]",
                    key,
                    kind,
                    problem,
                )
            return
        if kind == "facts" and now_s is not None:
            self._last_facts_at[key] = now_s
            if key in self._stale_warned:
                self._stale_warned.discard(key)
                logger.info(
                    "[vps-refresh] %s: facts read resumed after stale period [vps-refresh-recovered]",
                    key,
                )
        if kind in ("static", "account"):
            self._too_dear = {v for v in self._too_dear if v.value != key}
        if self._failing.pop(slot, None) is not None:
            logger.info("[vps-refresh] %s %s: reading again", key, kind)
        logger.debug(
            "[vps-refresh] %s %s read at %s, ROUTINE priority", kind, key, read_at
        )

    def forget(self, bot_id: str) -> None:
        """The bot is gone: its failures are not worth remembering."""
        self._last_facts_at.pop(bot_id, None)
        self._stale_warned.discard(bot_id)
        for key in [k for k in self._failing if k.startswith(f"{bot_id}/")]:
            del self._failing[key]

    def held(self, venue: TradingVenue, wait_s: float, reason: str) -> None:
        if reason == "too_dear" and venue not in self._too_dear:
            self._too_dear.add(venue)
            logger.warning(
                "[vps-refresh] %s: one read costs more than the weight ceiling allows; "
                "the refresh waits. Raise operations.vps_facts_weight_ceiling_pct (at most 10) or lower the load [ceiling]",
                venue.value,
            )
        else:
            logger.debug(
                "[vps-refresh] %s held for %.0f s (%s)", venue.value, wait_s, reason
            )

    def unmeasured(self, venue: TradingVenue) -> None:
        if venue not in self._unmeasured:
            self._unmeasured.add(venue)
            logger.warning(
                "[vps-refresh] %s: the venue's weight is not measured, so the ceiling cannot be held; nothing is read there [unmeasured]",
                venue.value,
            )

    def spent(self, weight: int, now_s: float) -> None:
        if self._window_started_s is None:
            self._window_started_s = now_s
        self._reads += 1
        self._spent += weight
        if self._reads % SUMMARY_EVERY_READS == 0:
            span_s = max(0.0, now_s - self._window_started_s)
            logger.info(
                "[vps-refresh] %d reads for the tab spent %d weight in %.0f s since the last line (ceiling %.0f %% of the venue's minute) [vps-refresh-summary]",
                self._reads,
                self._spent,
                span_s,
                self._ceiling_pct,
            )
            self._reads = self._spent = 0
            self._window_started_s = now_s
