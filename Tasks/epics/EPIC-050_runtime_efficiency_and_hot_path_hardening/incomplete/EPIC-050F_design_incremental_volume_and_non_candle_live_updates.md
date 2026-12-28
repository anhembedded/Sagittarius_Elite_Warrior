# EPIC-050F — Design incremental `VolumeItem` ticks, non-candlestick live fast-path, and prepend LOD updates

**Status:** 🔵 Backlog
**Task type:** Design
**Reasoning demand:** Medium — needs simple profiling data on live ticks (1,000–5,000 candles) before committing to extra complexity in `support/charting`.
**Readiness:** Ready — Design task grounded in exact source locations at commit `e1031b44c`.
**Source:** Owner request (2026-12-29): *"Check thêm phần UI nữa đi."* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "Check the UI part too." / "Create one epic task for everything you discovered."
**Risk:** 🟡 — chart rendering code shared across Desk, Market, Backtest, and Bots screens.
**Complexity:** M — spans `volume_renderer.py`, `chart_card.py`, and `chart_lod.py`.
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
At commit `e1031b44c`, `FastCandlestickItem` already has an `O(log N)` viewport-windowed render path and `O(1)` live-tick update. Three sibling paths remain unoptimized:
1. `VolumeItem.update_live()` (`volume_renderer.py:84-160`) bumps `_data_revision`, breaks `_last_applied_signature`, allocates brand-new `x`, `height`, and `brushes` lists for every visible bar, and calls `BarGraphItem.setOpts(...)` on every single live tick.
2. `ChartCard.update_last_candle()` (`chart_card.py:435-450`, `#L505-L513`) falls back to `_render_chart_type()` for `heikin_ashi`, `line`, and `area`, copying `list(self._raw_history) + [live_candle]`, recomputing `to_heikin_ashi`, and calling `generate_picture()` (rebuilding the entire LOD pyramid) on every live tick.
3. `ChartCard.prepend_historical_data()` and `prepend_historical_volume()` (`chart_card.py:402-433`) concatenate lists, reconstruct volume tuples via `as_tuples()`, and rebuild both LOD pyramids from scratch on every left-pan backfill.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Every live volume tick allocates lists and pushes all visible bars through `setOpts()`. | `BarGraphItem` has no tail-only update path in `VolumeItem._apply`. |
| PRB-2 | Non-candlestick modes do `O(N)` work + full LOD rebuild on every live tick. | Only `CANDLESTICK` keeps a separate `live_candle` tail fast-path. |
| PRB-3 | Left-pan pagination rebuilds full history arrays and LOD pyramids. | No prepend-aware LOD merge / tuple reuse in `VolumeItem`. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/support/charting/chart_card/volume_renderer.py` | `VolumeItem.update_live`, `_apply`, `_update_lod_tail` (`#L84-L201`) | Authoritative | `e1031b44c` |
| `src/support/charting/chart_card/chart_card.py` | `prepend_historical_data`, `prepend_historical_volume`, `update_last_candle`, `_render_chart_type` (`#L402-L515`) | Authoritative | `e1031b44c` |
| `src/support/charting/chart_card/candlestick_item.py` | `update_live_candle` (`#L254-L263`) | Reference | `e1031b44c` |

### 1.4 Scope
- **In scope:** Measure tick render cost (ms) at 500 and 5,000 candles across candlestick, Heikin Ashi, line, and area modes plus left-pan prepend; write a short decision record choosing which optimizations pay for their complexity.
- **Out of scope:** Code changes (split into focused Execution PR(s) afterward).
- **Invariants to preserve:** Visual parity on all 4 chart modes; no regression on `BUG-035` prepend zoom preservation.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Live-tick frame time at 5,000 candles | Measured offscreen benchmark (before vs target) | PRB-1, PRB-2 |
| CR-2 | Prepend cost at 5,000 candles | Measured ms per 500-candle prepend | PRB-3 |

## 3. Acceptance criteria
- [ ] 1. Offscreen micro-benchmark numbers captured for PRB-1, PRB-2, and PRB-3 at 500 and 5,000 candles.
- [ ] 2. Decision record `../decisions/DECISION_<date>_chart_live_and_prepend_perf.md` marks each of PRB-1..3 `optimize` or `defer (measured negligible)`.

## 3a. Reuse
None: Design/measurement task only.

## 4. Approach

### 4.1 Selected solution
To be settled from the micro-benchmark numbers (avoid premature complexity if a path is already sub-millisecond).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | Scratch offscreen benchmark script | Time `update_last_candle`, `update_last_volume`, and `prepend_historical_*` at 500 & 5,000 candles | Real ms measurements |
| 2 | `../decisions/` | Write decision record with `optimize` / `defer` verdicts | Ready for review |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** If Qt offscreen cannot represent pyqtgraph paint cost accurately, note that limitation and mark the affected metric as needing a desktop check.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/DECISION_<date>_chart_live_and_prepend_perf.md` | New decision record |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–2 | `python scripts/check_skill_prompt_references.py` & manual review | docs | Benchmarks recorded and verdicts justified | Not done | Not done |

- **Review:** Owner review before spawning execution PR(s).

## 7. Docs touched
`Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/` (new decision record).

## Implementation notes (written when done)
Not started yet.
