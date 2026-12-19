---
description: The format of a standalone task under Tasks/backlog/ or an epic child under its incomplete/ directory (ONBOARDING §3), as an Executable Task Contract (Planner – Executor – Reviewer). Copy it, fill every brace, delete this front matter and instructional comments.
---

# {task id} — {the outcome, not the activity}

<!-- Use BOT-nnn for a standalone task or EPIC-nnnA for an epic child. Choose one value for status, task type, reasoning demand, readiness, risk and complexity. Remove optional fields that do not apply. Never name an AI model. -->
<!-- The contract's rules (classification, the seven Definition of Ready gates, stop conditions, defect routing): .claude/skills/execute-task/references/task-contract.md. Execute through .claude/skills/execute-task/SKILL.md; completion follows .claude/rules/task-execution-rule.md and chat reports follow .claude/rules/report-task-rule.md. -->
**Status:** {🔵 Backlog / 🟡 In progress / ✅ Done (YYYY-MM-DD) / ❌ Cancelled (YYYY-MM-DD; reason)}
**Task type:** {Research / Design / Execution / Review}
**Reasoning demand:** {Low / Medium / High} — {why: the ambiguity and trade-offs, independent of Complexity and Risk}
**Readiness:** {Draft / Ready / Blocked} — {the Definition of Ready verdict, or what it waits on}
**Priority:** {optional, backlog only: P1 / P2 / P3; delete otherwise}
**Board:** {standalone task only; one line the generated board shows: the outcome while open; the decision or root cause once Done (ONBOARDING §6). Links relative to `Tasks/`. An epic child has none: its epic README row is its board.}
**Source:** {who asked, when — the user's words quoted once, verbatim, then translated}
**Risk:** {🟢 / 🟡 / 🔴} — {what could break, one line}
**Complexity:** {S / M / L} — {why, one line}
**Epic (optional):** {link to the parent epic README}
**SPEC (optional):** {link to the use case this task implements or changes}
**Depends on:** {task or decision links and what must be ready, or None}

---

## 1. Context and problem

### 1.1 Context
{The real situation with evidence: `file:line` at a named commit sha, a measured number, the symptom, the owner's words. Why now.}

### 1.2 Problems (PRB-n)
<!-- State the obstacles without naming the solution. Give each a permanent id. An Execution task whose problems live in an upstream task or decision record cites them in one row. -->
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | {the hurdle} | {the mechanism behind it} |

### 1.3 Required inputs
<!-- DoR-1. For a Ready Execution task the Executor reads only this file and these inputs. Name the exact section, symbol (`path.py` → `Class.method`) or line range at a named commit, so no exploratory search is needed. -->
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| {repository path} | {heading, `Class.method`, or `#L10-L50`} | {Authoritative / Reference} | {commit sha, date or measured number} |

### 1.4 Scope
<!-- DoR-2. Write the rules that apply to the target files out here, so the Executor does not chase rule files. -->
- **In scope:** {the files, symbols and documents this task creates or changes}
- **Out of scope:** {adjacent work excluded, and where it lives}
- **Invariants to preserve:** {the layer and door rules, size and typing limits, guard baselines that only fall, behaviour that must not change, real-money conditions}

## 2. Evaluation criteria (CR-n)
<!-- Measurable criteria with permanent ids, set before the options are compared. An Execution task whose criteria are locked upstream cites them in one row; delete the section when there is nothing to compare. -->
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | {measurable criterion} | {threshold and how it is measured} | {PRB-n} |

## 3. Acceptance criteria
- [ ] 1. {An observable outcome, including the conditions under which it must hold.}
- [ ] 2. {A relevant failure or boundary outcome; omit if not applicable.}

## 3a. Reuse
{Required. For each UI or application need this task has, the catalog row or search checked (`.claude/rules/capabilities.md`), then `used <symbol>` or `not used because …`. `None: no UI or application need` is a valid answer, with the reason in the same line. Review check A7.}

## 4. Approach

### 4.1 Selected solution
<!-- DoR-3 and DoR-4. Research and Design tasks list the options (OPT-A, OPT-B) against CR-n and stay Draft for any owner choice. A Ready Execution task states one locked solution and leaves no fork for the Executor. -->
- **Solution:** {the choice, with the named pattern or vetted project it applies (`CONSTITUTION.md` P5); a restructuring shows as-is and to-be}
- **Rationale:** {why it meets CR-n and keeps the invariants}
- **Authority:** {the decision record, `PRO-nnn`, owner answer, or `ONBOARDING.md` §7 autonomy that settles it}

### 4.2 Plan
<!-- DoR-5. Ordered steps, each applied without re-planning. -->
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | {`path.py` → `Symbol`} | {the change or check} | {the observable intermediate state} |

### 4.3 Conditional handling and stop conditions
<!-- DoR-6. -->
- **Pre-authorised fallbacks:** {a known condition and what to do, or "None: any deviation is a stop condition"}
- **Stop conditions:** {when to halt, record in Resume and report: an authoritative input missing or off its baseline; the locked solution breaks a criterion or an invariant; a step needs an owner decision under `ONBOARDING.md` §7; an out-of-scope failure}

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| {path} | {what, and why} |

## 6. Verification
<!-- DoR-7. One row per acceptance criterion. The check is an exact command in backticks or a deterministic manual check, with its tier (ci-rule.md §2); documentation-only work names the document guards. Evidence and Result are written during execution ("Not done" until checked). -->
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | {`pytest tests/unit/... -q`} | {unit / integration / sanity / manual} | {pass condition or output} | {command output, log path, commit, or Not done} | {Pass / Fail / Not done} |

- **Review:** {a reviewer session for a code PR (`ONBOARDING.md` §7), none for documentation-only unless the owner asks; a defect is an execution defect (back to the Executor) or a design defect (Readiness to Draft, back to the Planner)}

## 7. Docs touched
{Required. Each document under `Docs/` this task changes, with the section, or `none, because …`. A task that changes a module's shape, a boundary, a lifecycle, a thread or a timing constant lists the file of that module's `Docs/MODULES/<module>/` folder here (`task-execution-rule.md`).}

## Implementation notes (written when done)
{The real bugs met, decisions taken, verification commands and results tied to the checked revision/snapshot, and the gate's `LOG_FILE:` path when applicable. Link evidence for each acceptance criterion and state the actual delivery state. Follow ONBOARDING §6 for standalone tasks and epic children alike.}

## Resume (optional; while unfinished)
{The last verified result, unchecked criteria, any blocker (an execution blocker or a design defect) and what releases it, and the next executable action. Record partial verification here without claiming Done; update or remove this section once resolved.}
