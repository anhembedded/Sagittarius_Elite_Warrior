# EPIC-050 — Tracking

- **Epic:** [README.md](README.md)
- **Status:** 🔵 Planned
- **Target Completion:** 2027-01-31
- **Renders:** GitHub Markdown, VS Code Mermaid preview, or mermaid.live.

---

## 1. Schedule (Gantt)

```mermaid
gantt
    title EPIC-050 - Runtime Efficiency and Hot-Path Hardening
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m
    todayMarker stroke-width:2px,stroke:#d33,opacity:0.6

    section Wave 1 - UI and VPS Wins
    EPIC-050A BotLogPanel batch and HostLineBar guard      :         a50, 2026-12-30, 2d
    EPIC-050B ACCOUNT cooldown and idle queue view         :         b50, 2026-12-30, 2d
    EPIC-050G ReadOnlyCandleShards handle reuse study      :         g50, 2027-01-01, 1d
    EPIC-050H Wave 1 independent review                    :         h50, after a50 b50 g50, 1d
    Wave 1 exit check                                      :milestone, m1, after h50, 0d

    section Wave 2 - Charting and Sync Cadence
    EPIC-050C Timeframe-aware candle sync design           :         c50, after m1, 2d
    EPIC-050D Chart-gap guard and card reuse               :         d50, after m1, 3d
    EPIC-050F Incremental volume and non-candle design     :         f50, after m1, 2d
    EPIC-050I Wave 2 independent review                    :         i50, after c50 d50 f50, 1d
    Wave 2 exit check                                      :milestone, m2, after i50, 0d

    section Wave 3 - Core Trading Hardening
    EPIC-050E Batch cancel, stop reads, and retry design   :         e50, after m2, 4d
    EPIC-050J Wave 3 real-money safety review              :         j50, after e50, 1d
    Wave 3 exit check                                      :milestone, m3, after j50, 0d
```

---

## 2. Sub-tasks & PR Matrix

| Id | Sub-task | Branch / PR | Risk | Status | Target / Merged |
| :--- | :--- | :--- | :-: | :--- | :--- |
| EPIC-050A | [Coalesce `BotLogPanel` renders and guard `HostLineBar`](incomplete/EPIC-050A_coalesce_bot_log_and_guard_host_line.md) | TBD | 🟢 | 🔵 Planned | 2027-01-02 |
| EPIC-050B | [`ACCOUNT` cooldown and idle queue-view skip](incomplete/EPIC-050B_account_refresh_cooldown_and_idle_queue_view.md) | TBD | 🟢 | 🔵 Planned (Draft) | 2027-01-02 |
| EPIC-050G | [Read-only SQLite handle reuse evaluation](incomplete/EPIC-050G_evaluate_readonly_candle_shard_connection_reuse.md) | TBD | 🟢 | 🔵 Planned | 2027-01-03 |
| EPIC-050H | [Wave 1 independent review (`050A`, `050B`, `050G`)](incomplete/EPIC-050H_review_wave1_ui_and_vps.md) | TBD | 🟢 | 🔵 Planned (Draft) | 2027-01-04 |
| EPIC-050C | [Timeframe-aware candle sync and weight design](incomplete/EPIC-050C_design_timeframe_aware_candle_sync_and_weight.md) | TBD | 🟡 | 🔵 Planned | 2027-01-07 |
| EPIC-050D | [`[chart-gap]` guard and same-symbol `ChartCard` reuse](incomplete/EPIC-050D_chart_gap_reload_guard_and_same_symbol_card_reuse.md) | TBD | 🟡 | 🔵 Planned (Draft) | 2027-01-08 |
| EPIC-050F | [Incremental `VolumeItem` and non-candlestick design](incomplete/EPIC-050F_design_incremental_volume_and_non_candle_live_updates.md) | TBD | 🟡 | 🔵 Planned | 2027-01-07 |
| EPIC-050I | [Wave 2 independent review (`050C`, `050D`, `050F`)](incomplete/EPIC-050I_review_wave2_charting_and_sync.md) | TBD | 🟡 | 🔵 Planned (Draft) | 2027-01-09 |
| EPIC-050E | [Core Grid batch cancel, Stop reads, `fsync`, and retry design](incomplete/EPIC-050E_design_core_grid_batch_cancel_stop_reads_and_retry.md) | TBD | 🔴 | 🔵 Planned | 2027-01-14 |
| EPIC-050J | [Wave 3 real-money safety review (`050E`)](incomplete/EPIC-050J_review_wave3_core_trading.md) | TBD | 🔴 | 🔵 Planned (Draft) | 2027-01-15 |

---

## 3. Milestone & Status Log

| Date | Item | Event & Outcome |
| :--- | :--- | :--- |
| 2026-12-29 | Spec | Epic scaffolded at `e1031b44c` with 7 children covering all verified VPS, bridge, charting, core trading, and UI findings. |
| 2026-12-29 | Review task | Added `EPIC-050H` (`Task type: Review`, Draft) to audit all designs and final epic exit evidence. |
| 2026-12-29 | Review split | Replaced single final review with per-wave reviews: `EPIC-050H` (Wave 1), `EPIC-050I` (Wave 2), `EPIC-050J` (Wave 3). |
| 2026-12-29 | PR #817 fixes | Reconciled `050B` with `BOT-241` E6 (`Draft`), locked `050A` batch signal contract, added `Source:` translations, synced `(Draft)` badges, line numbers, and `rubric.md` inputs. |

---

## 4. Blockers & Dependencies

| Blocker / Dependency | Impacted Tasks | Resolution / Owner | Status |
| :--- | :--- | :--- | :--- |
| None | — | All children can begin independently by wave. | ✅ Resolved |
