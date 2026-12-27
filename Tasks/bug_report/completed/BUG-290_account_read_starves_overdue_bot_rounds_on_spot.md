# BUG-290 — Frequent `ACCOUNT` read starves overdue bot rounds on `spot_mainnet` in `FactsRefresher`

- **Reported:** 2026-12-27 (investigating the 10 h candle gap seen in the desktop log at `11:44:16` on VPS bot `q4ndgx`, `spot_mainnet`, `ETHUSDT`)
- **Severity:** 🟡 P2 — A bot on a venue whose `ACCOUNT` cadence is at or below the 60 s `WeightLedger` window (such as `spot_mainnet`, where `ACCOUNT_DEFAULT_SPOT_S == WINDOW_S == 60`) can enter a silent livelock where `ACCOUNT` runs every 60 s while the bot stops refreshing `FACTS`, `CANDLES`, `PLANNER`, and `FILLS` for hours, leaving the VPS chart candles stale.
- **Status:** ✅ Fixed (2026-12-27)
- **Board:** `ordered_ready_jobs` always put `ACCOUNT` ahead of bot rounds, silently starving `spot_mainnet` bots when `account_every_spot_s <= WINDOW_S`; fixed in PR #811 by sorting due `ACCOUNT` and bot jobs by `(due_s, tiebreak, key)` and yielding `ACCOUNT` via `has_older_deferred_bot()`.
- **Context:** VPS background facts/candles refresh → `src/modules/operations/application/vps_refresh_order.py` (`ordered_ready_jobs`) and `src/modules/operations/application/vps_facts_refresher.py` (`FactsRefresher`)
- **Environment:** VPS `42.96.2.248` (`sew-run`, PID `476270`), `spot_mainnet`, `q4ndgx` (`ETHUSDT`, `AWAITING_RANGE`), `ceiling_pct=3.0` (`ceiling_weight=180`), `account_every_spot_s=60`, commit `4110b820b`.

## Reproduction
1. Configure a `spot_mainnet` venue (`limit=6000`, `ceiling_pct=3.0` → `ceiling_weight=180`, `account_every_spot_s=60`, `refresh_interval_s=120`) with one exposed bot (`q4ndgx`) whose `fills` expected cost is `100`.
2. Let `ACCOUNT` measure `90` weight (below the `180` ceiling, above `180 - 100 = 80`; for example on a minute-boundary crossing or busy IP minute).
3. Step `FactsRefresher` for `3600 s`.
4. **Expected:** `q4ndgx` continues completing rounds (`FACTS`, `CANDLES`, `PLANNER`, `FILLS`) and `ACCOUNT` continues running without starving either.
5. **Actual:** After the third `FILLS` read (`t=2010.0`), `q4ndgx` defers `FILLS` to the exact expiry of `ACCOUNT`'s ledger entry (`at + 60`), which matches `account_due = at + 60`. `ordered_ready_jobs` always picks `ACCOUNT` first, entering a silent infinite livelock (`account` runs every `60.0 s`, `q4ndgx` gets `0` reads).

Frequency: reproduced deterministically in simulation; observed twice on VPS between `2026-12-21` and `2026-12-27` (`237.1 min` and `855.0 min`).

## Symptom
Desktop log at `2026-12-27 11:44:16`:

```text
2026-12-27 11:44:16,517 - App.ChartCard - INFO - [chart-data] ChartCard(ETHUSDT): loaded 500 candles spanning [1796515200.0, 1798311600.0] | ...
2026-12-27 11:44:16,574 - App.LiveCandleChart - INFO - [live-chart] ETHUSDT 1h gap detected (2026-12-26T18:00:00+00:00 -> 2026-12-27T04:00:00+00:00); reloading history [chart-gap]
```

VPS `journalctl -u sew-run` (`2026-12-21 23:20` to `2026-12-27 19:22`, `1261` total `earlier-runs` lines):
- `GAP 237.1 min: 2026-12-26 21:58:00 -> 2026-12-27 01:55:03`
- `GAP 855.0 min: 2026-12-27 01:55:03 -> 2026-12-27 16:10:05`
- Hourly `SyncMarketDataCommand` and `BACKTEST_TRACE` (`PLANNER`) dropped from `10/h` to `5/h` (only `uc6bf3` on `futures_mainnet`, where `ACCOUNT_DEFAULT_FUTURES_S = 120 > WINDOW_S = 60`), while `vps-refresh-summary` dropped from `~2400 weight / 1075 s` to `~1080 weight / 1395 s` (~50 reads/23 min, matching `spot_mainnet` `ACCOUNT` continuing every 60 s).
- Live `/var/lib/sew/state/refresh-queue.json` at `2026-12-27T11:50:05Z` showed `spot_mainnet` with `ceiling_weight: 180`, `spent_weight: 416`, `fills: 100`, `account: 26`, `held_until: 11:51:03Z` past `account_due: 11:50:49Z`.
- Honest unknown: the VPS log does not record per-read `ACCOUNT` weight at `INFO` level, so the exact `measured_weight` on `Dec 26 21:58` is not directly visible in `journalctl`.

