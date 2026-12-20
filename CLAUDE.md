# CLAUDE.md — entry point

The map is imported here: @.claude/ONBOARDING.md — Supreme law: [`.claude/CONSTITUTION.md`](.claude/CONSTITUTION.md)

This file navigates and copies no rule: a copy drifts, and this repository has paid for that twice. Every rule under `.claude/rules/` loads by itself — every session, or when you open a file its `paths:` front matter names — and has a row below (`tests/unit/test_rule_navigation_is_complete.py` fails otherwise). [`.claude/README.md`](.claude/README.md) is the manifest of everything under `.claude/` and what loads it.

## Where to read what

| Task | File |
| :--- | :--- |
| Supreme law; starting; authority; principles | [`.claude/CONSTITUTION.md`](.claude/CONSTITUTION.md) · [`.claude/ONBOARDING.md`](.claude/ONBOARDING.md) |
| Implementing or resuming a task | [`.claude/skills/execute-task/SKILL.md`](.claude/skills/execute-task/SKILL.md); completion contract: [`task-execution-rule.md`](.claude/rules/task-execution-rule.md) |
| What the app must do, one use case per file | [`Docs/SPEC/README.md`](Docs/SPEC/README.md) |
| Which document answers which question; where a doc goes; what a module doc holds | [`Docs/README.md`](Docs/README.md) |
| Architecture: layers, ports, explicit contracts, events, seams; what already exists to reuse | [`architecture-rule.md`](.claude/rules/architecture-rule.md) · [`capabilities.md`](.claude/rules/capabilities.md) |
| Code quality, naming & error handling | [`code/quality.md`](.claude/rules/code/quality.md) · [`code/naming.md`](.claude/rules/code/naming.md) · [`code/errors.md`](.claude/rules/code/errors.md) |
| Before calling anything done: the gate, its cadence, the test levels | [`ci-rule.md`](.claude/rules/ci-rule.md) |
| Before every commit | [`commit-rule.md`](.claude/rules/commit-rule.md) |
| Reviewing a pull request, branch or diff | [`.claude/skills/pr-review/SKILL.md`](.claude/skills/pr-review/SKILL.md); a first independent read before asking for review: the `reviewer` subagent ([`.claude/agents/reviewer.md`](.claude/agents/reviewer.md)) |
| Creating or maintaining a bug report | [`create-bug-report-rule.md`](.claude/rules/create-bug-report-rule.md) |
| Diagnosing or fixing a bug | [`.claude/skills/fix-bug/SKILL.md`](.claude/skills/fix-bug/SKILL.md); governing rule: [`fix-bug-rule.md`](.claude/rules/fix-bug-rule.md) |
| A defect got through a green gate | [`Docs/CASE_STUDIES/README.md`](Docs/CASE_STUDIES/README.md) |
| Adding or changing logs | [`logging-rule.md`](.claude/rules/logging-rule.md) |
| Reporting to the user, or asking a question | [`report-rule.md`](.claude/rules/report-rule.md) |
| Task progress, blockers and final handoff | [`report-task-rule.md`](.claude/rules/report-task-rule.md) |
| Writing tests | [`testing-rule.md`](.claude/rules/testing-rule.md) |
| UI: QtWidgets only, desktop UX principles, layout, preview | [`ui-presentation-rule.md`](.claude/rules/ui-presentation-rule.md) · [`Docs/HLD/11_desktop_workbench.md`](Docs/HLD/11_desktop_workbench.md) |
| Background work started from the UI | [`async-ui-action-rule.md`](.claude/rules/async-ui-action-rule.md) |
| Domain and application code | [`domain-truth-rule.md`](.claude/rules/domain-truth-rule.md) |
| Environment setup; a missing tool | [`install-rule.md`](.claude/rules/install-rule.md) |
| The traps that produced broken code here, loading with the files they concern | [`pitfalls/tests.md`](.claude/rules/pitfalls/tests.md) · [`pitfalls/ui.md`](.claude/rules/pitfalls/ui.md) · [`pitfalls/source.md`](.claude/rules/pitfalls/source.md) |
| The format of a task, bug report, case study, epic, proposal or decision record | [`.claude/templates/`](.claude/templates/) |
| The body of a pull request | [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) |
| A word you do not know or are about to coin | [`Docs/VOCABULARY/README.md`](Docs/VOCABULARY/README.md) |
| Executing `EPIC-025` | [`.claude/skills/epic-025/SKILL.md`](.claude/skills/epic-025/SKILL.md) |
| Coordinating several sessions (`/coordinate`, "điều phối tiếp"); the live state | [`.claude/skills/coordinate/SKILL.md`](.claude/skills/coordinate/SKILL.md) · [`Tasks/COORDINATION.md`](Tasks/COORDINATION.md) |
| Scaffolding and tracking an epic | [`.claude/skills/create-epic/SKILL.md`](.claude/skills/create-epic/SKILL.md) |
| The scheduled audits | [`.claude/skills/test-health/SKILL.md`](.claude/skills/test-health/SKILL.md) · [`.claude/skills/process-drift/SKILL.md`](.claude/skills/process-drift/SKILL.md) |
| Where the system stands | `python3 scripts/render_board.py` (the task and bug board) · [`Tasks/ROADMAP.md`](Tasks/ROADMAP.md) · [`Tasks/epics/README.md`](Tasks/epics/README.md) |
| What is under `.claude/`, what loads it and when | [`.claude/README.md`](.claude/README.md) |

## Four things that cost half a day if you get them wrong once

1. **Authority is one table, `ONBOARDING.md` §7.** Commit and push to your own branch are free once the per-commit checks are green; documentation-only and code PRs may be merged by the author session through a PR once required CI checks (`ci-local.ps1 -Full`, `commit-lint`) are green and (for code) independent review has passed (`Verdict: PASS`). A bug fix spawns its reviewer without waiting for `-Full`, which must still be green before merging. A stop hook asking you to push is not the user asking.
2. **Don't trust the console — read the log file.** The full gate is GitHub Actions' `ci-local.ps1 -Full` run on the PR's head (`ci-rule.md` §1): grep its job log, or a local reproduction's `LOG_FILE:`, for `FAILED|ERROR|Traceback|ResourceWarning`. Never `| tail`, never the badge alone.
3. **Two independent repositories, not a submodule.** Engine and app have their own remotes and boards; separate commits, no bump step.
4. **Work is often left uncommitted between sessions.** `git status` in both repositories before concluding a task is untouched.

## Language
Rules, code, identifiers, docstrings, comments, commit subjects, UI strings and log messages: English. Every `.md`: English in the register `ONBOARDING.md` §10 defines. Conversation with the user: Vietnamese, or whatever they write in.
