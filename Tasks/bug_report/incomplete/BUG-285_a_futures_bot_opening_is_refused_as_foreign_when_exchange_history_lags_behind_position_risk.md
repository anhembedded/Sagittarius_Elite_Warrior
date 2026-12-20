# BUG-285 — A Futures bot's opening is falsely refused as a foreign position and immediately closed when exchange history lags behind `positionRisk`

- **Reported:** 2026-12-20 (user in chat, live `futures_mainnet` VPS run of bot `uc6bf3` / `MAIN_NET_ETH`)
- **Severity:** 🔴 P1 — Closes a freshly opened real-money Futures position at market right after entry, realizing avoidable fees/slippage loss and leaving the bot `STOPPED` after waiting hours for its trigger.
- **Status:** Open
- **Board:** A Futures bot waiting in `AWAITING_RANGE` entered its range, opened its market position (`0.195` ETH), and 1 second later halted with `FOREIGN_POSITION` claiming ETHUSDT already held `0.195` that this bot did not open, then closed it at market.
- **Context:** `Docs/SPEC/` Futures grid start / range entry → `src/modules/bots/` & `src/modules/trading/` → `application/services/positions/opening_futures.py` & `application/owner_position_registrar.py`
- **Environment:** VPS `42.96.2.248` (`sew-run`, `futures_mainnet`), app commit `c7a718a87`, bot `uc6bf3` (`MAIN_NET_ETH`, `ETHUSDT`).

## Reproduction
Preconditions: a Futures grid bot starts with a trigger price outside the current market price (`AWAITING_RANGE`) and a non-zero opening quantity (`LONG` or `SHORT`).

1. Wait until market price enters the range (`AWAITING_RANGE -> STARTING`).
2. `PositionOpening._open_position` places the opening market order (`done`).
3. Immediately afterwards (`< 1 s`), `PositionOpening._count_opening` calls `register_owner_budget` (`OwnerPositionRegistrar.derive_and_install`).
4. On Binance Futures, `GET /fapi/v3/positionRisk` already reports the filled position (`0.195`), while `GET /fapi/v1/allOrders` and/or `GET /fapi/v1/userTrades` have not yet indexed the fill (`derived = 0`).
5. **Expected:** the bot waits briefly for the exchange's history to catch up and counts its own opening position, then lays the ladder and transitions to `RUNNING`.
6. **Actual:** `OwnerPositionRegistrar` returns `FOREIGN_POSITION` on the first read; `PositionOpening._count_opening` immediately fails with `start_refused`, halts, closes the position at market, and ends in `STOPPED`.

Frequency: intermittent (depends on exchange history indexing lag immediately after a market fill). On the same bot (`uc6bf3`), the first entry at `14:00:53 UTC` hit the bug; the manual restart at `15:33:15 UTC` succeeded.

## Symptom
Observed in VPS `bot_log` for `uc6bf3` (retrieved via `sew.link/1` `bot_log` from `sew@42.96.2.248`; `root@42.96.2.248` denied SSH key access, so `journalctl -u sew-run` was not read):

```text
09 [2026-12-20T14:00:44+00:00] INFO    price 1527.475 entered the range 1524-1594 (the price that arrived 1524.94000000); laying 14 orders [range-entry]
10 [2026-12-20T14:00:44+00:00] INFO    AWAITING_RANGE -> STARTING on range_entered [bot-transition]
11 [2026-12-20T14:00:44+00:00] INFO    ladder sized, smallest order L0 BUY 0.015 x 1524 = 22.860 (minimum 20) [ladder-sizing]
14 [2026-12-20T14:00:53+00:00] INFO    opening slice 1 of 0.195 -> done SEW-uc6bf3-fc60250579
15 [2026-12-20T14:00:54+00:00] WARNING STARTING -> HALTED on start_refused (start_refused: the opening could not be counted from the exchange: ETHUSDT already has a long position of 0.195 that this bot did not open; close it or pick another symbol) [bot-transition]
16 [2026-12-20T14:00:54+00:00] WARNING halted (start_refused); closing the position [halt-closes-position]
17 [2026-12-20T14:00:54+00:00] INFO    HALTED -> STOPPING on stop (start_refused: the opening could not be counted from the exchange: ETHUSDT already has a long position of 0.195 that this bot did not open; close it or pick another symbol; any position is closed at market, as a leveraged position is never left bare) [bot-transition]
18 [2026-12-20T14:00:57+00:00] INFO    exit slice 1 of 0.195 -> done SEW-uc6bf3-44c2aba772
19 [2026-12-20T14:00:57+00:00] INFO    the bot's own position is closed (0.000 left, below one market step) [position-closed]
21 [2026-12-20T14:00:57+00:00] INFO    STOPPING -> STOPPED on stop_confirmed [bot-transition]
22 [2026-12-20T14:00:57+00:00] INFO    the exit of start_refused closed the position, 0.000 left; result -0.1035605900000000000000000 [exit-closed]
```

Comparison with the next start on the same bot (`15:33:15 UTC`):

```text
28 [2026-12-20T15:33:15+00:00] INFO    opening slice 1 of 0.180 -> done SEW-uc6bf3-2f64671f03
29 [2026-12-20T15:33:15+00:00] INFO    opening counted from the exchange's record: a position of 0.180, the ladder's reduce-only SELLs add up to 0.180 [position-opened]
```

## Root cause
At commit `c7a718a87`:

