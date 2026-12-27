# BUG-288 — Live chart swallows `CandlesUnavailableError` on `load_history`, logs a traceback, and replaces the offline message with "Try again."

- **Reported:** 2026-12-27 (user in chat with desktop log from VPS Bots tab, `q4ndgx` and `uc6bf3`, `ETHUSDT`, `1h`)
- **Severity:** 🟡 P2 — When the VPS link is down and the chart loads history via `HostCandleFeed`, the user sees the generic `"The chart could not be loaded. Try again."` instead of `"Not connected to the host: the chart keeps the candles it has until the link is back."`, and the log records a misleading `WARNING` traceback for an expected offline refusal.
- **Status:** Open
- **Board:** `LiveChartCoordinator._run` does not catch `CandlesUnavailableError` around `load_history`, so an offline VPS host feed logs a `WARNING` traceback and replaces `OFFLINE_WORDS` with `"The chart could not be loaded. Try again."`.
- **Context:** Live chart display → `src/support/charting/live_chart/` (`LiveChartCoordinator`) and `src/shell/vps_link/host_candle_feed.py` (`HostCandleFeed`)
- **Environment:** Windows desktop UI (`Qt platform=windows`, `1920x1080`), VPS `42.96.2.248` (`sew.link/1`), `ETHUSDT`, `1h`, commit `5f415f757`.

## Reproduction
Preconditions: a live chart backed by `HostCandleFeed` (VPS Bots tab) while the host link is disconnected (`link_host_world.live_link()` returns `None`).

1. Disconnect the VPS link (in the reported run, `App.LinkDesk` closed with `BridgeRefusedError` at `13:24:45`).
2. Select a VPS bot (`uc6bf3` or `q4ndgx`) in the VPS Bots tab so `LiveChartCoordinator._run` calls `self._read(symbol, interval)` (`load_history`).
3. **Expected:** `CandlesUnavailableError` is caught as a typed refusal (matching `_sync` and `_run_older`), logged at `INFO` without a traceback, and its `reason` (`OFFLINE_WORDS`) is surfaced verbatim to the user (`load_failed` when at rest, `stream_failed` when going live).
4. **Actual:** `CandlesUnavailableError` falls into `except Exception as exc:`, logs a `WARNING` traceback, and emits `"The chart could not be loaded. Try again."` via `stream_failed`.

Frequency: deterministic whenever `HostCandleFeed.load_history()` is called while offline.

## Symptom
Desktop log at `2026-12-27 18:42:39`:

```text
2026-12-27 18:42:39,591 - App.LiveChartCoordinator - WARNING - [live-chart] load of ETHUSDT failed
Traceback (most recent call last):
  File "C:\Users\hoang\Documents\Sagittarius_Elite_Warrior\src\support\charting\live_chart\live_chart_coordinator.py", line 151, in _run
    rows = self._read(symbol, interval)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\hoang\Documents\Sagittarius_Elite_Warrior\src\support\charting\live_chart\live_chart_coordinator.py", line 280, in _read
    return list(self._feed.load_history(symbol, interval, HISTORY_CANDLE_LIMIT))
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\hoang\Documents\Sagittarius_Elite_Warrior\src\shell\vps_link\host_candle_feed.py", line 79, in load_history
    return self._candles(symbol, interval, limit, None)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\hoang\Documents\Sagittarius_Elite_Warrior\src\shell\vps_link\host_candle_feed.py", line 101, in _candles
    raise CandlesUnavailableError(OFFLINE_WORDS)
Sagittarius_Elite_Warrior.src.support.charting.contracts.i_candle_feed.CandlesUnavailableError: Not connected to the host: the chart keeps the candles it has until the link is back.
2026-12-27 18:42:39,791 - App.LiveCandleChart - INFO - [live-chart] ETHUSDT: CONNECTING -> ERROR on STREAM_FAILED
2026-12-27 18:42:39,791 - App.Bots.Chart - WARNING - Bot uc6bf3 chart: The chart could not be loaded. Try again.
```

The same traceback repeated on `go_live=True` (`live_chart_coordinator.py:145`) and again when switching to `q4ndgx` at `18:42:43`.

### Separate observations from the same log and VPS check (not fixed by this PR)
1. **Why the link stayed disconnected after `13:24:45`:** `App.LinkDesk` logged `[link-desk] closed: BridgeRefusedError (1 calls unanswered)` without `reason.reason` or `reason.words` (`src/support/wire/desk/desk_link.py:203` at `5f415f757`). VPS `sshd` logged `Dec 27 13:24:40 nathan-vps sshd[634757]: Received disconnect from 123.21.93.233 port 64966:11: Disconnected by application`. Because `BridgeRefusedError.retriable` is intentionally `False` (pinned by `test_a_refusal_after_the_welcome_is_not_retried`), the link did not reconnect until restart.
2. **Why `q4ndgx` had a 10 h candle gap at `11:44:16` (`2026-12-26T18:00:00Z -> 2026-12-27T04:00:00Z`):** On VPS `sew-run`, `q4ndgx` (`spot_mainnet`) ran `ReadEarlierRunsCommand` 10–11 times/hour through `Dec 26 21:58`, then `0` times from `Dec 26 22:00` to `Dec 27 01:55`, once at `Dec 27 01:55:01` (matching `18:00Z` / `18:45Z` closed candles), then `0` times until `Dec 27 16:10:01`, while `uc6bf3` (`futures_mainnet`) continued refreshing 5 times/hour. Live `/var/lib/sew/state/refresh-queue.json` at `2026-12-27T11:50:05Z` showed `spot_mainnet` with `spent_weight: 416` against `ceiling_weight: 180`, `held_until: 11:51:03Z` past `account_due: 11:50:49Z`, and `Dec 27 16:12:01` logged `spot_mainnet: one read costs more than the weight ceiling allows` (`[ceiling]`).

