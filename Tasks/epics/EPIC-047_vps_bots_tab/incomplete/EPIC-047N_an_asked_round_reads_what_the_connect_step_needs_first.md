# EPIC-047N — An asked round reads what the Connect step needs first

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** High — an ordering change inside the weight ceiling of a real-money host
**Readiness:** Blocked — the owner's answer to O3 ([record](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md)) is "after": the order of the asked round is changed only once the Host reads panel and the `[vps-refresh-asked]` lines have shown the real numbers on the host (not yet seen). It changes real-money host behaviour, so it needs the owner's word again with those numbers.
**Source:** the owner, 2026-12-20: *"I need a UI that shows the buffer of this queue, and check the root cause, and see whether it needs a FIX or a DEV."* (after the MAIN_NET_ETH incident)
**Risk:** 🟡 — reorders reads of a host whose ceiling guards the exit reserve; spends no more weight
**Complexity:** S — one ordering, a measurement before and after
**Epic:** [EPIC-047](../README.md)
**Depends on:** EPIC-047L; the owner's answer to O3 (measure first)

---

## 1. Context and problem

### 1.1 Context
An asked round reads FACTS, CANDLES, PLANNER, FILLS, and the venue's static read runs in the gaps; Connect needs an account, the planner and the rules, and CANDLES, the round's dearest read, sits before PLANNER (record §1, M2). It reads what Connect needs first and the rest after; the saving is to be measured, not assumed.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-2 | A new bot takes about two minutes to Connect | CANDLES, which Connect does not need, comes before PLANNER, which it does (record §1, M2) |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| [the decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) | §1, §2, §3 | Authoritative | 2026-12-20 |
| `src/modules/operations/application/vps_facts_refresher.py` | `FactsRefresher` | Authoritative | `a7496d6f` (to be re-pinned when Ready) |

### 1.4 Scope
- **In scope:** `vps_facts_refresher.py` → `_candidate`, `_take_requests`, `ASKED_ROUND`; the tests of an asked refresh.
- **Out of scope:** the race (BUG-282); any ceiling, pacing or setting change.
- **Invariants to preserve:** The ceiling holds at 1, 5 and 20 bots; asked reads stay `ROUTINE`; the sum of weight per asked round is unchanged; a failed FACTS ends the round as today.

## 2. Evaluation criteria (CR-n)
Cited from the decision record §3 and the Design task's CR-1 to CR-5 ([EPIC-047K](../completed/EPIC-047K_design_the_vps_tab_shows_the_hosts_refresh_queue.md)).

## 3. Acceptance criteria
- [ ] 1. A new bot on a venue that holds no rules for its symbol reaches Connected without waiting for CANDLES.
- [ ] 2. The weight spent by an asked round is the same as before.
- [ ] 3. The time to Connected is measured on the owner's host before and after.

## 3a. Reuse
None: no UI or application need; the ordering is the refresher's own.

## 4. Approach

### 4.1 Selected solution
- **Solution:** as the decision record's D-number for this task; not locked until the owner answers.
- **Rationale:** the record §3.1.
- **Authority:** Pending (the owner).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | a red test with the fake clock | the Connect-needed reads complete first | red today |
| 2 | `_candidate` | order the asked jobs by need | green |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** an input off its baseline; the plan needs a setting, a dependency or an Engine file; a step needs the tab to read the exchange.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/modules/operations/application/vps_facts_refresher.py` | the ordering |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `pytest tests/unit/modules/operations/vps_feed -q` | unit | pass | Not done | Not done |
| 2 | the ceiling test at 1, 5, 20 bots | unit | holds | Not done | Not done |
| 3 | the runbook row on the real host | manual | seconds recorded | Not done | Not done |

- **Review:** a reviewer session for the code PR (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/MODULES/operations/` (the asked round's order).