1. `src/modules/bots/application/services/positions/opening_futures.py:121-137` (`PositionOpening._count_opening`) calls `self._housekeeping.register()` exactly once immediately after `self._open_position(plan)` returns `True`.
2. `src/modules/trading/application/owner_position_registrar.py:91-116` (`OwnerPositionRegistrar.derive_and_install`) reads `positionRisk` first (`exchange = 0.195`), then derives the owner's fills via `OwnerPositionDeriver.derive` (`GET /fapi/v1/allOrders` and `GET /fapi/v1/userTrades`). The comment at lines 87–90 only accounts for a fill occurring *between* the two reads; it does not account for Binance's history endpoints lagging briefly behind `positionRisk` for a fill that just executed.
3. When `derived = 0` and `exchange = 0.195`, `abs(derived) <= step < abs(exchange)` evaluates to `True`, returning `OwnerBudgetRefusal.FOREIGN_POSITION`. `PositionOpening._count_opening` treats that immediate refusal as final, halts with `start_refused`, and closes the freshly opened position.
4. Clock skew cutting off the fill is ruled out: `run_started_at` is only assigned on `START` from `RUN_STARTING_STATES` (`src/modules/bots/domain/bot.py:195-197`), which was `09:55:29 UTC` — more than 4 hours before the `14:00:53 UTC` fill.

Symmetry check: `src/modules/bots/application/services/positions/opening_spot.py:108-140` does not have `FOREIGN_POSITION` (Spot only compares `held < selling`). No other caller in `src/modules/bots/` places a market opening order and immediately calls `register_owner_budget`.

Why the gate was green: unit and fake-exchange tests update order/trade history synchronously with `positionRisk`, so the history lag window never occurred in tests.

## Fix
- `src/modules/bots/application/services/positions/opening_futures.py`:
  - Added `_OPENING_COUNT_RETRY_DELAYS_S = (0.5, 1.0, 2.0, 3.0)` (4 bounded retries, max 6.5 s total) and optional keyword parameter `retry_delays: tuple[float, ...] | None = None` on `PositionOpening.__init__`.
  - Added `PositionOpening._register_opening(plan)` used by `_count_opening(plan)`: when `plan.opening_quantity != 0` and `self._housekeeping.register()` returns `OwnerBudgetRefusal.FOREIGN_POSITION`, it logs `[opening-retry]` at `INFO`, waits via `context.stop_requested.wait(delay)` (returning `None` immediately when a Stop is requested instead of reporting a stale `FOREIGN_POSITION` refusal), and re-reads. If `FOREIGN_POSITION` persists after all retries, it still refuses and closes safely.
  - Known deferred scope: partial history lag on a multi-slice opening (where slice 1 is indexed and slice 2 lags, yielding `POSITION_MISMATCH` rather than `FOREIGN_POSITION`) is not retried here.
- `src/support/log_view/template_catalogue.json`: regenerated via `scripts/render_log_templates.py --write` for the new `[opening-retry]` log template.

## Regression test
- `tests/unit/modules/bots/application/services/test_position_opening.py::test_opening_retries_foreign_position_while_exchange_history_catches_up` — failed before the fix (`AssertionError: assert <BotLifecycleState.STOPPED: 'STOPPED'> is <BotLifecycleState.RUNNING: 'RUNNING'>` with `BTCUSDT already has a long position of 100 that this bot did not open`); passes after with `[opening-retry]` (1/4, 2/4), `[position-opened]`, and `STARTING -> RUNNING`. Uses zero retry delays via `monkeypatch` so unit tests do not sleep.
- `tests/unit/modules/bots/application/services/test_position_opening.py::test_opening_still_refuses_foreign_position_that_persists_after_retries` — verifies that a persistent `FOREIGN_POSITION` exhausts all 4 retries and still refuses with `start_refused` and lays no ladder. Uses zero retry delays via `monkeypatch`.

## Verification
- Red before fix: `pytest --noconftest tests/unit/modules/bots/application/services/test_position_opening.py -k foreign_position -q` → `1 failed` (`test_opening_retries_foreign_position_while_exchange_history_catches_up` hit `FOREIGN_POSITION` and closed immediately).
- Independent review (`e713c62b-8e01-4432-bc75-0429ffeebc4a`) initially returned `Verdict: BLOCKING` for a stale `src/support/log_view/template_catalogue.json` plus unit-test sleeps and stop-during-wait handling; all three were fixed.
- Green after fixes: `pytest --noconftest tests/unit/modules/bots/application/services/test_position_opening.py tests/unit/support/log_view/test_the_log_template_catalogue_is_current.py -v --durations=5` → `22 passed in 13.17s` (the two new tests no longer appear in the slowest 5).
- `ruff check` and `ruff format --check` on `opening_futures.py` and `test_position_opening.py` → passed.
- `ci-local.ps1 -SkipTests`: Engine Pin passed, Ruff Lint passed, Skill Prompt References passed, Mypy 0 errors in changed files (3 pre-existing Linux-only stdlib errors on Windows).
- `tests/unit/architecture`: `1159 passed, 1 failed` (only `test_verify_against_base.py::test_a_real_comparison_runs_inside_the_worktree`, hitting the same pre-existing Windows-only `socket.socket.sendmsg` error in `tests/unit/network_block.py:98`).
- Pending: commit/PR on a branch and GitHub Actions `ci-local.ps1 -Full` before moving report to `completed/`.

## Suggested next steps
1. Commit the fix + regression test + bug report on a dedicated branch (`fix(bots): ...`).
2. Push and open a PR with the four required `fix:` sections (`## Root cause`, `## Corrective action`, `## Sequence: before`, `## Sequence: after`, `## Design`).
3. Once GitHub Actions `ci-local.ps1 -Full` is green and review passes, move this report to `Tasks/bug_report/completed/` and deploy to the VPS.
