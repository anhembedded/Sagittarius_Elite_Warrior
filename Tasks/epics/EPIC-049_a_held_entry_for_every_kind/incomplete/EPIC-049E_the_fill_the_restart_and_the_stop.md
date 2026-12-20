# EPIC-049E — A held entry's fill becomes a running ladder; a restart, a Stop and a switch-off leave no entry order behind (merged dark); the Spot Grid opts in by its own later pull request

**Status:** 🟡 In progress (the fill path, pull request 1 of 3; then the restart and Stop, then the opt-in)
**Task type:** Execution
**Reasoning demand:** High — the fill path, the unprotected window, the restart races, the one switch that makes it real
**Readiness:** Draft — becomes `Ready` when 049D is merged (its keeper and gateway are this task's inputs) and the independent reviewer has read this revised contract (review round 2); O1, O1b and O2 are answered (D18, D19); O5b is answered (2026-12-20, "Có, build Spot"); D19's Stop reading and D23's retry reading are still 🔵 (the owner has not confirmed them: this task builds D19's Stop as the author's reading and says so in its pull request)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🔴 — opens positions and closes them; the opt-in that lets a real Spot bot hold an order is **its own small pull request**, opened only after AC 11's testnet results are recorded; everything else in this task merges dark, as 049D does
**Complexity:** L
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049D merged; O5b

---

## 1. Context and problem

### 1.1 Context
D11 (`entry_filled`, the held-opening start), D13 (restart, Stop, `switch_off`, delete, edit), D18 (a position below the range is left alone; only a stop loss acts), D19 (the order is removed only when completely filled), O1b = A (the ladder when the price returns into the range; `on_range_exit = close` waits for that return), F5–F7 and the unprotected window of §6. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) revision 3. Code baseline for every anchor: `a7496d6ff` unless the 049C/049D merges moved it (stop condition (a)).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A fill must become a protected, running ladder. | D11; today an order id that no level and no `off_ladder` entry holds is **ignored and logged** (`GridOffLadderFills.book`). |
| PRB-2 | A restart, a Stop or a halt must not strand an order or a fill. | §4.3, §6 F5–F7; R6 (`-2011` on a filled order), R10 (a restarted host gets no replay on the stream; the order and its trade id are readable by REST). |
| PRB-3 | A waiting bot holding a fill must be watched. | `may_hold_exposure` is false for `AWAITING_RANGE`, and `_WATCHES_EXITS`/`PRICE_STALENESS_HALTS` name states; the stop loss would not fire (D18). |
| PRB-4 | The price's return into the range must not run a second market opening. | `GridRangeEntry._attempt` opens at market; `_holds_something` halts a bot that holds anything. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| the decision record | D11, D13, D18, D19, D20, D23; O1b; §5; §6 F4–F7, F13; the unprotected-window paragraph | Authoritative | `63b82f6a3` |
| 049C and 049D code | `HeldEntryRecord`, `held_entry_verdict`, `HeldEntryKeeper`, `BotOrderGateway.read_order`, the arming calls | Authoritative | the 049D merge commit |
| `src/modules/bots/application/kinds/grid/start/grid_start_sequence.py` | → `GridStartSequence.place_ladder` (a ladder without an opening, `resumed_runtime`), `run` | Authoritative | `a7496d6ff` |
| `src/modules/bots/domain/grid/grid_resume_plan.py` | → `resume_plan` (SELLs sized to the holding, BUYs to the capital left) | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/recovery/grid_reconciler.py` | → `GridReconciler.run`, `compare_with_exchange`, `_adopt` (`UNKNOWN_TAGGED_ORDER`) | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/stop/grid_stopper.py` | → `GridStopper.run`, `_attempt`, `after_switch_on` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/watch/grid_range_entry.py` | → `GridRangeEntry._attempt`, `_holds_something`, `_enter` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/watch/grid_price_reaction.py` | → `_WATCHES_EXITS`, `_exits_watched`, `_close_if_out_of_range`, `_exit_if_crossed` | Authoritative | `a7496d6ff` |
| `src/modules/bots/domain/bot_lifecycle_fsm_matrix.py` | → `may_hold_exposure`, `PRICE_STALENESS_HALTS`, `RECOVERABLE_STATES` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/services/lifecycle/bot_run_state.py` | → `BotRunState.may_hold_exposure`, `holds_in`, `exposure_watched` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/grid_off_ladder_fills.py`, `grid_facts.py` | → `GridOffLadderFills.book`, `GridFacts` (where a fill whose id no level holds is dropped) | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/event_handlers/bot_event_router.py` | → `BotEventRouter.on_fill`/`on_end`, `_executor_for` (a fill reaches the executor of any stored bot by tag, halted ones included) | Reference | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/watch/grid_rate_limit_pause.py` | → `_HALTED_BY_A_LIMIT` (a second state-naming caller) | Reference | `a7496d6ff` |
| `src/modules/trading/application/session/position_explainer.py` | → `PositionExplainer` (an unexplained position halts: `BUG-250`) | Authoritative | `a7496d6ff` |
| `src/modules/bots/domain/grid/grid_kind.py` | → `GridKind` (where `held_entry` is overridden last) | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/start/opening_fills_booking.py` | → `OpeningFillsBooking` (booking a fill by trade id, `BOT-173`) | Reference | `a7496d6ff` |
| `derisk/R5`, `R6`, `R10` | partial fill and cancel keep the executed quantity; the cancel race; the restart's REST reads | Authoritative | `63b82f6a3` |

### 1.4 Scope
- **In scope:**
  - the fill path: a held-entry id is recognised by the fill path (`GridFacts`/`GridOffLadderFills` hand it to the keeper), booked **once by trade id**; a full fill with the price inside the range raises `entry_filled` → `STARTING` and the **held-opening start** (`GridStartSequence`: no market opening, `resume_plan` over the holding, then `place_ladder`)
  - D18/D19: a partial fill is held and watched, no ladder until the order has filled completely, an alert once then hourly; a full fill below the range raises no event and leaves the position alone; the ladder when the price returns into the range through the held-opening branch of `GridRangeEntry._attempt`; `_holds_something` compares the holding with the record's executed quantity; the range-exit close is suppressed until the price has been inside the range once (a latch in the record)
  - `may_hold_exposure(state, recovering_from, holds_fill=False)` and its callers: `BotRunState`, `_WATCHES_EXITS`, `PRICE_STALENESS_HALTS`, `_HALTED_BY_A_LIMIT` routed through it so a waiting bot with a fill is watched by its stop loss; the matrix docstring amended
  - the restart: `GridReconciler.run` reads the record's order by id first and applies the verdict table; the exposure check is explained by the held ids; the `entry_filled` cell is taken inside the reconcile after the lease, the budget and the explained exposure (replacing `reconcile_ok` for that outcome); a tagged order with **no** record keeps `UNKNOWN_TAGGED_ORDER` → `HALTED`
  - Stop and `switch_off`: cancel by id, always read the status, `STOPPED` only when terminal; a cancel not confirmed keeps the record `ENDING` and the bot `STOPPING`/`HALTED` with a reason and one alert; a fill booked into a `HALTED` or `ERROR` bot by trade id **without a transition**, with the alert `ENTRY_FILLED_WHILE_HALTED`
  - the `RESTING`/`None` row after a long absence: the keeper reads the order's trades and the account's holding **before** it halts (R10: a filled order is reconstructible from `myTrades` by order id), and words the halt `ENTRY_UNKNOWN` so the owner is not told "anomaly" for a legitimately aged-out answer
  - **the opt-in, a separate pull request after AC 11 (review round 2):** `GridKind.held_entry` returns the intent for a Spot LONG Grid with a trigger price (`None` for no trigger, NEUTRAL, SHORT); one small change, reviewed on its own, merged only when the owner says so
  - tests on the fake exchange; the manual testnet checks (AC 11)
- **Out of scope:** Futures shapes and the stop-first sequence (049F); the replay (049G); words and screens (049H); the held ladder (D22); the cross-margin lock
- **Invariants to preserve:** D18 and D19 as the owner decided them (a position below the range is left alone, only a stop loss acts; the order is removed only when completely filled; no timer, no fraction) and O1b = A; a fill is booked once by trade id (`BOT-173`); `STOPPED` only when the entry's status is terminal; the sampled gate stays off while a record is live (H1); an old record never arms an order (D15); `may_hold_exposure(…)` with its default argument answers exactly as today, so every other caller is unchanged; a partial fill racing a cancel never loses the executed quantity; the keeper stays kind-neutral

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | A fill, up or down, gives a ladder or leaves a watched holding | fake-exchange scenarios, each red on a mutation | PRB-1, PRB-3 |
| CR-2 | No order outlives the bot's stop; no fill is lost or counted twice | scenarios, including a duplicate fill report | PRB-2 |
| CR-3 | No second market opening on the price's return | a test fails if any market order is sent on the return | PRB-4 |
| CR-4 | The default behaviour of every other bot is unchanged | the existing suites pass with no edit beyond the signatures of 1.4 | PRB-3 |

## 3. Acceptance criteria
- [ ] 1. A full fill with the price inside the range moves the bot to `STARTING` through `entry_filled`, books the fill once, lays a ladder sized by `resume_plan` over the holding with **no** market order, and reaches `RUNNING`.
- [ ] 2. A partial fill keeps the rest resting, holds exposure under the stop loss, lays **no** ladder until the order has filled completely, alerts once at the first partial fill and then hourly while partial (D19).
- [ ] 3. A full fill with the price below the range raises no `entry_filled`: the bot stays in `AWAITING_RANGE` holding its position and does nothing with it; with a stop loss configured, it closes the holding through `(AWAITING_RANGE, stop)` and `GridStopper` cancels the rest (D18).
- [ ] 4. When the price returns into the range, the bot runs the held-opening branch only: zero market orders, the ladder sized by `resume_plan`, `_holds_something` compares the holding with the record's executed quantity (a larger holding is foreign and halts as today); `on_range_exit = close` did nothing before that return (O1b = A).
- [ ] 5. A restart with the entry **filled**, **partial**, **cancelled by someone else**, **resting**, **absent** or **unreadable** follows §5 of the decision: the `entry_filled` cell is taken inside the reconcile after the lease, the budget and the explained exposure; an unexplained position or a tagged order with no record still halts.
- [ ] 6. A fill that arrives while the bot is `HALTED` or `ERROR` is booked by trade id without a transition and alerted `ENTRY_FILLED_WHILE_HALTED`; a halt or `switch_off` whose cancel is not confirmed keeps the record `ENDING` and says an order may still stand.
- [ ] 7. Stop and `switch_off` cancel the entry, read its status, and never report `STOPPED` early; a Stop on a **partly filled** entry that races its cancel keeps the executed quantity and the ordinary stop closes what filled (D19, the author's reading of the Stop).
- [ ] 8. Every state-naming caller of the exposure rule (`_WATCHES_EXITS`, `PRICE_STALENESS_HALTS`, `_HALTED_BY_A_LIMIT`) answers as before for a bot with no fill.
- [ ] 9. A `RESTING` entry whose status reads `None` after a long absence is resolved from the order's trades and the holding before the bot halts; the halt reason says the order could not be found, not "anomaly".
- [ ] 10. With the opt-in applied (its own pull request), a Spot LONG Grid with a trigger on the worse side holds a real order on the fake exchange from Start to fill to ladder; a Grid with no trigger, NEUTRAL or SHORT places none; a bot stored without a record places none (D15).
- [ ] 11. On the Spot testnet, by hand, through the application: a held entry placed, partly filled and cancelled by Stop (R5), the cancel race with a fill (R6), and a restart with the order filled while the host was down (R10), each recorded in this task's Implementation notes; the results either match the probe's or the difference is reported before the opt-in merges.

## 3a. Reuse
`None: no UI need`. Reused, named: `GridStartSequence.place_ladder`, `resume_plan`, `OpeningFillsBooking`'s trade-id booking, `GridStopper`, `PositionExplainer`, `GridReconciler`, `BotRunState`, the keeper of 049D.

## 4. Approach

### 4.1 Selected solution
- **Solution:** a held entry's fill is recognised by the fill path and handed to the keeper; the fill transition is one lifecycle event; the held-opening start reuses the Resume's sizing and the ladder placer; the exposure rule gains one default argument; the opt-in is the last commit.
- **Rationale:** reuse over invention (P5); the one state-naming rule moved behind one function (P1); delivered in an order where the dangerous switch is last and everything under it is tested first.
- **Authority:** the decision record revision 3 (D11, D13, D18, D19, D20) and the owner's O5b (2026-12-20).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `bot_lifecycle_fsm_matrix.py` → `may_hold_exposure`; `bot_run_state.py` → `BotRunState.may_hold_exposure` | add `holds_fill: bool = False`; `BotRunState` passes `runtime.held_entry` executed > 0; amend the docstring ("has placed nothing") | tests: default arguments answer as before; a waiting bot with a fill may hold exposure |
| 2 | `grid_price_reaction.py` → `_WATCHES_EXITS`, `_exits_watched`; matrix → `PRICE_STALENESS_HALTS`; `grid_rate_limit_pause.py` → `_HALTED_BY_A_LIMIT` | route the three through the exposure rule so a waiting bot with a fill is watched (stop loss, stale feed, rate limit) | AC 8 and AC 3's stop path |
| 3 | `grid_facts.py`, `grid_off_ladder_fills.py` → `book` | an id in the record's episode ids goes to the keeper's fill booking, once by trade id, in any state, instead of "ignored and logged" | a duplicate report counted once; a halted bot books without a transition |
| 4 | keeper → `on_fill`, `on_partial`; `held_entry_notices.py` | full fill inside the range raises `entry_filled`; partial holds and alerts (once, then hourly); full below the range holds and does nothing | AC 1–3 |
| 5 | `grid_start_sequence.py` → a held-opening entry point over `place_ladder`; `grid_resume_plan.py` is reused as is | no market opening; `resume_plan` at the fresh price over the booked holding; `LADDER_READY` | AC 1; a test counts market orders (zero) |
| 6 | `grid_range_entry.py` → `_attempt`, `_holds_something`; the record's range-entered latch | the held-opening branch on the return; `_holds_something` compares with the record's executed quantity; `close` waits for the latch | AC 4 |
| 7 | `grid_reconciler.py` → `run`, `compare_with_exchange`, `_adopt`; `position_explainer` input | read the record's order first, apply the verdict table, explain the exposure by the held ids, take the `entry_filled` cell inside the reconcile | AC 5 |
| 8 | `grid_stopper.py` → `run`, `_attempt`; the `switch_off` path | cancel by id, status read after, `STOPPED` only when terminal, `ENDING` kept when unconfirmed, the notice | AC 6, 7 |
| 9 | keeper → the `RESTING`/`None` row | read trades and holding before the halt; the `ENTRY_UNKNOWN` words | AC 9 |
| 10 | scenario suite on the fake exchange | the scenarios of §6, each red on a deliberate mutation then green, including the partial-fill-racing-the-cancel | CR-1–CR-3 |
| 11 | testnet by hand | AC 11 through the application, with the opt-in applied **locally only** (a test kind or an uncommitted override) | recorded results; a difference stops the opt-in |
| 12 | `grid_kind.py` → `GridKind.held_entry` — **a separate pull request, after step 11** | **the opt-in:** an intent for a Spot LONG Grid with a trigger; `None` otherwise | AC 10 |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** (a) an anchor of 1.3 no longer matches its baseline (re-read, report); (b) a step-1 or step-2 change alters the answer for a bot with no fill (CR-4: stop, the contract is revised); (c) the fake exchange cannot reproduce a scenario without diverging from the real adapter; (d) AC 11 shows a behaviour the probe did not record (a partial fill racing a cancel that loses executed quantity, a fill never delivered to the keeper after a restart): do not open the opt-in pull request, report to the owner; (e) the owner's reading of D19's Stop or D23's retry is different from the recorded one when asked (rework that step); (f) real-money behaviour is observed on a bot other than a test bot during the testnet run.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `bot_lifecycle_fsm_matrix.py`, `bot_run_state.py` | the exposure rule's argument; docstring |
| `grid_price_reaction.py`, `grid_rate_limit_pause.py` | callers routed through the rule |
| `grid_facts.py`, `grid_off_ladder_fills.py` | held ids reach the keeper |
| keeper files of 049D | fill, partial, `None` row, notices |
| `grid_start_sequence.py` | the held-opening entry point |
| `grid_range_entry.py` | the held-opening branch; `_holds_something`; the latch |
| `grid_reconciler.py` | the record first; the explained exposure; the cell |
| `grid_stopper.py` | cancel, read, terminal |
| `grid_kind.py` | the opt-in, last |
| tests | scenarios of §6 |

## 6. Verification
Local note for the Windows PC: run with `--noconftest` (see 049C §6); CI runs the real conftest and is the authority.
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/application/kinds/grid/test_a_held_entry_fill_lays_a_ladder.py -q` (zero market orders; the fill booked once; a duplicate report) | unit | pass | Not done | Not done |
| 2 | `… -m pytest tests/unit/modules/bots/application/kinds/grid/test_a_partial_fill_is_held_and_watched.py -q` | unit | pass | Not done | Not done |
| 3 | `… -m pytest tests/unit/modules/bots/application/kinds/grid/test_a_fill_below_the_range_is_left_alone.py -q` (with and without a stop loss) | unit | pass | Not done | Not done |
| 4 | `… -m pytest tests/unit/modules/bots/application/kinds/grid/test_the_return_into_the_range_opens_nothing_at_market.py -q` | unit | pass; zero market orders | Not done | Not done |
| 5 | `… -m pytest tests/integration/modules/bots -q -k held_entry_restart` (filled, partial, cancelled, resting, absent, unreadable; unexplained position; tagged order with no record) | integration | pass | Not done | Not done |
| 6 | `… -m pytest tests/unit/modules/bots/application/kinds/grid/test_a_fill_booked_while_halted.py -q` | unit | pass | Not done | Not done |
| 7 | `… -m pytest tests/unit/modules/bots/application/kinds/grid/test_stop_cancels_the_entry_and_reads_its_status.py tests/unit/modules/bots/application/kinds/grid/test_a_partial_fill_racing_the_cancel.py -q` | unit | pass; the executed quantity survives | Not done | Not done |
| 8 | `… -m pytest tests/unit/modules/bots -q` and the read of the whole `grep -rln "may_hold_exposure\|_WATCHES_EXITS\|PRICE_STALENESS_HALTS\|_HALTED_BY_A_LIMIT" src tests scripts` | unit | pass; no edit outside the callers of 1.4 | Not done | Not done |
| 9 | `… -m pytest tests/unit/modules/bots/application/services/entry/test_a_resting_entry_that_reads_none_after_a_long_absence.py -q` | unit | pass | Not done | Not done |
| 10 | `… -m pytest tests/integration/modules/bots -q -k held_entry_opt_in` (a Grid with a trigger; none, NEUTRAL, SHORT; an old record) | integration | pass | Not done | Not done |
| 11 | by hand on the Spot testnet through the application; the output saved in Implementation notes | manual | the probe's facts reproduced; any difference reported before the opt-in merges | Not done | Not done |
| all | the commit tier (`ci-rule.md` §1), `tests/unit/architecture`, `python3 scripts/render_bots_design_tables.py --check`, every test that names a symbol of 1.4 | unit | green | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/state-machines.md` (regenerated), `06-runtime.md` (the sequences, the restart, the unprotected window), `07-deployment.md` (downgrade: stop held-entry bots first), `08-concepts.md`; SPEC-014's waiting and Start-check text stays for 049H.

## Implementation notes
- **Delivered in pull requests, each dark and reviewed:** (1) the fill path: the exposure rule, the booking, the held-opening start, partial and below-range behaviour (steps 1–6 of the plan, AC 1–4 and 8); (2) the restart reconcile, Stop and `switch_off` with the record, a fill booked into a halted bot, the `RESTING`/`None` row after a long absence (AC 3a, 5–7, 9); (3) the opt-in, after the testnet run (AC 10, 11).
- **Reuse found while reading the code (decision D11).** Registering the held entry's ids as opening orders (`OffLadderOrders.add_opening`) makes the existing stream path (`GridOffLadderFills`) and the history path (`OpeningFillsBooking`) book its fill by trade id, so no new booking code was written; the stop in the wait already cancels every tagged order (the entry's rest) and sells the holding, so D19's Stop needs only the record's cleanup (pull request 2).
- **`may_hold_exposure(…, holds_fill)` and its callers.** The domain function gains the argument; `_WATCHES_EXITS` names `AWAITING_RANGE` and lets `holds_in` decide; `_HALTED_BY_A_LIMIT` is unchanged on purpose (a rate limit leaves a waiting bot as it is: the next price brings the stop loss back); `PRICE_STALENESS_HALTS` stays a pure set of states, `exposure_watched` adds the waiting bot with a fill.
- **No latch.** The contract's `range_entered_once` latch is not needed: the range-exit close is refused while the bot waits holding a fill, and a bot that has entered the range is `RUNNING`, where the close is as it always was. The field goes in pull request 2.
- **Review round 1 of #799, answered:** the ladder waits until the fill is counted (the status read says `FILLED` first; the run must hold at least 99 % of the executed quantity, the Spot buy fee being at most 0.1 % in base); the record is released through the keeper; the range-exit close's skipped beat is armed on every path that lays the held ladder; the four surviving mutations are now killed by tests (the range-exit guard on a position venue, the stale-feed halt of a waiting bot with a fill, the history booking, the placeable guard) and the cases the review named are tested (a fill below the range under the stop loss, a ladder the exchange refuses, a ladder under the minimum).
- **For pull request 2 (acceptance, from the review):** a halt from the wait with a fill or a resting remainder (the stale-feed halt now applies to a waiting bot that holds a fill) must leave no unbooked fill and must cancel the remainder through the keeper; the keeper and the stored record must agree after a Stop; the fee-aware booking threshold is tested against a real Spot fee.
- **For the Futures slice (049F):** `run_held_opening` does not call `protect`; a Futures held entry must place its protective stop before the ladder (the decision's "stop first"), so 049F owns confirming it before any Futures opt-in.
- **Review round 2 of #799, answered:** the history is asked at most once per 5 s for a fill the run has not counted (and the line is logged once per read); the fee tolerance (99 %), the range-exit skip armed from the beat path and the throttle are pinned by tests that fail when their line is removed. A held entry is **LONG-only in this slice** (Spot, and Futures LONG): its inventory is positive, so `booked > 0` is right; a Futures SHORT or NEUTRAL held entry belongs to 049F, which must use the signed holding. A fill that is never counted (stream lost, history never answers) keeps the bot waiting with the position held and under its stop loss; the restart reconcile of PR 2 is what recovers it.
