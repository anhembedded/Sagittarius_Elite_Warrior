# EPIC-050D — Stop pointless `[chart-gap]` reloads on `HostCandleFeed` and evaluate `ChartCard` reuse across same-symbol switches

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Medium — needs careful handling of `stream_owner`, `BotOverlay`, `older_candles`, and `CandleGapWatch` across timeframe/bot switches.
**Readiness:** Draft — confirm whether `ChartCard` reuse is worth the ownership/lifecycle complexity before implementation; the `[chart-gap]` guard portion has clear requirements.
**Source:** Owner request (2026-12-29): *"tui nghĩ là chỉ cần dùng 1 chart cho các bot cùng symboy cùng sàn thui kiẻm tra, tui sợ mỗi bot 1 chart thì ko tối ưu"* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "I think we only need 1 chart for bots with the same symbol and venue; check if 1 chart per bot is suboptimal." / "Create one epic task for everything you discovered."
**Risk:** 🟡 — touches `LiveCandleChart` lifecycle (`BUG-150`, `BUG-172`, `BUG-286`, `BUG-288`) and `BotChartHost` ownership.
**Complexity:** M — spans `candle_gap_watch.py`, `live_candle_chart.py`, and `bot_chart_host.py`.
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
At commit `e1031b44c`:
1. `CandleGapWatch` (`candle_gap_watch.py:48-65`) remembers only one `_reloaded_for: datetime | None`, and `LiveCandleChart._on_timeframe_changed()` (`live_candle_chart.py:372`) resets it on every timeframe change. On `HostCandleFeed`, `sync()` is a no-op (`host_candle_feed.py:66-74`), so when the VPS shard is missing recent bars (as seen in the 2026-12-27 log: `1h gap detected (2026-12-26T18:00:00 -> 2026-12-27T04:00:00)` at `11:44:16` and again at `11:44:26`), switching timeframes or reloading re-reads the exact same stale 500 candles and redraws the whole chart for nothing.
2. `BotChartHost.show()` (`bot_chart_host.py:114-143`) checks `holds(bot)` strictly by `bot.bot_id`. Although only one `BotChart` exists at a time (never one per bot), switching between two bots on the same `(venue, symbol)` (e.g. one stopped/draft and one active, or across venues) destroys `ChartCard`, discards zoom/pan and backfilled `older_candles`, and re-calls `candles` over the SSH bridge.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | `[chart-gap]` repeatedly reloads history for the same unresolved gap after timeframe switches and wastes SSH RPCs when `HostCandleFeed.sync()` is a no-op. | `CandleGapWatch` resets `_reloaded_for` on every timeframe change and tracks no per-interval `(interval, last_open_time)` or unchanged-response guard. |
| PRB-2 | Switching between two bots on the same `(venue, symbol)` destroys and rebuilds `ChartCard`, losing zoom/backfill and issuing a redundant `candles` RPC. | `BotChartHost.holds(bot)` compares `bot.bot_id` only instead of considering `(venue, symbol)` reuse (while keeping `stream_owner`, notices, and `BotOverlay` strictly bot-scoped). |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/support/charting/live_chart/candle_gap_watch.py` | `CandleGapWatch` (`#L27-L65`) | Authoritative | `e1031b44c` |
| `src/support/charting/live_chart/live_candle_chart.py` | `_on_timeframe_changed`, `on_live_candle`, `_render_history` (`#L250-L395`) | Authoritative | `e1031b44c` |
| `src/shell/vps_link/host_candle_feed.py` | `HostCandleFeed.sync`, `load_history` (`#L66-L80`) | Authoritative | `e1031b44c` |
| `src/modules/bots/ui/bots_screen/bot_chart_host.py` | `BotChartHost.holds`, `show` (`#L105-L145`) | Authoritative | `e1031b44c` |

