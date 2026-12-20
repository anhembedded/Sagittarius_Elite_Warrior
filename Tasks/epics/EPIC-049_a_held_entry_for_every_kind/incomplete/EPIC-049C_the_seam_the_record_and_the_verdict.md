# EPIC-049C — `IBotKind.held_entry`, the held-entry record, its matrix and the verdict function exist and are proved by tests

**Status:** 🟡 In progress (code written 2026-12-20; the pull request is open for review)
**Task type:** Execution
**Reasoning demand:** Medium — locked design, one state machine, one pure table; real-money rows are tested, nothing is placed
**Readiness:** Ready — O5 = B and O5b (2026-12-20) confirm it; the probe verdicts are in; independent review round 1 (blockers 1 and 2) is answered in the decision record; the contract below passes DoR-1 to DoR-7 (revised 2026-12-20 for review round 1, blocker 3)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟡 — no order is placed: no code path calls the new port, the keeper or the verdict
**Complexity:** M
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**O6:** the verdict function's `unread` row implements D23's base (nothing acts on unread, the sampled gate stays off); the 30-minute retry cadence and the alert at each unread retry are 049D's.
**Depends on:** 049A and 049B done; the decision record revision 3

---

## 1. Context and problem

### 1.1 Context
The port and the pure core of D4, D7, D9 (revised by review round 1), with the lifecycle cell of D11: no placement is wired, so the slice changes no real-money behaviour. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) §2 (D4, D7, D9, D11, D20), §5 and §1a. Code baseline for every anchor below: `a7496d6ff` (`master-warrior`, 2026-12-20).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Every kind needs one way to declare a held entry without an abstract method. | `IBotKind` has closed-by-default concrete methods; a port that gains an `@abstractmethod` breaks every implementer (`BUG-026`). |
| PRB-2 | The check's decisions must be one table, not branches in a service. | §5 of the decision; a second copy drifts (P3). |
| PRB-3 | The record must survive a restart and an old file must read as "sampled". | D15; `grid_runtime_codec.py` decodes named keys only. |
| PRB-4 | The fill must leave the wait through the lifecycle table. | D11: `AWAITING_RANGE` has no cell for it; the generated design table must change with the matrix. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| the decision record | §2 D4, D7, D9, D11, D20; §4.1; §5 (the verdict table); §1a | Authoritative | `63b82f6a3` |
| `src/modules/bots/contracts/i_bot_kind.py` | → `IBotKind` (concrete defaults: `parameter_problem`, `exposure_left`, `recovery_layer`, `backtester`) | Authoritative | `a7496d6ff` |
| `src/modules/bots/domain/bot_lifecycle_fsm_matrix.py` | → `BotLifecycleEvent`, `BOT_LIFECYCLE_TRANSITIONS`, `RECOVERABLE_STATES` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/grid_runtime_codec.py` | → `encode_runtime`, `decode_runtime`, `_protective_stops_key`, `_protective_stops` (the optional-key pattern) | Authoritative | `a7496d6ff` |
| `src/modules/bots/domain/grid/grid_runtime.py` | → `GridRuntime` (frozen dataclass; fields carry defaults), `protective_stops` | Authoritative | `a7496d6ff` |
| `src/modules/trading/contracts/order_status.py` | → `OrderStatus`, `is_valid_transition` | Reference | `a7496d6ff` |
| `src/modules/trading/contracts/order_side.py`, `order_request.py` | → `OrderSide`; `OrderRequest.client_order_id` | Reference | `a7496d6ff` |
| `tests/unit/modules/bots/domain/test_bot_lifecycle_fsm_matrix.py`, `tests/unit/modules/bots/application/services/test_bot_transition_levels.py`, `tests/unit/scripts/test_render_bots_design_tables.py` | the tests that enumerate the matrix and its generated table | Reference | `a7496d6ff` |
| `scripts/render_bots_design_tables.py` | → `--write`, `--check` (regenerates `Docs/MODULES/bots/state-machines.md`) | Reference | `a7496d6ff` |
| `.claude/rules/pitfalls/source.md` | traps 1 and 3 (a new frozen field needs a default; a port gains a method: grep `src`, `scripts`, `tests`) | Reference | `a7496d6ff` |

### 1.4 Scope
- **In scope:**
  - `src/modules/bots/contracts/held_entry_intent.py` (`HeldEntryIntent`), `held_entry_record.py` (`HeldEntryRecord`, `HeldEntryTiming`), `held_entry_codec.py` (the kind-neutral codec of the record)
  - `src/modules/bots/domain/held_entry_fsm_matrix.py` (states, events, transitions), `held_entry_verdict.py` (`held_entry_verdict` and its evidence and action types)
  - `IBotKind.held_entry` (concrete, `None` by default)
  - `BotLifecycleEvent.ENTRY_FILLED` and the cells (`AWAITING_RANGE`, `entry_filled`) → `STARTING` and (`RECOVERING`, `entry_filled`) → `STARTING`
  - `GridRuntime.held_entry` (default `None`) and the optional codec key `held_entry`
  - tests for each, a test double of the port, and the regenerated table of `Docs/MODULES/bots/state-machines.md`
- **Out of scope:** placing, cancelling or reading an order; the keeper; the Grid's `held_entry` override; any UI; `client_order_id.py`'s docstring (049D); `may_hold_exposure` (049E)
- **Invariants to preserve:** a port never gains an `@abstractmethod`; one file one abstraction level, ≤ 400 lines, ≤ 15 public methods; no function-local import; a new frozen field has a default; a bot stored without the key decodes with `held_entry = None` and every existing test passes unchanged (D15); the verdict function is pure (no clock, no I/O: time arrives as an argument); `unread` evidence never yields an action that places, cancels or enters

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Every row of the verdict table is a test, and a mutation of a row fails one | table-driven test; one deliberate mutation per row group run and reverted (`testing-rule.md`) | PRB-2 |
| CR-2 | A kind that does not override is unchanged | the existing `tests/unit/modules/bots` pass; no implementer edited | PRB-1 |
| CR-3 | The new lifecycle cells are the only change to the table | the matrix test diff adds two rows and one event; the generated table matches `--check` | PRB-4 |
| CR-4 | An old record reads as sampled | a runtime without the key decodes with `held_entry is None` | PRB-3 |

## 3. Acceptance criteria
- [x] 1. `IBotKind.held_entry(inputs)` returns `None` for every existing kind and a frozen `HeldEntryIntent` for a test kind that overrides it; no existing implementer changes.
- [x] 2. `held_entry_verdict` returns, for every row of the decision's §5 (as revised: the `SENDING` / `None` row waits until `sent_at` + the resend delay, then resends the same id; a duplicate answer adopts the first order; the `RESTING` / `None` row first asks for a read of the order's trades and holding before it halts), the action the table names; evidence `unread` never yields place, cancel, replace, fill or fall back, only "keep" or the unread alert.
- [x] 3. The held-entry matrix declares exactly the transitions of D7–D13 (`SENDING`, `RESTING`, `PARTIAL`, `ENDING`, terminal `FILLED` and `ENDED(cause)`); every pair it does not declare raises its own invalid-transition error.
- [x] 4. `entry_filled` takes `AWAITING_RANGE` and `RECOVERING` to `STARTING` and no other cell of `BOT_LIFECYCLE_TRANSITIONS` changes.
- [x] 5. A Grid runtime with a held-entry record round-trips through `encode_runtime`/`decode_runtime` equal; one without the key decodes with `held_entry is None`; an extra unknown key does not fail the decode.
- [x] 6. `Docs/MODULES/bots/state-machines.md`'s generated lifecycle table equals a fresh render (`--check` exits 0).

## 3a. Reuse
`None: no UI need`. Searched `.claude/rules/capabilities.md` for order placement, idempotency and record-then-send: no row fits. Reused patterns, named: `IBotKind`'s closed-by-default methods; `ProtectiveStop` + `protective_stop_fsm_matrix.py` + the optional codec key (`EPIC-039L`) for the record, its matrix and its storage; `order_status.py`'s matrix style for the invalid-transition error.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Frozen values in `bots/contracts/`, the state machine and the verdict as pure functions in `bots/domain/`, a concrete default on the port, one lifecycle event, one optional runtime key. The verdict takes `(record, evidence, now, timing)` where `now` and the `HeldEntryTiming` (resend delay 10 s = `recvWindow` 5 s + 5 s margin, at most 2 resends, at most 2 replacements 60 s apart, unread alert after 6) are arguments, so it has no clock.
- **Rationale:** P1 (the table is the mechanism), P5 (the protective stop's shape), P7 (the seam now, the keeper in 049D). Review round 1, blocker 1 is the resend rule; blocker 2 means the verdict reads "asked by the bot" from the record's state (`ENDING` or not), so no tag and no port change.
- **Authority:** the decision record's D4, D7, D9, D11, D20 and §5 (owner: O5 = B, O5b = yes, 2026-12-20; review round 1).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `bots/contracts/held_entry_intent.py` → `HeldEntryIntent` | frozen value: side, price, quantity, time in force `GTC`, `reduce_only` false, locked capital; `__post_init__` refuses a non-positive price, quantity or capital | `tests/unit/modules/bots/contracts/test_held_entry_intent.py` green: valid, each invalid |
| 2 | `bots/domain/held_entry_fsm_matrix.py` → `HeldEntryState`, `HeldEntryEvent`, `HELD_ENTRY_TRANSITIONS`, `next_state`, `InvalidHeldEntryTransitionError` | the states and the cells of D7–D13; `ENDED` carries a cause enum (`CANCELLED_BY_OTHERS`, `EXPIRED`, `REFUSED`, `NOTHING_FILLED_BY_BOT_CANCEL`, `ABANDONED`) | `test_held_entry_fsm_matrix.py`: every declared cell, every undeclared pair raises |
| 3 | `bots/contracts/held_entry_record.py` → `HeldEntryRecord`, `HeldEntryTiming` | the record of D7: current client id, the ids of the episode, price, quantity, state, executed, attempts, replacements, `sent_at`, `placed_at`, `partial_since`, unread streak; `with_*` copies; `HeldEntryTiming` constants as arguments, not globals | `test_held_entry_record.py`: copies keep the rest; ids of the episode only grow |
| 4 | `bots/domain/held_entry_verdict.py` → `HeldEntryEvidence`, `HeldEntryAction`, `held_entry_verdict` | the §5 table as one function over (record state, evidence kind, order status, executed quantity, elapsed since `sent_at`, unread streak, replacements); sections of the file in table order | `test_held_entry_verdict.py`: one case per row and per boundary (the 10 s resend edge, the 6th unread, the 2nd replacement, `executed > 0` on every terminal status) |
| 5 | `i_bot_kind.py` → `IBotKind.held_entry` | concrete method, default `None`, docstring with the three to five extension cases of the decision's D4 | `test_i_bot_kind_held_entry.py`: default `None` for the Grid kind and a test double; override returns an intent |
| 6 | `bot_lifecycle_fsm_matrix.py` → `BotLifecycleEvent.ENTRY_FILLED`, two cells, docstring paragraph | add the event and `(_S.AWAITING_RANGE, _E.ENTRY_FILLED): _S.STARTING`, `(_S.RECOVERING, _E.ENTRY_FILLED): _S.STARTING` | `test_bot_lifecycle_fsm_matrix.py` and `test_bot_transition_levels.py` updated for exactly these two rows |
| 7 | `grid_runtime.py` → `GridRuntime.held_entry`; `grid_runtime_codec.py` → `_held_entry_key`, `_held_entry` | field with default `None`; written only when present (the `_protective_stops_key` pattern); decoded by name, so an unknown key is ignored | `test_grid_runtime_codec.py` gains the round trip, the old-file and the unknown-key cases |
| 8 | `scripts/render_bots_design_tables.py --write` | regenerate the lifecycle table in `Docs/MODULES/bots/state-machines.md` | `--check` exits 0 and `test_render_bots_design_tables.py` green |
| 9 | the commit tier and the architecture guards | `ruff`, `ruff format`, `mypy` over `src` and `scripts`, `tests/unit/architecture` | green; one commit per logical step, the whole is one pull request |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** (a) an existing test must change for a reason other than the two new rows of step 6 (a kind's behaviour changed: stop, report); (b) `mypy` shows an implementer of `IBotKind` that the concrete default does not cover; (c) a guard (`test_application_layer_structure.py`, the module boundary guards) refuses a path in 1.4 (move the file, never the baseline); (d) a row of the decision's §5 cannot be expressed as a pure function of the arguments above (stop and report: the decision needs a revision, not the table); (e) the codec rejects the extra key (it does not: `decode_runtime` reads named keys, `a7496d6ff`; if that changed, carry the record as a field of the Grid runtime only, and stop to report).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/modules/bots/contracts/held_entry_intent.py` | new: `HeldEntryIntent` |
| `src/modules/bots/contracts/held_entry_record.py` | new: `HeldEntryRecord`, `HeldEntryTiming` |
| `src/modules/bots/domain/held_entry_fsm_matrix.py` | new: the record's lifecycle |
| `src/modules/bots/domain/held_entry_verdict.py` | new: the §5 table as one pure function |
| `src/modules/bots/contracts/i_bot_kind.py` | add `held_entry` (concrete, `None`) |
| `src/modules/bots/domain/bot_lifecycle_fsm_matrix.py` | add `ENTRY_FILLED` and two cells; docstring |
| `src/modules/bots/domain/grid/grid_runtime.py`, `application/kinds/grid/grid_runtime_codec.py` | `held_entry` field and its optional key |
| `scripts/render_bots_design_tables.py`, `Docs/MODULES/bots/state-machines.md` | a `held-entry` generated block beside the lifecycle one, and the lifecycle table; the held-entry record's matrix is added under a new generated marker only if `render_bots_design_tables.py` is extended for it (otherwise the sentence "the held-entry matrix is read from `held_entry_fsm_matrix.py`" and the diagram are hand-written) |
| `Docs/MODULES/bots/05-building-blocks.md` | the new parts, marked as built and unused until 049D |
| tests | new and updated files of the plan |

