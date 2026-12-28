# EPIC-050E — Design safe batch cancel, redundant Stop read elimination, `fsync` cost, and worker retry-sleep decoupling

**Status:** 🔵 Backlog
**Task type:** Design
**Reasoning demand:** High — real-money order execution, crash recovery (`BUG-266`), manual user orders on shared symbols, and single-threaded actor liveness interact directly here.
**Readiness:** Ready — Design task grounded in exact source locations at commit `e1031b44c`; zero code changes until the owner accepts the decision record.
**Source:** Owner request (2026-12-29): *"thế còn các cơ chế cốt lỗi giao dịch thì sao?"* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "What about the core trading mechanisms?" / "Create one epic task for everything you discovered."
**Risk:** 🔴 — real-money execution paths (`GridStartSequence`, `GridHousekeeping`, `GridStopSequence`, `GridLadderPlacer`, `GridReconciler`, `ExchangeCallPolicy`, `JsonBotStore`).
**Complexity:** L — touches core Grid lifecycle, Binance REST adapters, and persistence format.
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
Core-trading code audit at commit `e1031b44c` found five real latency / I/O / round-trip bottlenecks alongside strong intentional safety invariants:
1. **Sequential 1-order/1-REST + per-rung `os.fsync`:** `GridStartSequence._place_ladder()` (`grid_start_sequence.py:204-227`) and `GridHousekeeping.cancel_tagged()` (`grid_housekeeping.py:81-102`) send one order or cancel at a time and call `state.update(...)` → `JsonBotStore.save()` (full JSON rewrite with `indent=2, sort_keys=True` + `os.fsync` + `replace`) on every rung. Adapters already expose `cancel_all_open_orders`, which **cannot** be used blindly because a symbol may hold the user's manual orders; Futures supports targeted batch cancels by `origClientOrderIdList`.
2. **Duplicate reads in `GridStopSequence.run()`:** `grid_stop_sequence.py:104-124` and `_confirm` (`#L168-L176`) call `register()` twice (before and after `cancel_tagged()` on `CLOSE_AT_MARKET`, even if step 2 found 0 open tagged orders!) and `tagged_open_orders()` 2–3 times.
3. **Inline blocking retry sleep on bot worker:** `ExchangeCallPolicy._run()` (`exchange_call_policy.py:64-66`, `#L163-L184`) sleeps `(0.5, 1.0, 2.0)` = up to 3.5 s directly on the bot's single-threaded worker queue on every transient read/cancel error, blocking queued ticks, fills, and Stop requests behind it.
4. **Double `fsync` per counter order:** `GridLadderPlacer.save_owing()` (`grid_ladder_placer.py:79-118`) persists `owing()` + `fsync` before submit and `settled`/`accepted` + `fsync` after submit (`BUG-266` crash safety). Cost grows with bot JSON size.
5. **History read overlap during reconcile:** `GridReconciler.compare_with_exchange()` (`grid_reconciler.py:169-195`) runs `settings_check()` → `tagged_open_orders()` → `register()` → `_read_records()` sequentially. Ordering `open_orders` before `register()` is intentional (PR 431 race fix), but overlap between `register()`'s history fetch and `_read_records()` needs verification against `cached_history_reader.py`.

*(Note: `other_active_bot.py` already forbids two active bots on the same `(venue, symbol)`, so exclusive lease invariants must remain intact.)*

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Emergency Stop / large-grid Start takes `N * (RTT + fsync)`. | Single-order REST loop + full JSON `fsync` per rung instead of targeted batch cancel / batched post-state write. |
| PRB-2 | Stop makes redundant `register()` and `tagged_open_orders()` calls when 0 orders were open to cancel. | `GridStopSequence.run()` calls `register()` a second time unconditionally on `CLOSE_AT_MARKET`. |
| PRB-3 | Transient read/cancel errors freeze a bot's actor queue for up to 3.5 s (+ HTTP timeout) per call. | `ExchangeCallPolicy._run()` calls `self._sleep(delay)` synchronously on the worker thread. |
| PRB-4 | `JsonBotStore.save()` rewrites indented full bot JSON with `os.fsync` twice per counter order. | File-per-bot indented JSON rewrite; no append-only WAL or compact serialization evaluated. |
| PRB-5 | Possible duplicate exchange history fetches between `register()` and `_read_records()`. | Reconcile does not yet verify whether `cached_history_reader.py` deduplicates those overlapping windows. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/application/kinds/grid/start/grid_start_sequence.py` | `_place_ladder`, `_place` (`#L204-L227`) | Authoritative | `e1031b44c` |
| `src/modules/bots/application/kinds/grid/grid_housekeeping.py` | `cancel_tagged` (`#L81-L102`) | Authoritative | `e1031b44c` |
| `src/modules/bots/application/kinds/grid/stop/grid_stop_sequence.py` | `run`, `_confirm` (`#L106-L176`) | Authoritative | `e1031b44c` |
| `src/modules/bots/application/kinds/grid/grid_ladder_placer.py` | `save_owing`, `_place` (`#L79-L118`) | Authoritative | `e1031b44c` |
| `src/modules/bots/application/kinds/grid/recovery/grid_reconciler.py` | `compare_with_exchange`, `_read_records` (`#L168-L265`) | Authoritative | `e1031b44c` |
| `src/modules/trading/adapters/binance/exchange_call_policy.py` | `READ_RETRY_DELAYS_SECONDS`, `_run` (`#L64-L66`, `#L171-L190`) | Authoritative | `e1031b44c` |
| `src/modules/bots/adapters/persistence/json_bot_store.py` | `JsonBotStore.save` (`#L51-L65`) | Authoritative | `e1031b44c` |
| `src/modules/trading/adapters/binance/cached_history_reader.py` | full file | Reference | `e1031b44c` |
| `src/modules/trading/adapters/binance/futures_trading_client.py` | `cancel_all_orders` (`#L210-L242`) | Reference | `e1031b44c` |
| `src/modules/bots/application/services/lifecycle/other_active_bot.py` | `other_active_bot` (`#L1-L60`) | Reference | `e1031b44c` |

