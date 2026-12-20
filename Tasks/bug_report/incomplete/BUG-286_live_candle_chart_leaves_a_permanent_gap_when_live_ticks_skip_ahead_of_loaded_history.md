# BUG-286 — Live candle chart leaves a permanent gap when live ticks arrive ahead of the last loaded candle

- **Reported:** 2026-12-20 (user in chat with screenshot, VPS Bots tab showing `MAIN_NET_ETH` / `uc6bf3`, `ETHUSDT`, `1h`)
- **Severity:** 🟡 P2 — Charts silently miss one or more candles (`14:00` and `15:00 UTC` missing in the reported run) while still showing `Live · updated 0 s ago`, giving the operator a misleading visual price history until they manually switch timeframe or reload the chart.
- **Status:** Open
- **Board:** A live candlestick chart (`LiveCandleChart`, shared by Market, Desk, Bots, and VPS Bots) appends incoming live candles without checking for a time gap after the last loaded bar, leaving permanent missing candles after sleep, link reconnect, or a stale initial host snapshot.
- **Context:** Live chart display → `src/support/charting/live_chart/` (`LiveCandleChart`, `LiveChartCoordinator`, `draw_live_candle`) and `src/shell/vps_link/host_candle_feed.py` (`HostCandleFeed`)
- **Environment:** Windows desktop UI connected to VPS `42.96.2.248` (`sew.link/1`), `futures_mainnet`, `ETHUSDT`, `1h` (`UTC`), commit `87ec9a599`.

## Reproduction
Preconditions: a candlestick surface inheriting `LiveCandleChart` (`MarketChart`, `DeskChart`, or `BotChart` — including VPS Bots via `HostCandleFeed`).

1. Open a live chart whose loaded history ends at bar $T$ (for example, `13:00` / `14:00 UTC`).
2. Miss one or more candles (desktop sleep, link cut/reconnect, or the VPS shard not having flushed the latest closed bar when `load_history` ran).
3. Receive a live candle tick for bar $T + k \cdot \text{interval}$ ($k \ge 2$, here `16:00 UTC`).
4. **Expected:** the chart detects the missing interval(s) and refreshes/backfills the gap from `ICandleFeed` (host shard or exchange/store).
5. **Actual:** `draw_live_candle` appends the `16:00 UTC` bar directly after the stale history, leaving permanent missing bars while displaying `Live · updated 0 s ago`.

Frequency: intermittent ("happens once in a while").

## Symptom
In the user's screenshot at `2026-12-20 16:12:41 UTC` (`23:12:41 GMT+7`), the VPS Bots `Live Chart: ETHUSDT` (`1h`, `UTC`) showed the tall green `13:00 UTC` bar followed directly by a lone green `16:00 UTC` bar, with `14:00 UTC` and `15:00 UTC` missing.

Querying the VPS bridge `candles` endpoint directly (`sew@42.96.2.248`, `futures_mainnet`, `ETHUSDT`, `1h`) proved the VPS shard has **no gap**:

| Open time (UTC) | Open | High | Low | Close | Volume | In screenshot |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `2026-12-20T12:00:00+00:00` | 1551.78 | 1557.45 | 1548.64 | 1554.62 | 88528.216 | Present |
| `2026-12-20T13:00:00+00:00` | 1554.63 | 1583.46 | 1554.08 | 1563.44 | 461219.622 | Present (tall green bar) |
| `2026-12-20T14:00:00+00:00` | 1563.44 | 1563.60 | 1513.26 | 1523.84 | 728399.866 | **Missing** |
| `2026-12-20T15:00:00+00:00` | 1523.84 | 1535.68 | 1522.00 | 1532.95 | 211824.366 | **Missing** |
| `2026-12-20T16:00:00+00:00` | 1532.94 | 1533.13 | 1530.72 | 1531.38 | 14280.542 | Present (lone green bar) |

The desktop log at `2026-12-20 22:33:41 VN` (`15:33:41 UTC`) showed the initial load stopped at `1797775200.0` (`2026-12-20T14:00:00+00:00`):

```text
2026-12-20 22:33:41,539 - App.Bots.Chart - INFO - Bot uc6bf3 chart: Loading ETHUSDT data from the local database (not live — use Go live to connect).
2026-12-20 22:33:41,539 - App.Bots.Chart - INFO - Bot uc6bf3 chart: Syncing ETHUSDT data from Binance...
2026-12-20 22:33:41,546 - App.ChartCard - INFO - [chart-data] ChartCard(ETHUSDT): loaded 500 candles spanning [1795978800.0, 1797775200.0] | ...
2026-12-20 22:33:41,548 - App.Bots.Chart - INFO - Bot uc6bf3 chart: Opening live stream for ETHUSDT...
2026-12-20 22:33:41,548 - App.LiveCandleChart - INFO - [live-chart] ETHUSDT: CONNECTING -> LIVE on STREAM_STARTED
```