### 1.4 Scope
- **In scope:** Prevent repeated `[chart-gap]` reloads for the same `(interval, candle.open_time)` or when the reloaded history still ends at the exact same `last_open_time`; decide and (if clean) implement `ChartCard` reuse for matching `(venue, symbol)` in `BotChartHost` without cross-bot leakage of `BotOverlay`, log attribution, or failure notices.
- **Out of scope:** Changing `HostCandleFeed.sync()` to hit Binance directly (forbidden by `EPIC-047` D1).
- **Invariants to preserve:** `BOT-126` stream owner scoping, `BUG-150` cancellation silence, `BUG-172` venue isolation, `BUG-286` legitimate gap reload when exchange/host actually has new bars, `BUG-288` offline refusal handling.

## 2. Acceptance criteria
- [ ] 1. Switching `1h -> 15m -> 1h` while the same unresolved gap persists on `1h` does not trigger a second `[chart-gap]` reload for that identical `(symbol, interval, gap_open_time)`.
- [ ] 2. If a `[chart-gap]` reload returns history whose latest `open_time` did not advance, subsequent ticks for that same gap do not re-trigger another reload.
- [ ] 3. Either (a) `BotChartHost` reuses `ChartCard` across same-`(venue, symbol)` bots while rebinding `BotOverlay`, log attribution, and failure notices cleanly, or (b) this task explicitly records why keeping `ChartCard` per `bot_id` is safer (remember `other_active_bot` forbids two active bots on one `(venue, symbol)`).
- [ ] 4. All `tests/unit/support/charting/live_chart/` and `tests/unit/modules/bots/ui/` tests pass.

## 3a. Reuse
Checked `.claude/rules/capabilities.md` — extends existing `CandleGapWatch` and `BotChartHost`; no new widget needed.

## 4. Approach

### 4.1 Selected solution
- Track `_reloaded_for: dict[str, datetime]` keyed by interval (cleared on symbol change / `reset()`) and keep the entry across timeframe switches; optionally record the last history tail when a gap reload did not advance `last_open_time`.
- For `BotChartHost`, decide during DoR refinement whether same-`(venue, symbol)` reuse stays clean given `stream_owner = bot.<id>` and `charting.live_stream.<owner>` failure notice keys.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `candle_gap_watch.py` → `CandleGapWatch` | Key reload suppression by interval and skip unchanged-tail repeats | Eliminates duplicate `[chart-gap]` reloads |
| 2 | `live_candle_chart.py` → `_on_timeframe_changed` | Preserve per-interval reload guard when switching back and forth | No redundant SSH `candles` RPC |
| 3 | `bot_chart_host.py` → `BotChartHost` | Decide & apply (or decline with rationale) `ChartCard` reuse for same `(venue, symbol)` | Clean ownership with no leakage |
| 4 | Unit tests | Add regression tests for timeframe bounce and stale-tail gap reload | Pass cleanly |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** If reusing `ChartCard` across two `bot_id`s leaks `stream_owner` notices or `BotOverlay` state, drop the reuse part and record that verdict while shipping the `[chart-gap]` guard.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/support/charting/live_chart/candle_gap_watch.py` | Per-interval gap-reload suppression |
| `src/support/charting/live_chart/live_candle_chart.py` | Keep gap guard across timeframe changes |
| `src/modules/bots/ui/bots_screen/bot_chart_host.py` | Optional same-`(venue, symbol)` card reuse |
| `tests/unit/support/charting/live_chart/...` | Gap-watch regression tests |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–2 | `pytest tests/unit/support/charting/live_chart/ -q` | unit | No duplicate `[chart-gap]` on bounce or stale shard | Not done | Not done |
| 3 | `pytest tests/unit/modules/bots/ui/ -k "chart_host" -q` | unit | No cross-bot overlay/notice leak (or explicit decline recorded) | Not done | Not done |
| 4 | `ci-local.ps1 -Full` on PR | unit/rest | PASS | Not done | Not done |

- **Review:** Independent full-rubric reviewer session at PR push (`ONBOARDING.md` §7).

## 7. Docs touched
none, unless `BotChartHost` ownership semantics change (then update `Docs/MODULES/bots/`).

## Implementation notes (written when done)
Not started yet.