## 6. Verification
Local note for the Windows PC: the unit `conftest.py` network block needs `socket.sendmsg`, which Windows lacks, so locally run with `--noconftest` (`.venv\Scripts\python.exe -m pytest --noconftest …`); CI runs the real conftest and is the authority.
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/contracts/test_i_bot_kind_held_entry.py tests/unit/modules/bots/contracts/test_held_entry_intent.py -q`, then `grep -rln "IBotKind" src tests scripts` read in full | unit | pass; no implementer file in the diff | `test_i_bot_kind_held_entry.py`, `test_held_entry_intent.py`: 6 passed; no implementer file in the diff | Pass |
| 2 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/domain/test_held_entry_verdict.py -q`, then one mutation per row group (flip the resend edge, the unread rule, the executed > 0 rule), each seen red, reverted | unit | pass; three mutations red | `test_held_entry_verdict.py`: 76 passed; three mutations (the resend edge, the unread rule, the executed > 0 rule) went red (5, 3 and 4 failures) and were reverted | Pass |
| 3 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/domain/test_held_entry_fsm_matrix.py tests/unit/modules/bots/contracts/test_held_entry_record.py -q` | unit | pass | `test_held_entry_fsm_matrix.py`, `test_held_entry_record.py`: passed | Pass |
| 4 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/domain/test_bot_lifecycle_fsm_matrix.py tests/unit/modules/bots/application/services/test_bot_transition_levels.py -q` | unit | pass; the diff of the matrix test is exactly two rows and one event | `test_bot_lifecycle_fsm_matrix.py`, `test_bot_transition_levels.py`: 320 passed; the matrix test gains exactly two rows | Pass |
| 5 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/application/kinds/grid -q -k codec` | unit | pass | `test_the_runtime_codec_keeps_the_held_entry.py`: passed (round trip, old file, unknown key, four damaged records) | Pass |
| 6 | `python3 scripts/render_bots_design_tables.py --check` and `.venv/bin/python -m pytest tests/unit/scripts/test_render_bots_design_tables.py -q` | unit | exit 0, pass | `render_bots_design_tables.py --check` exit 0 after `--write` | Pass |
| all | the commit tier (`ci-rule.md` §1, "Every Commit") and `tests/unit/architecture`; every test that names `BotLifecycleEvent`, `GridRuntime` or `IBotKind` (read the whole `grep -rln` output) | unit | green | ruff and ruff format clean on the touched files; mypy: 230 errors with and without the change, none in `modules/bots`; `tests/unit/modules/bots` (non-UI), `tests/unit/architecture`: green; the UI tests need the real conftest and run in CI | Pass |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/state-machines.md` (the generated table, regenerated here: its guard fails otherwise), `Docs/MODULES/bots/05-building-blocks.md`. The runtime sequences and the held-entry text of SPEC-014 stay for 049H.