## Root cause
At commit `87ec9a599` (suspected / partial mechanism verified; full gap-recovery design not yet written):

1. All candlestick views share one controller: `MarketChart(LiveCandleChart)` (`src/modules/trading/ui/market/market_chart.py:108`), `DeskChart(LiveCandleChart)` (`src/modules/trading/ui/desk/desk_screen/desk_chart.py:72`), and `BotChart(LiveCandleChart)` (`src/modules/bots/ui/chart/bot_chart.py:62`). Only backtesting statistical widgets (`_drawdown_chart_widget.py`, `_monte_carlo_drawdown_histogram_widget.py`, `_monte_carlo_spaghetti_chart_widget.py`, `_report_comparison_chart_widget.py`) are separate non-candlestick widgets.
2. On the VPS Bots tab, `HostCandleFeed.sync()` (`src/shell/vps_link/host_candle_feed.py:66-74`) is intentionally a no-op (the desktop never fetches Binance directly; it reads the host's closed-candle shard).
3. `LiveCandleChart.apply_candle` delegates straight to `draw_live_candle` (`src/support/charting/live_chart/live_candle_drawing.py:10`) without checking whether the incoming candle's `open_time` skips one or more intervals past the last rendered candle. Once a candle is skipped (because of sleep, link reconnect, or a stale initial snapshot), the gap remains permanently until a manual reload or timeframe switch.

## Fix
- Added `src/support/charting/live_chart/candle_gap_watch.py` (`CandleGapWatch`) to track the last rendered candle's `open_time` and detect when an incoming live candle skips more than one interval ahead (`candle.open_time - last > interval`).
  - Reloads at most once per skipped bar (`_reloaded_for`) so an upstream outage or unflushed shard never triggers a reload storm.
  - Resets `_last_open_time` on history renders and resets both `_last_open_time` and the guard when symbol or timeframe changes.
- Wired `CandleGapWatch` into `src/support/charting/live_chart/live_candle_chart.py` (`LiveCandleChart`), the single shared base class for `MarketChart`, `DeskChart`, and `BotChart` (both local Bots and VPS Bots via `HostCandleFeed`).
  - In `apply_candle`, when live and not already reloading (`self._live and not self._pending`), a detected gap logs `[chart-gap]` at `INFO`, calls `self._restart()` to reload history and re-establish the stream, and returns early instead of drawing a gapped bar.
- Regenerated `src/support/log_view/template_catalogue.json` via `scripts/render_log_templates.py --write` for the `[chart-gap]` log template.

## Regression test
- `tests/unit/support/charting/live_chart/test_live_candle_chart_gap.py`:
  - `test_a_live_candle_that_skips_an_interval_reloads_history_instead_of_leaving_a_gap` — failed before the fix (`AssertionError: assert 2 == (2 + 1)`); passes after with `[chart-gap]`, reload to 4 candles, and return to `LIVE`.
  - `test_a_consecutive_live_candle_does_not_reload_history` — confirms exact next bar does not trigger reload.
  - `test_a_persistent_gap_reloads_only_once_per_skipped_candle` — confirms a second tick for the same skipped bar does not loop reloads.
  - `test_a_gap_on_a_chart_at_rest_does_not_trigger_reload` — confirms a chart in `HISTORY` never reloads on incoming ticks.

## Verification
- Red before fix: `pytest --noconftest tests/unit/support/charting/live_chart/test_live_candle_chart_gap.py -q` → `2 failed, 2 passed` (`assert 2 == (2 + 1)`).
- Positive log proof captured via `--log-cli-level=INFO` (`[chart-gap]` → `LOAD_RESTARTED` → `loaded 4 candles` → `LIVE`).
- `ruff check` & `ruff format --check` on the 3 Python files → passed.
- Green after fix: `pytest --noconftest tests/unit/support/charting/live_chart/ tests/unit/support/log_view/test_the_log_template_catalogue_is_current.py -q` → `123 passed in 13.79s`.
- Pending: independent review, PR and GitHub Actions `ci-local.ps1 -Full`.

## Suggested next steps
1. Fix in the shared `LiveCandleChart` layer (`src/support/charting/live_chart/`) so Market, Desk, Bots, and VPS Bots all benefit from a single mechanism.
2. When `apply_candle` observes `candle.open_time - last_open_time > interval` (debounced/bounded so it cannot loop during outages), trigger a history reload/backfill through `ICandleFeed` (preserving the live stream state and any chart overlays).
3. Also consider triggering a quiet history refresh after `LinkHostWorld` reconnects on the VPS Bots tab.
4. Keep this fix on its own branch/PR after PR #801 (`BUG-285`).
