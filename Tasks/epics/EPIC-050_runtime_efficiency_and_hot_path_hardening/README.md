# EPIC-050 — Runtime Efficiency & Hot-Path Hardening Across VPS, Charting, Core Trading, and UI

- **Status:** 🔵 Planned
- **Repositories:** Elite
- **Origin:** Owner request (2026-12-29): *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "Create one epic task for everything you discovered." Follows the cross-layer audit executed at commit `e1031b44c` across VPS facts refresh, SSH bridge candle serving, desktop charting, core Grid trading execution, and Bots/VPS UI widgets.
- **North star:** No dedicated `Docs/` design yet; findings are pinned to source symbols at commit `e1031b44c` inside each child task contract under `incomplete/`.
- **Phases:** Charter: skipped — bounded efficiency and latency improvements grounded in direct code measurements at `e1031b44c`; no new product direction or cross-repo change · Discover: skipped — all findings were already surveyed directly in source across VPS, charting, core trading, and UI at `e1031b44c` · De-risk: skipped — batch-cancel, candle-sync cadence, and SQLite handle-reuse assumptions are verified inside their Design children (`EPIC-050C`, `EPIC-050E`, `EPIC-050G`) · Decisions: deferred — design records will be written by `EPIC-050C`, `EPIC-050E`, `EPIC-050F`, and `EPIC-050G` before their follow-up Execution PRs
- **Tracking:** [TRACKING.md](TRACKING.md)
- **Dependencies:** None (all discoveries sit on `master-warrior` at `e1031b44c`).

---

## 1. Decisions already made
1. Do not weaken safety invariants while optimizing: keep `ExchangeCallPolicy.run_once` for order submits, keep the 70 % / 90 % `EXIT_GUARD` reserve, keep `BUG-266` pre-submit `owing()` persistence unless replaced by an equally crash-safe mechanism, and never cancel another owner's orders on a shared symbol (`other_active_bot` already forbids two active bots on the same `(venue, symbol)`).
2. Keep what is already optimized: `BotPriceWatch` WebSocket owner ref-counting, `_candles_at[(venue, symbol)]` 300 s dedup, `SharedPlannerReads` (`BOT-243`, 30 s TTL), `SharedMarkReads` (`BOT-221`), `MarketRecorder` tick-folding without extra connections, single `BotChart` instance in `BotChartHost`, `FastCandlestickItem` viewport windowing, `BotsPresenter` 150 ms coalescing, and `QPalette`-based `tone_label.py`.

## 2. Goals — measurable
| Metric | Today (measured 2026-12-29 at `e1031b44c`) | When the epic is done |
| :--- | :-: | :-: |
| `BotLogPanel` full `setPlainText()` calls per 100-line VPS log chunk | 100 calls (1 per line, resets scroll to bottom) | 1 batched update per chunk (preserves scroll when user scrolled up) |
| `HostLineBar` redundant `show_notice()` + `line_drawn` emissions when unchanged | 1/s unconditionally | 0 while `(kind, text, ok)` is unchanged |
| `ACCOUNT` pulls on back-to-back asked refreshes on one venue | 0 s cooldown (pulled on every bot click) | Cooldown decided and applied without breaking `BOT-241` E6 (`Draft` in `050B`) |
| `ExchangeBotReadRefresh._sync_candles()` requests per symbol per 300 s | All 5 `DEFAULT_CHART_TIMEFRAMES` (`1m, 5m, 15m, 1h, 1d`), `CANDLES_BACK = 1000`, flat 50 weight | Timeframe-aware cadence (long bars not re-synced every 5 min) + reviewed weight accounting |
| `[chart-gap]` reloads on `HostCandleFeed` when switching timeframes or shard is stale | Repeats on every timeframe switch; re-reads unchanged stale shard | At most 1 reload per unseen gap timestamp; no pointless loop when host shard is unchanged |
| `GridStopSequence.run()` calls when 0 open tagged orders exist | 2× `register()`, 2× `tagged_open_orders()` | 1× `register()` when step 2 found 0 open orders; design locked for batch cancel & retry decoupling |
| `VolumeItem.update_live()` and non-candlestick live tick cost | Full visible-slice `setOpts()` every tick; `O(N)` rebuild for Heikin Ashi / line / area | Design locked to update tail bar incrementally (or measured budget) |
| `ReadOnlyCandleShards._rows()` SQLite connects per RPC | 1 open + close per `candles` call | Evaluated and locked (reuse safely or keep if measured negligible) |

