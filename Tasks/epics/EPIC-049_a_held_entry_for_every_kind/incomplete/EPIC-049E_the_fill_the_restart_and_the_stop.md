# EPIC-049E — A held entry's fill becomes a running ladder, and a restart, a Stop and a switch-off leave no entry order behind

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** High — the fill path, the unprotected window, the restart races
**Readiness:** Draft — O1 and O2 are answered (D18, D19); O1b is answered (A: the ladder when the price returns, `close` waits for that return); waits on 049D and on the owner's O5b (the Spot slice that places orders may be built, asked after the probe)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🔴 — opens positions and closes them
**Complexity:** L
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049D; O5b

---

## 1. Context and problem

### 1.1 Context
D11 and D13: `entry_filled`, the held-opening start (book the fill, the stop first on Futures, `resume_plan` over the holding), the partial-fill behaviour of D19 and the below-range holding of D18, the boot reconcile reading the record's order first, the Stop and the switch-off cancelling it. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A fill must become a protected ladder. | D11. |
| PRB-2 | A restart, a Stop or a halt must not strand an order or a fill. | §4.3, §6 F5–F7. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/application/kinds/grid/start/grid_start_sequence.py` | → `GridStartSequence` | Authoritative | `b87f2b3` |
| `src/modules/bots/domain/grid/grid_resume_plan.py` | → `resume_plan` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/kinds/grid/recovery/grid_reconciler.py` | → `GridReconciler.run` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/kinds/grid/stop/grid_stopper.py` | → `GridStopper.run` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/kinds/grid/watch/grid_range_entry.py` | → `GridRangeEntry._attempt`, `_holds_something` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/kinds/grid/watch/grid_price_reaction.py` | → `_WATCHES_EXITS`, `_exit_if_crossed` | Authoritative | `b87f2b3` |
| `src/modules/bots/domain/bot_lifecycle_fsm_matrix.py` | → `may_hold_exposure`, `PRICE_STALENESS_HALTS` | Authoritative | `b87f2b3` |
| `src/modules/trading/application/session/position_explainer.py` | → `PositionExplainer` (an unexplained position halts, `BUG-250`) | Authoritative | `b87f2b3` |

### 1.4 Scope
- **In scope:** the held-opening variant, the partial-fill behaviour of D19 and the below-range holding of D18, the reconcile and stop branches, their tests
- **Out of scope:** Futures shapes, the replay, the words
- **Invariants to preserve:** D18 and D19 as the owner decided them (a position below the range is left alone, only a stop loss acts; the order is removed only when completely filled; no timer, no fraction) and O1b = A (the ladder when the price returns into the range through the held-opening start; `on_range_exit = close` ignored until the price has been inside the range once) as the owner decided them; `may_hold_exposure` is true for a waiting bot whose record has executed quantity, and `_holds_something` does not refuse the held entry's own fill; a fill is booked once by trade id; `STOPPED` only when the entry's status is terminal

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | A fill while up or down gives a ladder | fake-exchange scenarios | PRB-1 |
| CR-2 | No order outlives the bot's stop | scenarios | PRB-2 |

## 3. Acceptance criteria
- [ ] 1. A full fill moves the bot to `RUNNING` with a ladder over the holding.
- [ ] 2. A partial fill keeps the rest resting, holds exposure under the stop loss, lays no ladder until the order has filled completely and alerts once then hourly (D19); a full fill below the range raises no `entry_filled` and the position is left alone (D18).
- [ ] 2a. A bot that holds the held entry's fill below the range and sees the price return inside it runs the held-opening start only: **no market opening order is sent**, the ladder is sized by `resume_plan` over the holding (a test locks it), and `_holds_something` compares the holding with the record's executed quantity.
- [ ] 2b. A waiting bot holding a fill is watched: its stop loss fires through `(AWAITING_RANGE, stop)` and `GridStopper` closes the record's holding and cancels the rest; `may_hold_exposure` gains the `holds_fill` argument, `_WATCHES_EXITS` and the stale-feed set are routed through it (or a held-fill watch is added), and the matrix docstring is amended.
- [ ] 3. A restart with a filled, partial, cancelled or unreadable entry follows §5; the `entry_filled` cell is taken inside the reconcile after the lease, the budget and the explained exposure.
- [ ] 3a. A fill that arrives while the bot is `HALTED` or `ERROR` is booked by trade id without a transition and alerted; a halt or switch-off whose cancel is not confirmed keeps the record `ENDING` and says an order may still stand.
- [ ] 4. Stop and `switch_off` cancel the entry, read its status and never report `STOPPED` early.

## 3a. Reuse
`None: no UI need`.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Reuse the Resume's sizing and the stop's placement.
- **Rationale:** Same.
- **Authority:** The decision once accepted and O1, O2 answered.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | start sequence | held-opening | fill booked, ladder laid |
| 2 | reconcile | read the record's order first | §5 actions |
| 3 | stopper | cancel + status read | terminal before `STOPPED` |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** O5b is unanswered (this task stays Draft).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots tests/integration/bots -q` | unit/integration | pass | Not done | Not done |
| 2 | R5, R6, R10 recorded | manual | verdicts | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/state-machines.md`, `06-runtime.md` (049H)
