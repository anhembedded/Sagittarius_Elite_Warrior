# EPIC-050H — Independent review of EPIC-050 designs and final epic exit criteria

**Status:** 🔵 Backlog
**Task type:** Review
**Reasoning demand:** Medium — cross-checks every decision record, safety invariant, and measurable goal across VPS, charting, core trading, and UI.
**Readiness:** Draft — waits on `EPIC-050C`, `EPIC-050E`, `EPIC-050F`, and `EPIC-050G` decision records (and delivered Wave 1–2 execution PRs).
**Source:** Owner request (2026-12-29): *"thê, task g, ủa có 1 task review desig cuối cùng đâu nhỉ? ni có load lai skill mới chưua?"* — "Where is a final design review task? Did you reload the new skill?"
**Risk:** 🟢 — read-only audit in a fresh reviewer session; produces verdict and defect triage (`execution` vs `design/contract`).
**Complexity:** S — single audit pass over decision records, PR verdicts, and measurable goals.
**Epic:** [../README.md](../README.md)
**Depends on:** [EPIC-050A](EPIC-050A_coalesce_bot_log_and_guard_host_line.md), [EPIC-050B](EPIC-050B_account_refresh_cooldown_and_idle_queue_view.md), [EPIC-050C](EPIC-050C_design_timeframe_aware_candle_sync_and_weight.md), [EPIC-050D](EPIC-050D_chart_gap_reload_guard_and_same_symbol_card_reuse.md), [EPIC-050E](EPIC-050E_design_core_grid_batch_cancel_stop_reads_and_retry.md), [EPIC-050F](EPIC-050F_design_incremental_volume_and_non_candle_live_updates.md), [EPIC-050G](EPIC-050G_evaluate_readonly_candle_shard_connection_reuse.md)

---

## 1. Context and problem

### 1.1 Context
`EPIC-050` spans four separate layers (VPS refresh, SSH bridge, charting/UI, and real-money core Grid execution) with multiple Design children (`050C`, `050E`, `050F`, `050G`). Per `.claude/skills/execute-task/references/task-contract.md` §1–§2 and §5, an independent `Review` task in a fresh session audits the combined design artefacts and exit criteria before closing the epic.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Per-PR reviews verify each slice alone but can miss cross-layer drift or conflicting assumptions between `050C`/`050E`/`050F`/`050G` and the safety invariants. | No epic-level `Review` task existed when `EPIC-050` was first scaffolded. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/README.md` | §1 Decisions, §2 Goals, §4 Phase exit criteria | Authoritative | epic HEAD |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/decisions/` | All `DECISION_*.md` records produced by `050C`, `050E`, `050F`, `050G` | Authoritative | epic HEAD |
| `.claude/skills/pr-review/references/rubric.md` | Full 111 Check ID rubric | Authoritative | current `master-warrior` |
| `.claude/skills/execute-task/references/task-contract.md` | §5 defect routing (`execution` vs `design/contract`) | Authoritative | current `master-warrior` |

### 1.4 Scope
- **In scope:** Read-only audit in a fresh reviewer session verifying: (1) no decision record weakens `run_once`, 70 % / 90 % `EXIT_GUARD` reserve, `BUG-266`, or `other_active_bot`; (2) every `EPIC-050` goal in `README.md` §2 has concrete before/after evidence or an explicit `defer`/`reject` verdict; (3) follow-up Execution contracts spawned by `050C`/`050E`/`050F`/`050G` meet DoR-1..7 before being marked `Ready`; (4) `TRACKING.md` Gantt matches `README.md` sub-task statuses.
- **Out of scope:** Editing code or modifying decision records directly (findings route back to the Executor or Planner per `task-contract.md` §5).
- **Invariants to preserve:** Reviewer independence — never run by the same session that authored the designs.

## 2. Acceptance criteria
- [ ] 1. Fresh reviewer session posts a written audit verdict (`PASS` or `NEEDS_REVISION`) covering every `DECISION_*.md` record and every row of `README.md` §2.
- [ ] 2. Every finding is triaged explicitly as an `execution defect` or a `design/contract defect` with its owner task id.
- [ ] 3. Every safety invariant listed in `README.md` §1 is verified intact across all accepted designs.
- [ ] 4. `TRACKING.md` Gantt, matrix, and `README.md` table agree 100 % before closing `EPIC-050`.

## 3a. Reuse
None: read-only `Review` task reusing `.claude/skills/pr-review/references/rubric.md`.

## 4. Approach

### 4.1 Selected solution
Independent read-only audit per `ONBOARDING.md` §7 Reviewer Protocol and `task-contract.md` §5.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `README.md` §1–§4 & `decisions/*.md` | Cross-check all accepted/deferred verdicts and safety invariants | No contradiction or silent drop |
| 2 | Completed Execution PRs (`050A`, `050B`, `050D`, …) | Verify evidence and CI logs match `README.md` §2 goals | Measurable proof per row |
| 3 | Follow-up Execution contracts | Check DoR-1..7 completeness on any new child marked `Ready` | Zero fake-Ready contracts |
| 4 | Audit comment / `Implementation notes` | Record verdict and triage list | Ready for owner sign-off to close epic |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** Any design or execution PR that violates a `README.md` §1 invariant blocks epic closure until resolved and re-reviewed.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/incomplete/EPIC-050H_final_design_and_epic_review.md` | Record review verdict and triage (moved to `completed/` when `PASS`) |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–4 | Fresh reviewer session audit report + `pytest tests/unit/test_task_board_is_consistent.py -q` | manual/unit | `Verdict: PASS` and consistent board | Not done | Not done |

- **Review:** This task *is* the independent cross-epic review; the author session never certifies its own work.

## 7. Docs touched
none (read-only audit; updates only this task file's verdict notes).

## Implementation notes (written when done)
Not started yet.
