# EPIC-049C — `IBotKind.held_entry`, the held-entry record and the verdict function exist and are proved on the fake exchange

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Medium — locked design, a state machine and a pure table
**Readiness:** Draft — the owner confirmed the scope (O5 = B) and O3 is answered (D20); the Planner still has to complete the plan and the verification matrix to the Definition of Ready before it is `Ready`
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟡 — no order is placed yet
**Complexity:** M
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**O6:** the verdict function's `unread` row implements O6's recommended default (nothing acts, the sampled gate stays off); the long-unread policy (a retry of the status read every 30 minutes and an alert at each unread retry, D23: the owner's "retry mỗi 30 phút") is 049D's.
**Depends on:** 049A accepted

---

## 1. Context and problem

### 1.1 Context
The port and the pure core of D4, D7, D9: no placement is wired, so the slice changes no real-money behaviour. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Every kind needs one way to declare a held entry without an abstract method (`BUG-026`). | `IBotKind` has closed-by-default concrete methods. |
| PRB-2 | The check's decisions must be one table, not branches in a service. | §5 of the decision. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/contracts/i_bot_kind.py` | → `IBotKind` | Authoritative | `b87f2b3` |
| `src/modules/bots/domain/bot_lifecycle_fsm_matrix.py` | → `BOT_LIFECYCLE_TRANSITIONS` | Authoritative | `b87f2b3` |
| `src/modules/bots/domain/grid/grid_runtime.py` and `grid_runtime_codec.py` | how an unknown runtime key is treated | Reference | `b87f2b3` |
| `src/modules/trading/contracts/order_status.py` | → `OrderStatus` | Reference | `b87f2b3` |

### 1.4 Scope
- **In scope:** `bots/contracts/held_entry_intent.py`, `held_entry_record.py`; `bots/domain/held_entry_fsm_matrix.py`, `held_entry_verdict.py`; one row in `IBotKind`; the matrix cells `entry_filled`; their tests; a test double of the port
- **Out of scope:** placement, cancel, the Grid's adapter, any UI
- **Invariants to preserve:** a port never gains an `@abstractmethod`; one file one abstraction level; ≤ 400 lines; the new cells are covered by the lifecycle guard; no function-local import

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Every row of the verdict table is a test | table-driven, mutation-checked | PRB-2 |
| CR-2 | A kind that does not override is unchanged | existing tests pass | PRB-1 |

## 3. Acceptance criteria
- [ ] 1. `IBotKind.held_entry` returns `None` by default and a frozen intent when overridden.
- [ ] 2. `held_entry_verdict` returns the action of every row of the decision's §5, and `unread` never acts.
- [ ] 3. `entry_filled` leaves `AWAITING_RANGE` and `RECOVERING` for `STARTING` and no other cell changes.
- [ ] 4. A record round-trips through the runtime codec and an old record without it decodes as sampled.

## 3a. Reuse
`None: no UI or application need`; searched `capabilities.md` for order placement and idempotency: none fits.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Concrete default port method + pure verdict function + a matrix file.
- **Rationale:** Frozen values keep invalid states unrepresentable; the matrix keeps the lifecycle in one file.
- **Authority:** The decision's D4, D7, D9 once accepted.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `i_bot_kind.py` → `IBotKind.held_entry` | add the concrete default | `None` |
| 2 | `held_entry_verdict.py` | implement §5 | table-driven test green |
| 3 | `bot_lifecycle_fsm_matrix.py` | add `entry_filled` and its two cells | guard green |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** A runtime codec rejects an unknown key (then the record is carried as a field of each kind's runtime: stop and report).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/domain tests/unit/architecture -q` | unit | pass | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/state-machines.md` (049H) — listed here for the cell
