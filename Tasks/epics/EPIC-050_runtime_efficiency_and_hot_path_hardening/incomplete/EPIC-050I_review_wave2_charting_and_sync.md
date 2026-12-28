# EPIC-050I — Independent review of Wave 2 (Charting and VPS candle-sync designs)

**Status:** 🔵 Backlog
**Task type:** Review
**Reasoning demand:** Medium — verifies cross-interaction between VPS candle-sync cadence, `HostCandleFeed` `[chart-gap]` handling, and live chart rendering designs.
**Readiness:** Draft — waits on `EPIC-050C`, `EPIC-050D`, and `EPIC-050F`.
**Source:** Owner request (2026-12-29): *"ủa mà từng tầng thì có task review đi, chứ review design cuối nhièu tần thì ko hợp lý"* — "Each layer should have its own review task; one final design review spanning many layers doesn't make sense."
**Risk:** 🟡 — affects chart freshness, SSH RPC load, and weight-ceiling accounting for `CANDLES`.
**Complexity:** S — Wave 2 scope only (`050C`, `050D`, `050F`).
**Epic:** [../README.md](../README.md)
**Depends on:** [EPIC-050C](EPIC-050C_design_timeframe_aware_candle_sync_and_weight.md), [EPIC-050D](EPIC-050D_chart_gap_reload_guard_and_same_symbol_card_reuse.md), [EPIC-050F](EPIC-050F_design_incremental_volume_and_non_candle_live_updates.md)

---

## 1. Context and problem

### 1.1 Context
Wave 2 covers the charting and candle-sync layer: timeframe-aware sync cadence & `CANDLES` weight accounting (`050C`), `[chart-gap]` reload suppression & `ChartCard` reuse (`050D`), and live chart volume/non-candlestick/prepend profiling (`050F`). Reviewing these together ensures VPS shard freshness assumptions match desktop `[chart-gap]` expectations.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | `050C` changes when shards update while `050D` changes when charts reload on gaps; unaligned assumptions could leave permanent gaps or pointless reloads. | No Wave 2 review task existed. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `decisions/DECISION_*_candle_sync_cadence.md` | Produced by `050C` | Authoritative | Wave 2 |
| `decisions/DECISION_*_chart_live_and_prepend_perf.md` | Produced by `050F` | Authoritative | Wave 2 |
| `incomplete/EPIC-050D_*.md`, `completed/EPIC-050D_*.md` | Acceptance criteria & evidence | Authoritative | Wave 2 |
| `.claude/skills/execute-task/references/task-contract.md` | §3 DoR-1..7, §5 defect routing | Authoritative | current `master-warrior` |
| `.claude/skills/pr-review/references/rubric.md` | Full 111 Check ID rubric | Authoritative | current `master-warrior` |

### 1.4 Scope
- **In scope:** Read-only check of Wave 2 only: `050C` keeps the 70 % routine gate and restart backfill intact; `050D` preserves `BOT-126`/`BUG-150`/`BUG-172`/`BUG-286`/`BUG-288` with no cross-bot leakage; `050F` verdicts are backed by real offscreen/benchmark numbers; any spawned Execution contracts meet DoR-1..7.
- **Out of scope:** Wave 1 (`050H`) and Wave 3 core trading (`050J`).
- **Invariants to preserve:** Reviewer independence (`task-contract.md` §5); never modify code or decision records directly.

## 2. Acceptance criteria
- [ ] 1. Fresh reviewer session posts `Verdict: PASS` or `NEEDS_REVISION` covering `050C`, `050D`, and `050F`.
- [ ] 2. Alignment between `050C` sync cadence and `050D` `[chart-gap]` behavior is explicitly verified.
- [ ] 3. Every finding is triaged as `execution defect` or `design/contract defect` with its owner task id.

## 3a. Reuse
None: read-only `Review` task reusing `.claude/skills/pr-review/references/rubric.md`.

## 4. Approach

### 4.1 Selected solution
Fresh read-only audit of Wave 2 decision records, `050D` PR evidence, and follow-up DoR completeness.

### 4.2 Plan
| Step | Target | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `050C` decision record | Check 70 % gate, restart gap backfill, and `measured_weight()` verdict | Safe & justified |
| 2 | `050D` PR & tests | Confirm timeframe bounce, stale shard, and `ChartCard` ownership invariants | No regressions |
| 3 | `050F` decision record | Confirm benchmark numbers justify each `optimize` / `defer` verdict | No premature complexity |
| 4 | Verdict note | Record `PASS` / `NEEDS_REVISION` and triage | Wave 2 gate closed |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** Any change bypassing `meter.read().routine_open`, breaking `BUG-286` legitimate reloads, or leaking `stream_owner` notices blocks Wave 2 close.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/incomplete/EPIC-050I_review_wave2_charting_and_sync.md` | Record verdict and triage (move to `completed/` on `PASS`) |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–3 | Fresh reviewer session report + `pytest tests/unit/test_task_board_is_consistent.py -q` | manual/unit | `Verdict: PASS` | Not done | Not done |

- **Review:** This task *is* the independent Wave 2 review.

## 7. Docs touched
none (read-only audit).

## Implementation notes (written when done)
Not started yet.
