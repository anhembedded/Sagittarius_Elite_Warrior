# EPIC-049H — The owner sees the held order everywhere a waiting bot is shown, and the specs say what the bot does

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Medium — words and documents
**Readiness:** Draft — waits on 049E and the owner's O5b (O1–O3 and O1b are answered)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟡 — wording on a real-money state
**Complexity:** M
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049E

---

## 1. Context and problem

### 1.1 Context
The Bots screen banner and badge, `bot list` and `bot show`, the alerts (placed, replaced, fell back, filled, partial fill held (D19), cannot be verified), SPEC-014 and the module docs of the decision's §8. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A bot that holds an order must say so, what it locks and why it fell back. | D12, D14. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `Docs/SPEC/SPEC-014_run_a_grid_bot.md` | the trigger and waiting paragraphs | Authoritative | `b87f2b3` |
| `Docs/MODULES/bots/state-machines.md` | `AWAITING_RANGE` | Authoritative | `b87f2b3` |

### 1.4 Scope
- **In scope:** the words, alerts and docs listed
- **Out of scope:** behaviour
- **Invariants to preserve:** one vocabulary: *held entry*; the module docs cite code by symbol, never a line

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Every surface that names a waiting bot names its order | tests and frames | PRB-1 |

## 3. Acceptance criteria
- [ ] 1. The banner, `bot list`, `bot show` and the alerts say what the bot holds, what it locks and why it fell back.
- [ ] 2. SPEC-014 and `Docs/MODULES/bots/` hold the held-entry facts of the decision's §8.

## 3a. Reuse
Check `capabilities.md` for `NoticeBar`, `StateBadge`, `plain_label` before building any widget.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Extend the surfaces that exist.
- **Rationale:** Reuse.
- **Authority:** The decision once accepted.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `plan_status_banner.py` | the held sentence | text test |
| 2 | `Docs/MODULES/bots/*.md` | the §8 list | module-doc guards |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** —

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots/ui tests/unit/modules/bots/cli -q` | unit | pass | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/SPEC/SPEC-014…`, `Docs/MODULES/bots/*`
