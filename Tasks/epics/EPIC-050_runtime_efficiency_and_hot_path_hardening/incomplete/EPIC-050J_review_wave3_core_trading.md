# EPIC-050J — Independent review of Wave 3 (Core Grid trading execution design)

**Status:** 🔵 Backlog
**Task type:** Review
**Reasoning demand:** High — real-money safety audit covering order submission, crash recovery (`BUG-266`), manual-order isolation, Stop sequencing, and worker queue liveness.
**Readiness:** Draft — waits on `EPIC-050E`.
**Source:** Owner request (2026-12-29): *"ủa mà từng tầng thì có task review đi, chứ review design cuối nhièu tần thì ko hợp lý"* — "Each layer should have its own review task; one final design review spanning many layers doesn't make sense."
**Risk:** 🔴 — real-money design gate; must pass before any follow-up Execution PR edits core Grid trading code.
**Complexity:** S — Wave 3 scope only (`050E`).
**Epic:** [../README.md](../README.md)
**Depends on:** [EPIC-050E](EPIC-050E_design_core_grid_batch_cancel_stop_reads_and_retry.md)

---

## 1. Context and problem

### 1.1 Context
`EPIC-050E` designs changes to real-money Grid trading paths (`GridStartSequence`, `GridHousekeeping`, `GridStopSequence`, `GridLadderPlacer`, `GridReconciler`, `ExchangeCallPolicy`, and `JsonBotStore`). Core trading deserves its own dedicated, high-rigor independent review gate before any Execution PR is authorized.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Merging core-trading design review into a cross-layer epic review dilutes attention on real-money failure modes (double-submit, cancelling user manual orders, stale inventory on Stop). | No dedicated Wave 3 review task existed. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `decisions/DECISION_*_core_grid_hot_path.md` | Produced by `050E` | Authoritative | Wave 3 |
| `incomplete/EPIC-050E_*.md` | CR-1..4 & safety matrix | Authoritative | Wave 3 |
| `.claude/skills/execute-task/references/task-contract.md` | §3 DoR-1..7, §5 defect routing | Authoritative | current `master-warrior` |
| `.claude/skills/pr-review/references/rubric.md` | Full 111 Check ID rubric | Authoritative | current `master-warrior` |

### 1.4 Scope
- **In scope:** Dedicated read-only safety audit of `050E`'s decision record: (1) `run_once` for order submits untouched; (2) 70 % / 90 % `EXIT_GUARD` reserve untouched; (3) targeted batch cancel strictly scoped to bot-tagged `origClientOrderIdList` (never `cancel_all_open_orders`); (4) skipping 2nd `register()` in `GridStopSequence` cannot miss fills landing during Stop; (5) `BUG-266` crash-safety preserved; (6) PR 431 `open_orders`-before-`register()` ordering preserved; (7) `other_active_bot` lease invariant preserved; (8) every spawned Execution contract meets DoR-1..7 with explicit fake-exchange/failure-mode tests.
- **Out of scope:** Wave 1 (`050H`) and Wave 2 (`050I`).
- **Invariants to preserve:** Reviewer independence (`task-contract.md` §5); never modify code or decision records directly; zero unreviewed real-money changes.

## 2. Acceptance criteria
- [ ] 1. Fresh reviewer session posts `Verdict: PASS` or `NEEDS_REVISION` checking all 8 safety invariants on `050E`'s decision record.
- [ ] 2. `cached_history_reader.py` overlap finding and `JsonBotStore.save()` benchmark evidence are verified.
- [ ] 3. Every `adopt` follow-up Execution contract is checked for DoR-1..7 and explicit owner approval requirements.
- [ ] 4. Every finding is triaged as `execution defect` or `design/contract defect` with its owner task id.

## 3a. Reuse
None: read-only `Review` task reusing `.claude/skills/pr-review/references/rubric.md`.

## 4. Approach

### 4.1 Selected solution
Dedicated fresh-session real-money design review blocking any Wave 3 Execution PR until `Verdict: PASS` and owner sign-off.

### 4.2 Plan
| Step | Target | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `050E` decision record | Audit PRB-1..5 against all 8 safety invariants | No weakened safeguard |
| 2 | Evidence check | Verify `cached_history_reader.py` trace and `JsonBotStore` timings | Grounded verdicts |
| 3 | Downstream Execution contracts | Audit DoR-1..7 and fake-exchange test coverage | Safe to hand off |
| 4 | Verdict note | Record `PASS` / `NEEDS_REVISION` and owner sign-off gate | Wave 3 gate closed |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** Any proposal touching untagged orders, retrying order submits, weakening `BUG-266`, or risking stale Stop inventory receives `NEEDS_REVISION` and returns to Planner (`050E`).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/incomplete/EPIC-050J_review_wave3_core_trading.md` | Record verdict and triage (move to `completed/` on `PASS`) |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–4 | Fresh reviewer session audit report + owner sign-off | manual | `Verdict: PASS` on all 8 invariants | Not done | Not done |

- **Review:** This task *is* the independent Wave 3 real-money design review.

## 7. Docs touched
none (read-only audit).

## Implementation notes (written when done)
Not started yet.