### 1.4 Scope
- **In scope:** Measure actual bot JSON file sizes and `cached_history_reader.py` hit rates; evaluate targeted batch cancel (Futures `DELETE /fapi/v1/batchOrders` by `origClientOrderIdList`, max 10/call), skipping second `register()` when `cancel_tagged()` saw 0 open orders, retry-sleep trade-offs, and `JsonBotStore` serialization/WAL options; publish a decision record splitting accepted items into separate small Execution PRs.
- **Out of scope:** Any live-trading code edits during this Design task; any relaxation of `run_once`, `EXIT_GUARD` reserve (70 % / 90 %), `BUG-266`, or PR 431's `open_orders`-before-`register()` race guard.
- **Invariants to preserve:** Never cancel an order without the bot's tag; never retry order submissions automatically; never derive exposure from stale state when an open order may have filled during cancel.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Stop latency & REST call count on 20-rung Futures grid | Compare sequential vs batch cancel + skipping redundant `register()` | PRB-1, PRB-2 |
| CR-2 | Zero regression on crash safety (`BUG-266`) and manual-order isolation | Explicit failure-mode matrix per option | PRB-1, PRB-4 |
| CR-3 | Actor queue responsiveness during transient errors | Compare keeping `(0.5, 1.0, 2.0)` vs shorter/interruptible backoff | PRB-3 |
| CR-4 | Measured `JsonBotStore.save()` time & size | Real measurement before changing storage format | PRB-4 |

## 3. Acceptance criteria
- [ ] 1. Decision record `../decisions/DECISION_<date>_core_grid_hot_path.md` covers all 5 findings (PRB-1..5) with concrete measurements and `adopt` / `defer` / `reject` verdict per item.
- [ ] 2. `cached_history_reader.py` overlap with `GridReconciler` is verified with evidence (file + symbol + cache key/TTL).
- [ ] 3. Every `adopt` item specifies a bounded follow-up Execution task with exact test and real-money/fake-exchange verification requirements.

## 3a. Reuse
None: Design task producing a decision record only.

## 4. Approach

### 4.1 Selected solution
To be locked in the decision record after measuring `cached_history_reader.py`, Futures `batchOrders` semantics, and `JsonBotStore` timings.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `cached_history_reader.py` | Inspect cache keys/TTLs for overlap with `GridReconciler` | PRB-5 verdict |
| 2 | `futures_trading_client.py` + Binance Futures docs | Design tagged-only `cancel_batch(origClientOrderIdList)` chunks | PRB-1 option |
| 3 | `grid_stop_sequence.py` | Verify whether skipping 2nd `register()` when `len(orders) == 0` is safe against concurrent fills | PRB-2 verdict |
| 4 | `exchange_call_policy.py` & `json_bot_store.py` | Benchmark `save()` (indent vs compact) and evaluate retry delay / stop-interruption | PRB-3 & PRB-4 verdicts |
| 5 | `../decisions/` | Write decision record and owner approval questions | Ready for review |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** Any optimization that weakens `BUG-266`, allows cancelling untagged orders, or risks skipping a fill that landed during Stop must be rejected explicitly in the decision record.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/DECISION_<date>_core_grid_hot_path.md` | New decision record |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–3 | `python scripts/check_skill_prompt_references.py` & owner review | docs | All 5 PRBs addressed with safety matrix | Not done | Not done |

- **Review:** Owner review mandatory before any follow-up Execution PR on core trading paths.

## 7. Docs touched
`Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/` (new decision record); follow-up Execution tasks update `Docs/MODULES/bots/` and `Docs/MODULES/trading/`.

## Implementation notes (written when done)
Not started yet.