## 3. Sub-tasks, ordered by risk
| Id | Task | Repo | Depends on | Risk | Status |
| :--- | :--- | :--- | :--- | :-: | :--- |
| [EPIC-050A](incomplete/EPIC-050A_coalesce_bot_log_and_guard_host_line.md) | Coalesce `BotLogPanel` renders and guard `HostLineBar` no-op refreshes | Elite | None | 🟢 | Planned |
| [EPIC-050B](incomplete/EPIC-050B_account_refresh_cooldown_and_idle_queue_view.md) | Add `ACCOUNT` cooldown in `FactsRefresher._take_requests()` and skip idle queue-view rebuilds | Elite | None | 🟢 | Planned (Draft) |
| [EPIC-050G](incomplete/EPIC-050G_evaluate_readonly_candle_shard_connection_reuse.md) | Design/evaluate read-only SQLite handle reuse in `ReadOnlyCandleShards` | Elite | None | 🟢 | Planned |
| [EPIC-050H](incomplete/EPIC-050H_review_wave1_ui_and_vps.md) | Independent review of Wave 1 (`050A`, `050B`, `050G`) | Elite | `050A`, `050B`, `050G` | 🟢 | Planned (Draft) |
| [EPIC-050C](incomplete/EPIC-050C_design_timeframe_aware_candle_sync_and_weight.md) | Design timeframe-aware VPS candle sync cadence and weight accounting | Elite | None | 🟡 | Planned |
| [EPIC-050D](incomplete/EPIC-050D_chart_gap_reload_guard_and_same_symbol_card_reuse.md) | Stop pointless `[chart-gap]` reloads on `HostCandleFeed` and evaluate `ChartCard` reuse across same-symbol switches | Elite | None | 🟡 | Planned (Draft) |
| [EPIC-050F](incomplete/EPIC-050F_design_incremental_volume_and_non_candle_live_updates.md) | Design incremental `VolumeItem` ticks, non-candlestick live fast-path, and prepend LOD updates | Elite | None | 🟡 | Planned |
| [EPIC-050I](incomplete/EPIC-050I_review_wave2_charting_and_sync.md) | Independent review of Wave 2 (`050C`, `050D`, `050F`) | Elite | `050C`, `050D`, `050F` | 🟡 | Planned (Draft) |
| [EPIC-050E](incomplete/EPIC-050E_design_core_grid_batch_cancel_stop_reads_and_retry.md) | Design safe batch cancel, redundant Stop read elimination, `fsync` cost, and worker retry-sleep decoupling | Elite | None | 🔴 | Planned |
| [EPIC-050J](incomplete/EPIC-050J_review_wave3_core_trading.md) | Independent real-money safety review of Wave 3 (`050E`) | Elite | `050E` | 🔴 | Planned (Draft) |

## 4. Phase exit criteria
| Phase | Required outcome | Evidence required to close |
| :--- | :--- | :--- |
| Wave 1 — Low-risk UI & VPS wins (`050A`, `050B`, `050G`, review `050H`) | `BotLogPanel` batches updates, `HostLineBar` skips unchanged redraws, `ACCOUNT` has cooldown on asked refreshes, idle queue-view skips redundant rebuilds, and SQLite handle reuse has a written verdict | Merged PRs with green `ci-local.ps1 -Full`, per-PR reviews, and Wave 1 review `EPIC-050H` `Verdict: PASS` |
| Wave 2 — Charting & Candle sync (`050C`, `050D`, `050F`, review `050I`) | Designs locked for candle sync cadence / weight accounting and incremental chart rendering; `[chart-gap]` no longer loops on unchanged `HostCandleFeed` shards | Design records under `decisions/`, merged `050D` PR with green CI, and Wave 2 review `EPIC-050I` `Verdict: PASS` |
| Wave 3 — Core trading execution (`050E`, review `050J`) | Decision record settles batch cancel (`origClientOrderIdList`), Stop second-`register()` skip, `ExchangeCallPolicy` retry sleep impact, `fsync` cost, and `GridReconciler` history overlap | Wave 3 real-money safety review `EPIC-050J` `Verdict: PASS` and owner sign-off before any follow-up Execution PR |

## 5. Out of scope
- Disabling or weakening `run_once` order submission, `EXIT_GUARD` reserve ratios, `BUG-266` crash-safety guarantees, or `other_active_bot` exclusive symbol leases.
- Skipping `ci-local.ps1 -Full` on documentation-only PRs (kept deliberately per single-gate CI policy).
- Persisting `sew-bridge` stderr to disk on the VPS (deliberately streamed to desktop over `sshd`).
- Live VPS service updates or `fail2ban` hardening (already completed separately).

## Notes (newest first)
- **2026-12-29** — Addressed PR #817 review: reconciled `EPIC-050B` cooldown wording with `BOT-241` E6 and downgraded `050B` to `Draft`, locked `EPIC-050A` signal contract and lint check row, added English translations to `Source:` quotes, synced `(Draft)` labels on `050D`, corrected minor line numbers, and added `rubric.md` to `050I`/`050J` required inputs.
- **2026-12-29** — Split the single final review into per-wave independent review tasks: `EPIC-050H` (Wave 1 UI & VPS), `EPIC-050I` (Wave 2 charting & candle sync), and `EPIC-050J` (Wave 3 core trading real-money safety).
- **2026-12-29** — Added `EPIC-050H` (`Task type: Review`, Draft) for the independent final review of all `EPIC-050` designs, invariants, and exit evidence.
- **2026-12-29** — Epic scaffolded at `e1031b44c` capturing all verified VPS, bridge, charting, core trading, and UI efficiency findings.