## Root cause
At commit `5f415f757`, `LiveChartCoordinator._run_older` (`src/support/charting/live_chart/live_chart_coordinator.py:180`) and `LiveChartCoordinator._sync` (`src/support/charting/live_chart/live_chart_coordinator.py:248`) explicitly catch `CandlesUnavailableError`, log it at `INFO` without a traceback, and display `refusal.reason` as written.

`LiveChartCoordinator._run` (`src/support/charting/live_chart/live_chart_coordinator.py:129-167`) did **not** catch `CandlesUnavailableError` around `self._read(symbol, interval)` (`lines 141, 145, 151`). When `HostCandleFeed.load_history()` raised `CandlesUnavailableError(OFFLINE_WORDS)` (`src/shell/vps_link/host_candle_feed.py:101`):
- it fell into `except Exception as exc:` (`line 159`),
- logged a `WARNING` traceback (`line 160`),
- discarded `OFFLINE_WORDS` and emitted `"The chart could not be loaded. Try again."` (`line 162`),
- and when `_sync` had already reported a failure (`line 141`), a second `stream_failed` call would overwrite `_sync`'s notice.

This fix is strictly in `support/charting/live_chart/` and crosses no layer boundary. `grep` confirmed `LiveChartCoordinator._read` is the only caller of `ICandleFeed.load_history()` in `src/`.

## Fix
In `src/support/charting/live_chart/live_chart_coordinator.py`:
- Added `except CandlesUnavailableError as refusal:` in `_run`, reusing the existing `INFO` log template (`"[live-chart] %s at %s is not served: %s"`) and routing `refusal.reason` to `report.stream_failed` when `go_live=True` or `report.load_failed` when `go_live=False` (matching `_sync`).
- Extracted `_draw_stored_if_available` for the best-effort `self._read` after `_sync` returns `False`, so an unavailable history read logs `INFO` and returns without overwriting `_sync`'s notice.

## Regression test
`tests/unit/support/charting/live_chart/test_live_chart_coordinator_unavailable.py`:
- `test_unavailable_history_at_rest_reports_reason_without_warning_traceback` — failed red before fix (in `test_live_chart_coordinator.py`, before splitting under the 400-line ceiling: `AttributeError: 'NoneType' object has no attribute 'args'` on `callbacks.load_failed`, with `WARNING` traceback); passes after.
- `test_unavailable_history_while_going_live_reports_reason_via_stream_failed` — failed red before fix (`AssertionError: assert 'The chart could not be loaded. Try again.' == 'Not connected to the host: ...'`); passes after.
- `test_unavailable_history_after_failed_sync_keeps_sync_notice` — failed red before fix (`AssertionError: assert 2 == 1` on `callbacks.stream_failed.call_count`); passes after.

## Verification
- Red before fix: `pytest tests/unit/support/charting/live_chart/test_live_chart_coordinator.py -k "unavailable_history" -q` → `3 failed, 15 deselected in 6.22s`.
- Green after fix with positive log proof (`-o log_cli=true --log-cli-level=INFO`) → `3 passed in 1.12s`, showing `INFO App.LiveChartCoordinator ... [live-chart] ETHUSDT at 1h is not served: Not connected to the host: the chart keeps the candles it has until the link is back.` and no `WARNING` traceback for `CandlesUnavailableError`.
- Architecture/live_chart/log_view run: `1289 passed`; only `test_no_new_god_files_appear[tests]` failed because `test_live_chart_coordinator.py` reached 485 lines, resolved by moving the three tests to `test_live_chart_coordinator_unavailable.py`.
- `ruff check` and `ruff format --check` clean on touched files; mypy 0 errors in touched files (3 Windows-only POSIX errors in unrelated files: `os.geteuid`, `os.sysconf`, `socket.AF_UNIX`).
- Pending: PR creation and GitHub Actions `ci-local.ps1 -Full`.

## Suggested next steps
1. Finish commit-tier checks, commit on `fix/bug-288-live-chart-unavailable-history`, push, and open a PR with root cause and mermaid sequences.
2. Follow up separately on logging `BridgeRefusedError.reason`/`words` in `src/support/wire/desk/desk_link.py` and diagnosing the `q4ndgx` (`spot_mainnet`) refresh pause on the VPS.
