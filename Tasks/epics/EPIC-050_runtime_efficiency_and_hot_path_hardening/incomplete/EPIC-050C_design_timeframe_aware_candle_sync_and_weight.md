# EPIC-050C — Design timeframe-aware VPS candle sync cadence and weight accounting

**Status:** 🔵 Backlog
**Task type:** Design
**Reasoning demand:** Medium — trades off freshness of higher-timeframe shards, REST weight budget, and `MarketRecorder` in-memory folding.
**Readiness:** Ready — Design task grounded in exact source locations at commit `e1031b44c`.
**Source:** Owner request (2026-12-29): *"vậy giờ bạn check xem xem . đón xem sẽ có cơ chết nào ko tối ưu, list ra , sau đó check tui nó thử"* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "Check and predict what mechanisms might be suboptimal, list them, and verify them." / "Create one epic task for everything you discovered."
**Risk:** 🟡 — affects VPS candle freshness shown on the desktop chart and weight-ceiling budget accuracy.
**Complexity:** M — spans `ExchangeBotReadRefresh._sync_candles`, `vps_refresh_costs.py`, `market_data` sync, and `MarketRecorder`.
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
At commit `e1031b44c`:
- `ExchangeBotReadRefresh._sync_candles()` (`exchange_bot_read_refresh.py:256-265`) loops through all 5 `DEFAULT_CHART_TIMEFRAMES = ("1m", "5m", "15m", "1h", "1d")` with `CANDLES_BACK = 1000` on every `CANDLES` job (`CANDLES_EVERY_S = 300.0`).
- `1d` bars close once per day and `1h` bars once per hour, yet all 5 timeframes are requested every 5 minutes.
- `UNMEASURED_KINDS = frozenset({ReadKind.CANDLES})` (`vps_refresh_costs.py:72-75`) charges a flat `PLANNING_WEIGHT[ReadKind.CANDLES] = 50` regardless of whether sync actually hit the exchange or returned 0 new rows.
- `measured_weight()` (`vps_refresh_costs.py:84-89`) returns total IP `after.used` whenever a read crosses a minute boundary (documented conservative over-statement).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Higher timeframes (`1h`, `1d`) are re-synced every 5 minutes with `CANDLES_BACK = 1000` even when no new bar closed. | Single flat `CANDLES_EVERY_S = 300.0` schedule for all 5 timeframes. |
| PRB-2 | `CANDLES` always deducts 50 planned weight from the venue ceiling even when sync was partial or cached. | `market_data`'s REST client bypasses `ExchangeCallPolicy`'s weight meter (`UNMEASURED_KINDS`). |
| PRB-3 | `measured_weight()` over-states weight when a read straddles `:00`, potentially idling the venue longer than needed. | Minute-boundary branch returns full `after.used` (includes unrelated bot traffic). |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/application/services/host_reads/exchange_bot_read_refresh.py` | `CANDLES_BACK`, `_sync_candles` (`#L116`, `#L242-L266`) | Authoritative | `e1031b44c` |
| `src/core/vo/market_timeframes.py` | `DEFAULT_CHART_TIMEFRAMES` (`#L23`) | Authoritative | `e1031b44c` |
| `src/modules/operations/application/vps_refresh_work.py` | `CANDLES_EVERY_S` (`#L28-L29`) | Authoritative | `e1031b44c` |
| `src/modules/operations/application/vps_refresh_costs.py` | `PLANNING_WEIGHT`, `UNMEASURED_KINDS`, `measured_weight` (`#L60-L91`) | Authoritative | `e1031b44c` |
| `src/modules/operations/application/market_recorder.py` | `MarketRecorder` (`#L1-L100`) | Reference | `e1031b44c` |

### 1.4 Scope
- **In scope:** Produce a decision record under `../decisions/` comparing options for per-timeframe sync cadence, smaller incremental `start_time` lookback vs `CANDLES_BACK = 1000`, actual vs planned weight charging for `CANDLES`, and whether `measured_weight()` should remain conservative.
- **Out of scope:** Code edits (handled in a follow-up `Execution` child after the decision record is accepted).
- **Invariants to preserve:** Charts on the VPS tab must still fill gaps after host downtime/restart; `market_data` must never bypass the 70 % routine gate (`meter.read().routine_open`).

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Reduction in redundant REST kline requests per symbol per hour | Measured from request plan table across 5 timeframes | PRB-1 |
| CR-2 | Restart gap recovery correctness | All 5 shards still backfill cleanly after downtime | PRB-1 |
| CR-3 | Ceiling safety | No risk of exceeding 70 % routine gate | PRB-2, PRB-3 |

## 3. Acceptance criteria
- [ ] 1. A decision record `../decisions/DECISION_<date>_candle_sync_cadence.md` compares at least: (a) per-timeframe minimum sync interval (e.g. only when bar close is overdue or shard gap exists), (b) shrinking `CANDLES_BACK` on warm syncs, and (c) routing `market_data` kline sync through weight metering vs keeping flat planned weight scaled by timeframes actually synced.
- [ ] 2. `measured_weight()` minute-boundary trade-off is explicitly marked `keep` or `change` with justification.
- [ ] 3. Follow-up `Execution` child contract is defined (or marked unnecessary) with exact file targets.

## 3a. Reuse
None: Design task producing a decision record only.

## 4. Approach

### 4.1 Selected solution
To be locked in the decision record; candidate options:
- **OPT-A:** Per-timeframe `(venue, symbol, timeframe)` last-sync timestamp, only syncing a timeframe once `now - last >= min(timeframe.to_seconds(), cap)` (plus initial backfill on cold start).
- **OPT-B:** Keep `CANDLES_EVERY_S = 300.0` for `1m`/`5m` and scale `CANDLES_BACK` dynamically from the shard's latest `open_time`.
- **OPT-C:** Route `market_data` host sync through `IVenueWeightMeter` or charge `10 * synced_timeframes`.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `market_data_sync_service.py` | Confirm whether `sync()` already skips up-to-date ranges or always calls REST | Accurate request-cost baseline |
| 2 | `../decisions/` | Write decision record evaluating OPT-A / B / C against CR-1..3 | Owner-reviewable ADR |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** If `market_data`'s sync already skips redundant calls without hitting Binance, record that finding and narrow scope strictly to `UNMEASURED_KINDS` weight charging.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/DECISION_<date>_candle_sync_cadence.md` | New decision record |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–3 | `python scripts/check_skill_prompt_references.py` & manual review | docs | Decision record complete, linked from epic README | Not done | Not done |

- **Review:** Owner review of decision record before spawning execution PR.

## 7. Docs touched
`Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/` (new decision record); `Docs/MODULES/operations/` updated in follow-up execution task.

## Implementation notes (written when done)
Not started yet.