## Root cause
At commit `4110b820b`, `ordered_ready_jobs` (`src/modules/operations/application/vps_refresh_order.py:120-133`) unconditionally places `ReadKind.ACCOUNT` before **all** `running` bot jobs, ignoring how overdue each job is (`account_due` vs `slot.due_s`).

When `ACCOUNT` charges enough weight into the 60 s `WeightLedger` window (`WINDOW_S = 60.0`) so `spent + expected(slow_kind) > ceiling`, `FactsRefresher._attempt` (`vps_facts_refresher.py:252-253`) defers the bot to `at + 60`. Because `ACCOUNT_DEFAULT_SPOT_S == 60.0 == WINDOW_S` (and the configured floors are `15 s`/`30 s`), `account_due` lands on the exact same second `at + 60`, so `ACCOUNT` wins every tie forever and silently starves the bot's round (and therefore all of `FACTS`, `CANDLES`, `PLANNER`, and `FILLS`).

`RefreshQueueView` derives its order from the same `ordered_ready_jobs` function, so fixing `ordered_ready_jobs` keeps the worker and published queue view in lockstep without changing `WeightLedger`, `measured_weight`'s conservative minute-boundary over-statement, or any floor/ceiling setting.

## Fix
- In `src/modules/operations/application/vps_refresh_order.py` (`ordered_ready_jobs`), merge all due, venue-free `ACCOUNT` jobs and all ready `running` bot jobs into one list sorted by `(due_s, tiebreak, key)` where `ACCOUNT` has `tiebreak = 0` (preserving `ACCOUNT`-first on exact ties such as startup and asked refreshes) and `running` has `tiebreak = 1`.
- Remove the now-unused `VenueDues.next_due` method from `src/modules/operations/application/vps_refresh_work.py` (unused by `src/` and `tests/`).

## Regression test
`tests/unit/modules/operations/vps_feed/test_account_does_not_starve_bots.py`:
- `test_account_read_matching_ledger_window_never_starves_overdue_bot_fills` — failed red before fix (`AssertionError: q4ndgx fills stalled after 3 read(s); last 10 calls: [(3040.5, 'spot_mainnet', 'account'), ...]`); passes after with `account: 51`, `facts: 28`, `fills: 5` over `3600 s` and active reads for both in `[3000 s, 3600 s)`.
- `test_ordered_ready_jobs_breaks_account_vs_bot_order_by_due_time` — pins overdue bot ahead of `ACCOUNT` and `ACCOUNT` ahead on exact tie.

## Verification
- Red before fix: `pytest tests/unit/modules/operations/vps_feed/test_account_does_not_starve_bots.py -q` → `1 failed in 0.59s` (`AssertionError: q4ndgx fills stalled after 3 read(s); last 10 calls: [(3040.5, 'spot_mainnet', 'account'), ...]`).
- Green after fix (positive simulation proof): `account: 51`, `facts: 28`, `fills: 5` over `3600 s`, with both `q4ndgx` (`facts`, `candles`, `planner`, `fills`) and `spot_mainnet` (`account`) running in `[3000 s, 3600 s)`.
- `tests/unit/modules/operations/vps_feed/` (excluding Windows POSIX `0o600` test `test_the_first_tick_writes_the_file_even_before_any_venue_was_read`) + `tests/unit/architecture/test_god_files_only_shrink.py` + `tests/unit/test_task_board_is_consistent.py` → `96 passed, 1 deselected in 8.96s`.
- `ruff check` and `ruff format --check` clean on touched files.
- Merged via PR #811 (`b9f9c6ea3`): Round-2 independent review `Verdict: PASS` (111 Check IDs, 0 Blocking, 0 Should-fix; Round-1 finding on `<60 s` deferral-gap livelock fixed in `ccd5dddfe` via `has_older_deferred_bot()`); GitHub Actions `ci-local.ps1 -Full` run `52109298870` PASS (coverage `98%`).
