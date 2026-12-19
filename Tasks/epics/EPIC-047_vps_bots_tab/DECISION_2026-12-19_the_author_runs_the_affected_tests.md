# ADR — The author runs the tests a change affects; the whole suite is the pull request's gate

**Epic:** [EPIC-047](README.md) (where it was measured; the rule it changes is repository-wide: [`ci-rule.md`](../../../.claude/rules/ci-rule.md) §1)
**Date:** 2026-12-19
**Status:** Accepted — the owner's direction, in a draft pull request for their reading before it merges
**Decided by:** the owner, in chat on 2026-12-19, while EPIC-047J ran its tests: *"việc chờ test hết module chiếm bao nhiêu phần % thời gian làm task thế, có thể nào update rule chỉ test module ảnh hưởng thôi ko? xong epic rồi mới full test"* ("how much of the task's time is waiting for every module's tests; could the rule test only the affected modules, and run the full test after the epic?").

| Label | Meaning |
| :--- | :--- |
| ✅ Established | measured in the session named beside it |
| 🟢 User decision | decided by the user; quoted above |

## 1. Context
**What was measured (✅, EPIC-047J session, 2026-12-19; wall clock from file times and the runs' own timers).** The task took about 62 minutes of implementation after the environment was ready. The runs the author chose to make beyond the commit tier: the focused module runs, about 6 minutes (`tests/unit/modules/*` and `shell`, `356.77 s`); the architecture guards, about 4 minutes each time (`1160 passed in 244 s`, `210 s`); and one whole-suite run (`tests/unit` and `tests/integration`, `7040 passed in 1723 s`, 28 minutes 43 seconds). Adding the runs that ended in a kill or a rerun, waiting on tests was about half of the task's time (an estimate, a few of those minutes overlapped writing code).
**What those runs found.** One real regression: a test double of a port that gained an abstract method (`pitfalls/source.md` 3), which a `grep` for the port's implementers, read whole and not cut with `head`, finds in seconds; the architecture guards found two further defects (a file over the size ceiling, a layer import), and the guards are already in the commit tier. Everything else failed identically on the base commit or was a load-order flake: a workbench conformance case, three UI timer tests, a missing `pwsh`.
**What the rule already said.** [`ci-rule.md`](../../../.claude/rules/ci-rule.md) §1 puts the full gate in GitHub Actions on the pushed head and "touched tests" in the commit tier, and forbids a local rerun of the full gate to "see for yourself". It did not say what "touched" means, so the wait was the author's own caution, not the rule's demand.

## 2. Decisions
| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | **"Touched tests" are defined**: the test directories of the module whose `src/` changed; every test naming a symbol whose signature or abstract surface changed, found by reading `grep -rln <Symbol> src tests scripts` whole; and `tests/unit/architecture`. The author never runs `tests/unit`, `tests/integration` or `tests/sanity` whole. | Accepted | 🟢 User decision | The author's wait per commit falls from tens of minutes to the module's run plus the guards (about 4 to 8 minutes). A defect only a whole-suite run would find is found by the PR's gate instead of earlier. |
| D2 | **The full gate is the pull request's, once per child.** An epic's full verification is the last child's `ci-local.ps1 -Full` run and the reviewer's reading of its job log. GitHub still runs the gate on every child (the branch ruleset requires it), and no local whole-suite run repeats it, except to reproduce a red CI. | Accepted | 🟢 User decision | No new mechanism and no weaker gate: nothing reaches `master-warrior` without the full run on its head. Running the full gate only at the end of an epic would need the epic's children to share one branch and one pull request, which is a different decision and is not taken here. |

## 3. Alternatives considered
| Option | Idea | Verdict |
| :--- | :--- | :--- |
| A. Keep it (the author decides how much to run) | Status quo | Rejected: it produced the 29-minute run for one regression a `grep` finds. |
| B. A script that picks the affected tests from imports | A selector (like `pytest-testmon`) | Not now: a new dependency and a script, for a saving the grep rule already gives; a later option behind the same rule if the grep proves too manual. |
| C. Full suite only after the epic, no CI per child | The owner's literal wording | Not possible as stated: the ruleset requires the full check on every pull request; D2 gives the same saving for the author's own time. |

## 4. Open questions
| # | Question | Blocks | Asked on |
| :-- | :--- | :--- | :--- |
| O1 | **Answered 2026-12-19, owner:** *"chỉ chạy gate đầy đủ khi hết epic"* (run the full gate only when the epic ends). Meaning taken: an epic's children share one branch and one pull request, so the full gate and one reviewer run once per epic (option C). Not yet in the rules: `ci-rule.md` §1 and `ONBOARDING.md` §7 (one reviewer per pull request, spawn at push) still describe one pull request per child, and the rule edit is a follow-up the owner reads before it merges. | the rule edit | 2026-12-19 |

## 5. Implementation evidence
| Decision | Delivery | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1, D2 | the bullet "Touched tests are the affected ones" in `ci-rule.md` §1 | In a draft pull request, not merged | `python3 scripts/check_skill_prompt_references.py` after the edit |