## Implementation notes
- **Windows PC.** The unit `conftest.py` network block needs `socket.sendmsg` (absent on Windows) and some tests import `fcntl`, so the suites ran with `--noconftest`: the non-UI tests of `tests/unit/modules/bots` and `tests/unit/architecture` pass; 22 failures and 226 errors are all under `tests/unit/modules/bots/ui` (fixtures from the conftest) and `test_rule_navigation_is_complete.py`, none touching this change. CI runs the real conftest and is the authority.
- **A contradiction found and settled.** The decision's §5 said a `REJECTED` resting order falls back, while D20 (the owner's) and 049D's AC4 say it is replaced within the bound; the verdict follows D20 and the §5 row is corrected in the same pull request.
- **Where `HeldEntryTiming.resend_after` comes from.** The domain cannot import the exchange constant; the default 10 s is pinned to `SIGNED_REQUEST_RECV_WINDOW_MS` + 5 s by a test, so the two cannot drift apart silently.
- **Not changed.** No production code calls the port, the record or the verdict; `GridKind` does not override `held_entry`.
- **Review round 1 of this pull request (2026-12-20), answered:** the 60 s gap counts from `sent_at` for the first order; `executed` has no default on status or stream evidence and contradictory evidence is refused; the `RESTING`/`None` row has its three steps (`READ_TRADES_FIRST`, then `CANCEL_AND_REREAD`, then `HALT_ENTRY_UNKNOWN` from `ENDING`); an open order that grew while `ENDING` is `BOOK_PARTIAL`; the held-entry matrix is a generated block in `state-machines.md`; `HeldEntryRecord` has the helpers the keeper advances it with (`acknowledged_at`, `read_none_after_window`, `reconstruction_done`). **For 049D's keeper:** carry out `CANCEL_AND_REREAD` as `cancel_asked` then a status read, set `reconstruction_done` only after the trades and holding showed nothing, and on `BOOK_PARTIAL` while `ENDING` book the growth and ask for the cancel again on the next beat.
