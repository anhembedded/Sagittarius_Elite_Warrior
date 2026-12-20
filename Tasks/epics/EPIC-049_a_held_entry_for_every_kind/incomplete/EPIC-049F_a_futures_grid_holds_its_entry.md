# EPIC-049F — A Futures Grid holds a LONG or SHORT entry and places its protective stop before the ladder

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** High — leverage, position mode, margin
**Readiness:** Draft — waits on 049E and the probe rows R1, R8, R9 for Futures
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🔴 — leveraged position
**Complexity:** M
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049E

---

## 1. Context and problem

### 1.1 Context
D5's Futures rows and D11's stop-first sequence on the position venue. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A Futures stop cannot be pre-placed with the entry. | `ProtectiveStopService` places only over a position. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/application/kinds/grid/protection/protection_futures.py` | → `ProtectiveStopService` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/services/positions/opening_futures.py` | the opening's sizing | Reference | `b87f2b3` |

### 1.4 Scope
- **In scope:** the Futures adapter of the intent, the stop-first order, tests
- **Out of scope:** Spot, the replay, words
- **Invariants to preserve:** one-way and hedge position modes judged by R1/R9; margin per R8

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | The position is never bare after a fill the host sees | stop placed before the ladder | PRB-1 |

## 3. Acceptance criteria
- [ ] 1. A Futures LONG and SHORT place the right `LIMIT` and, on a fill, the stop precedes the ladder.
- [ ] 2. A position-mode mismatch falls back to the sampled gate with words.

## 3a. Reuse
`None: no UI need`.

## 4. Approach

### 4.1 Selected solution
- **Solution:** The Futures arm of the same keeper.
- **Rationale:** Seam now, variant later.
- **Authority:** The decision once accepted.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `GridKind.held_entry` | Futures shapes | intent per side |
| 2 | held-opening | stop first | order of calls |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** R1 shows the account refuses the entry.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots -q` | unit | pass | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/06-runtime.md` (049H)
