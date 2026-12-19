# Executable Task Contract — Planner, Executor, Reviewer

Canonical reference for classifying, preparing, executing and reviewing a task under `Tasks/` (`.claude/templates/task.md`). Read by `.claude/skills/create-epic/SKILL.md` (the Planner) and `.claude/skills/execute-task/SKILL.md` (the Executor). Subordinate to `.claude/CONSTITUTION.md`; authority is `.claude/ONBOARDING.md` §7. Adopted on the owner's decision of 2026-12-19, ported from the owner's other project and adapted to this repository's gate, reviewer protocol and board.

## 1. Operating model
| Role | Responsibility | Entry condition | Output |
| :--- | :--- | :--- | :--- |
| **Planner** | Reads the broad context (rules, module design, decision records, the code), states the problems (`PRB-n`) and criteria (`CR-n`), sequences `Research` and `Design` before `Execution`, settles options within `ONBOARDING.md` §7 and stops for an owner decision, inlines the applicable rules and exact anchors into one self-contained contract | Approved scope: an owner request, an accepted `PRO-nnn`, a decision record, or an epic | A task file that passes §3 (`Readiness: Ready`), or one marked `Draft` / `Blocked` with the reason |
| **Executor** | Checks §3 at entry, reads only the task file and its required inputs (task section 1.3), executes the locked solution and plan step by step inside the scope, runs every check of the verification matrix, records the evidence | `Readiness: Ready` | Verified deliverables, the filled matrix, the board updated, a pull request |
| **Reviewer** | Audits the pull request in its own session (`ONBOARDING.md` §7 Reviewer Protocol, `.claude/skills/pr-review/SKILL.md`) against the contract's criteria and the repository's rules | The PR is pushed | A verdict on the PR and a triage of each defect (§5) |

## 2. Classification
Every new or upgraded task declares three fields beside `Status`, `Risk` and `Complexity`:
1. **`Task type:`** `Research` (facts, baselines, measurements, `PRB-n`, `CR-n`, candidates) · `Design` (options against `CR-n`, a locked design or decision record, the downstream `Execution` contract) · `Execution` (a locked solution implemented under a `Ready` contract) · `Review` (an independent audit in a fresh session).
2. **`Reasoning demand:`** `Low` / `Medium` / `High` — the ambiguity and the trade-offs the work needs, independent of `Complexity` (volume: a large mechanical change can be `Low`) and of `Risk` (blast radius: a real-money change with locked inputs and checks can be `Medium`).
3. **`Readiness:`** `Draft` (contract incomplete, an upstream task or decision open) · `Ready` (passes §3) · `Blocked` (waits on a task, an owner decision or a triggered stop condition recorded in `Resume`).

**No model names.** A task, epic, template or rule routes work by `Task type` and `Reasoning demand`, never by naming a model; the one place a model is named is the exclusion bullet of `ONBOARDING.md` §7.

## 3. Definition of Ready (DoR)
An `Execution` task is `Ready`, and may enter `🟡 In progress`, only when all seven hold:
| Gate | Requirement | Task section |
| :--- | :--- | :--- |
| DoR-1 Localised inputs | Each input's path, its exact section, symbol (`path.py` → `Class.method`) or line range at a named commit, its role (`Authoritative` / `Reference`) and baseline; no `TODO` | 1.3 |
| DoR-2 Bounded scope, invariants inlined | `In-scope`, `Out-of-scope`, and the rules that apply to the target files written out (layer, size, typing, guard baselines that only fall, real-money conditions) | 1.4 |
| DoR-3 Locked solution | The chosen approach, why, and its authority (a decision record, a `PRO-nnn`, an owner answer, or the autonomy of `ONBOARDING.md` §7) | 4.1 |
| DoR-4 Decisions resolved | No open owner question, no "choose during execution" fork | 4.1 |
| DoR-5 Localised plan | Ordered steps, each with its target (path and symbol) and its expected result | 4.2 |
| DoR-6 Exceptions and stops | Pre-authorised fallbacks and the stop conditions | 4.3 |
| DoR-7 Runnable verification | Every acceptance criterion has a matrix row whose check is an exact command in backticks or a deterministic manual check, with its test tier (`ci-rule.md` §2) | 3, 6 |

`Research`, `Design` and `Review` tasks need task sections 1.2, 2 and 3 and a plan; they may be `Ready` with options still open, because choosing is their work.

## 4. Executor protocol
1. Read the task file first, then only the inputs its section 1.3 lists, `Authoritative` first. The rules that load by themselves (`CLAUDE.md`, path-scoped rules) still apply; no exploratory search beyond them for a `Ready` `Execution` task. A bug fix is not a contract: its pattern scan (`fix-bug-rule.md` §2) stays.
2. Confirm each `Authoritative` input still matches its baseline; a mismatch is a stop condition.
3. Follow task sections 4.1 and 4.2 in order. Do not reopen the options, edit the criteria of section 3, touch `Out-of-scope` files or change a locked decision.
4. Iterate with the commit tier (`ci-rule.md` §1, "Every Commit"); the full gate is the PR's GitHub Actions `ci-local.ps1 -Full` run.
5. The epic Kanban and Gantt of `report-task-rule.md` are still shown at the start of an epic child (owner, 2026-12-19: kept, not waived for `Ready` tasks).
6. **Stop** — record the evidence in `Resume`, set `Readiness: Blocked`, report — when: an authoritative input is missing or contradicts its baseline; evidence shows the locked solution cannot meet a criterion or breaks an inlined invariant; a step needs an action `ONBOARDING.md` §7 reserves for the owner (real-money behaviour, a dependency, a setting, an Engine file, user data, a secret, scope); a failure outside `In-scope` cannot be fixed inside the contract.

## 5. Verification, review and defect routing
- **The Executor's checks:** every row of task section 6 is run and its evidence (command output, log path, commit) and result (`Pass` / `Fail`) written; a row without evidence stays `Not done`.
- **The review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); a documentation-only PR gets none unless the owner asks. The Executor never certifies its own work.
- **Triage by root cause:** an **execution defect** (a missed step, a broken test, a deviation from the locked solution while the design holds) goes back to the Executor under the same contract; a **design or contract defect** (the locked solution is wrong, an input or constraint was mis-stated, a criterion is unreachable) sets `Readiness: Draft` or `Blocked`, is recorded in `Resume`, and goes back to the Planner, who revises the contract or the decision record.

## 6. Elasticity and migration
- **By type:** `Execution` fills every DoR section; when its `PRB-n` and `CR-n` live in an upstream task or decision record, task sections 1.2 and 2 cite them in one row. `Research` / `Design` focus on sections 1.2 and 2, the options in 4.1 and their steps in 4.2. `Review` lists the artefacts and the rubric as `Authoritative` inputs and records the triage in its notes.
- **Migration:** a task written before 2026-12-19 without the three classification fields stays valid. A new task, and an open task when it is resumed, re-scoped or handed to an Executor, is upgraded to the contract first.
- **What checks it:** nothing mechanical yet; a reviewer reads the fields (P4: a present field never proves a sound design). A guard that a `Ready` `Execution` task carries every DoR section is a proposed follow-up, not built.
