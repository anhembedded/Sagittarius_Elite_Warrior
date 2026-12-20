# EPIC-049G — The backtest enters a held entry on the step the live order would fill

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Medium — one rule, one parity test
**Readiness:** Draft — waits on 049C and the owner's O5b (after the probe: the Spot slice that places orders may be built)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟡 — the backtest's numbers change for held-entry plans
**Complexity:** M
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049C

---

## 1. Context and problem

### 1.1 Context
D16: `WaitingReplay` enters on the first step one tick through the trigger (`grid_fill_rule`), whatever the close and range; the sampled rule stays for kinds and fallbacks that use it. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A replay that enters on a close inside the band disagrees with a live fill on a wick. | `WaitingReplay` today. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/domain/grid/waiting_replay.py` | → `WaitingReplay` | Authoritative | `b87f2b3` |
| `src/modules/bots/domain/grid/grid_fill_rule.py` | the strict touch rule | Authoritative | `b87f2b3` |

### 1.4 Scope
- **In scope:** `WaitingReplay`, the result's entry kind, the parity test
- **Out of scope:** the live code
- **Invariants to preserve:** the oracles of recorded runs stay untouched; the partial fill and the queue are a price knowingly paid, locked by a test

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Same entry step live and replay | a driven price path | PRB-1 |

## 3. Acceptance criteria
- [ ] 1. A wick below a LONG trigger enters the replay at the live fill step.
- [ ] 2. A sampled-mode plan enters exactly as before.

## 3a. Reuse
`None: no UI need`.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Reuse the fill rule of the ladder.
- **Rationale:** One definition (P3).
- **Authority:** The decision once accepted.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `waiting_replay.py` | held-entry branch | entry on the touch step |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** The existing recorded oracles change (stop and report).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/domain -q` | unit | pass | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/SPEC/SPEC-014_run_a_grid_bot.md` (049H)
