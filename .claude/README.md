# `.claude/` — the manifest

Everything an AI session on this repository is given, and what loads it. This is the one tree for it: the rules, the map, the workflows, the subagents, the formats and the settings. `CLAUDE.md` at the repository root is the entry point Claude Code reads first; it imports the map and routes by task.

## Layout, and how Claude Code treats each part

| Path | What it is | Loaded by |
| :--- | :--- | :--- |
| `CLAUDE.md` (root) | entry point: routes by task, copies no rule | Claude Code, every session; imports `ONBOARDING.md` |
| `CONSTITUTION.md` | supreme law: immutable axioms, authority bounds, non-negotiable principles | referenced by `CLAUDE.md` and `ONBOARDING.md` |
| `ONBOARDING.md` | the map: what loads when, lifecycles, authority, principles | the import above, every session |
| `rules/` | norms, one topic per file, every clause tagged with its enforcer; `rules/pitfalls/` holds the traps that produced broken code here | every session when the front matter has no `paths:`; on opening a matching file when it does (Claude Code discovers the directory recursively) |
| `skills/<name>/SKILL.md` | workflows: task execution, review, scheduled audits and the `EPIC-025` executor; a skill keeps its scripts and data beside it | the user with `/<name>`, or Claude from the `description` |
| `agents/<name>.md` | subagents that run in their own context, with their own tools and a preloaded skill | delegation, or `@<name> (agent)` |
| `templates/` | the formats: task (including epic children), bug report, case study, epic, tracking, the epic's phase documents (charter, discover, derisk), proposal, decision record | nothing loads them; a writer copies one and deletes its front matter |
| `settings.json` | project settings shared by every session: permission rules for the gate commands, a `SessionStart` hook printing `git status` | Claude Code |

Not here, on purpose: `Docs/CASE_STUDIES/` (knowledge for people and agents alike, indexed and guarded where the other design documents live; the one-line form of each study is a pitfall under `rules/pitfalls/`), and `.github/PULL_REQUEST_TEMPLATE.md` (GitHub fills it in). The engine repository keeps its own tree under `.agents/`; `ONBOARDING.md` §9 says which wins.

The platform's own description of these mechanisms: [memory and rules](https://code.claude.com/docs/en/memory), [skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [settings](https://code.claude.com/docs/en/settings), [hooks](https://code.claude.com/docs/en/hooks-guide).

## Executing a task

Use `/execute-task BOT-123` to implement a recorded task, `/execute-task continue <task path>` to resume one, or `/execute-task <requested outcome>` for new work. The skill establishes acceptance criteria, applies the relevant specialised rules, verifies the result and updates the existing task record. EPIC-025 work also uses its dedicated skill; bugs keep their bug-report workflow.

`rules/task-execution-rule.md` defines completion; `rules/report-task-rule.md` defines compact progress and handoff reports. Both load with task documents and are read explicitly by the skill. Authority, verification commands and commit conventions remain in their existing owners. `rules/report-rule.md` supplies shared language/context and the fuller form for major milestones.

Starting or resuming any task inside an epic first shows the user a Mermaid Kanban and Gantt chart of the whole epic, with the current task marked. Both `execute-task` and the specialised epic executor follow the Kanban contract in `rules/report-task-rule.md`.

Before showing Mermaid, use `skills/execute-task/references/mermaid-validation.md`: render the exact draft with the pinned official CLI, require a successful exit and fresh SVG, then display the checked source unchanged. The CLI runs from npm's cache; no application dependency is added.

## Using a template

Choose the format named by the workflow, copy it to that workflow's destination, and remove its YAML front matter and instructional comments. Replace every brace placeholder. Where a field offers alternatives separated by `/`, retain exactly one; those alternatives are instructions, not a preselected state. Fields and sections are required unless marked optional or conditional. Write `None`, `Pending`, `Not yet established` or `Not run` when that is the truth; an empty placeholder is not evidence.

Use `templates/task.md` for both standalone `BOT-nnn` tasks and `EPIC-nnnA` children. The latter live in the epic's `incomplete/` directory and link their parent README; follow `ONBOARDING.md` §3 and §6 when completing them. Proposals use `templates/proposal.md`; an accepted proposal links its delivery work rather than claiming that work is done. Decision acceptance and implementation evidence are separate fields.

Keep the existing specialised formats at their owning locations: `Docs/SPEC/SPEC-000_template.md`, `.github/PULL_REQUEST_TEMPLATE.md`, and the output sections of the scheduled audit skills. Do not duplicate them here.

## Inventory

Derived from the tree: `python3 scripts/render_claude_manifest.py` prints it from each file's front matter, and `tests/unit/architecture/test_claude_tree_is_wired.py` fails when this table differs from that output. Never edit the rows by hand — change the file's front matter and re-render.

<!-- manifest:begin -->
| Path | Kind | Loads | What it is |
| :--- | :--- | :--- | :--- |
| `ONBOARDING.md` | map | imported by `CLAUDE.md`, every session | The process map for any AI agent on Sagittarius Elite Warrior — layout, lifecycles, the real verification commands, authority, principles, and where the traps live. Imported by CLAUDE.md, so it is in context every session. |
| `settings.json` | settings | Claude Code, every session | 8 permission rules; hooks on `SessionStart`, `PreToolUse` |
| `rules/architecture-rule.md` | rule | `src/**/*.py` | Layers, ports and explicit contracts, CQRS, one abstraction per file, event placement, seams. Loads by path for every src/ file. |
| `rules/async-ui-action-rule.md` | rule | `src/**/*presenter*.py`, `src/**/*coordinator*.py` | Action identity, stale-callback fencing and cooperative cancellation for every background task started from the UI; the Coordinator pattern. |
| `rules/capabilities.md` | rule | `src/**/*.py` | The shared mechanisms this application already has (need, symbol, where, one current user), delivered whenever source code is opened so a change reuses one instead of building a second. The table is generated from `Capability:` docstring blocks. |
| `rules/ci-rule.md` | rule | every session | The one gate, its two-tier cadence, the diagnostic modes, the four test levels, failure handling, and the mandatory log scan. |
| `rules/commit-rule.md` | rule | every session | How a commit is made — Conventional Commits, atomic changes, the AI trailer, what never gets committed. Whether a commit, push or merge is allowed is ONBOARDING.md §7. |
| `rules/create-bug-report-rule.md` | rule | `Tasks/bug_report/**/*.md`, `.claude/templates/bug-report.md` | Create and maintain bug reports — unique IDs, observed evidence, honest unknowns, Bug Board entries and closure after verified fixes. |
| `rules/domain-truth-rule.md` | rule | `src/modules/*/domain/**/*.py`, `src/modules/*/application/**/*.py` | The system never lies about what it did — real coverage, real exchange filters, immutable snapshots, distinct trading facts, a UI that promises only what the engine delivers. |
| `rules/fix-bug-rule.md` | rule | every session | Fix defects at their mechanism — root cause, log evidence, regression proof, verification and eligible case studies; report creation and lifecycle belong to create-bug-report-rule.md. |
| `rules/install-rule.md` | rule | `requirements.txt`, `pyproject.toml`, `scripts/**`, `.github/workflows/**` | How the engine and dependencies are installed, the Python floor, and the rule that a missing tool is installed rather than reported. |
| `rules/logging-rule.md` | rule | `src/**/*.py`, `scripts/**/*.py` | Where a log line goes so one reproduce-and-send cycle locates a root cause; namespace, levels, tags, dev/debug modes. |
| `rules/report-rule.md` | rule | every session | Communicate with the user as a solution architect and delivery leader — outcomes, system impact, trade-offs and recommendations; implementation details only on request or when essential to a decision. |
| `rules/report-task-rule.md` | rule | `Tasks/**/*.md`, `.claude/templates/task.md` | Task reports with mandatory Mermaid Kanban and Gantt charts at epic-task start/resumption, observed progress, verification, delivery state and actionable blockers. |
| `rules/task-execution-rule.md` | rule | `Tasks/**/*.md`, `.claude/templates/task.md` | Senior developer execution contract — bounded scope, autonomous constitutional decisions without trivial questions, observable acceptance, and honest completion. |
| `rules/testing-rule.md` | rule | `tests/**/*.py` | How to write a test that can fail — what each level proves, no sleeps, invariants, boundary analysis with mutation checks, doubles from the interface, wiring asserted against the real graph. |
| `rules/ui-presentation-rule.md` | rule | `src/presentation/**/*.py`, `src/modules/*/ui/**/*.py`, `src/support/ui_kit/**/*.py`, `src/support/charting/**/*.py`, `src/shell/**/*.py` | The desktop UI contract — stock QtWidgets in the platform's look, Windows desktop conventions for menus, toolbars, dialogs, panels, tables, feedback and keyboard, each clause sourced and tested. |
| `rules/code/errors.md` | rule | `src/**/*.py`, `scripts/**/*.py` | Error handling, failing correctly, representing invalid states, and explicit dependencies. |
| `rules/code/naming.md` | rule | `src/**/*.py`, `scripts/**/*.py` | Naming rules revealing intent and preserving domain contract clarity. |
| `rules/code/quality.md` | rule | `src/**/*.py`, `scripts/**/*.py` | Typing boundaries, top-level imports only, single-scope FSM cohesion, schemas, and suppression rules. |
| `rules/pitfalls/source.md` | rule | `src/**/*.py` | Traps that produced broken source here — one line each, with the bug id. Loads with every src/ file. |
| `rules/pitfalls/tests.md` | rule | `tests/**/*.py` | Traps that produced broken tests here — one line each, with the bug or case-study id. Loads with every tests/ file. |
| `rules/pitfalls/ui.md` | rule | `src/presentation/**/*.py`, `src/modules/*/ui/**/*.py`, `src/support/ui_kit/**/*.py`, `src/support/charting/**/*.py` | Traps that produced broken UI code here — one line each, with the bug id. Loads with every presentation, module UI, ui_kit and charting file. |
| `skills/coordinate/SKILL.md` | skill | `/coordinate`, or Claude from its description | Coordinate several Claude sessions for the owner — read the live state, hand work to author and reviewer sessions, verify gates, merge, report. Use on /coordinate or "điều phối tiếp"; not for writing code yourself. |
| `skills/create-epic/SKILL.md` | skill | `/create-epic`, or Claude from its description | Scaffold, structure, and track an Epic and its child sub-tasks under Tasks/epics/EPIC-{nnn}_{slug}/. Use when planning, creating, or breaking down an epic into executable tasks. |
| `skills/create-skill/SKILL.md` | skill | `/create-skill`, or Claude from its description | Scaffold, author, or audit a repository skill (.claude/skills/<name>/SKILL.md) against constitutional invariants, modularity standards, and automated guards. Use when creating a new skill or auditing an existing one. |
| `skills/epic-025/SKILL.md` | skill | `/epic-025`, or Claude from its description | Execute one verified step of EPIC-025, the split of the application into bounded-context modules, when the user hands over the next step — reading order, the module-split invariants with their check commands, the per-step checklist, when and how to ask. On demand only. |
| `skills/execute-task/SKILL.md` | skill | `/execute-task`, or Claude from its description | Implement or resume a requested task or epic sub-task in this repository, from acceptance criteria through verification and reporting. Use when asked to do a task, continue its implementation or finish an agreed change; not for review-only, proposal-only or status-only requests. |
| `skills/fix-bug/SKILL.md` | skill | `/fix-bug`, or Claude from its description | Diagnose and repair a defect at its mechanism — root cause discovery, red-before regression proof, no hotfixes, bounded redesign, positive log verification, and case study eligibility. |
| `skills/pr-review/SKILL.md` | skill | `/pr-review`, or Claude from its description | Review a PR, branch or uncommitted diff for concrete defects, repository-rule violations and verification gaps. Use for requested reviews and pre-merge checks. |
| `skills/process-drift/SKILL.md` | skill | `/process-drift`, or Claude from its description | Audit whether the written process still matches what the repository does — rule contradictions, stale claims, quotations the cited file never contained, mechanisms the tree no longer has, board orphans, reference rot. Runs on a schedule (every 3 days) and leaves one dated file under Tasks/reports/process_drift/ whether or not it found anything. |
| `skills/test-health/SKILL.md` | skill | `/test-health`, or Claude from its description | Audit whether this repository's tests are still trustworthy — empty and vacuous tests, silent skips, tiers excluded from CI, allowlists with no completeness guard, duplicated fixtures, tests guarding deleted code, and rule clauses nobody enforces. Use on a schedule (every 3 days), before a release, after a large refactor, or whenever CI is green but bugs still reach users. |
| `agents/reviewer.md` | agent | delegation, or `@reviewer (agent)` | Independent, read-only review of a pull request, a branch or the uncommitted diff against this repository's own rules, using the pr-review skill in a context that did not write the change. Use before opening a pull request, when asked to review or audit a diff, or when a change touches a guard, a baseline or a rule. It reports findings; it never edits, commits or merges. |
| `templates/bug-report.md` | template | on demand, copied | The format of a bug report under Tasks/bug_report/incomplete/ (create-bug-report-rule.md). Copy it, fill every brace, delete this front matter. |
| `templates/case-study.md` | template | on demand, copied | The format of a case study under Docs/CASE_STUDIES/ — why the gate was green while it was broken. Three required sections, 35 lines at most, the check ships in the same commit. Copy it, fill every brace, delete this front matter, add the index row. |
| `templates/charter.md` | template | on demand, copied | The format of an epic's charter (Clarify) in the README.md of the epic's charter/ folder (Tasks/epics/README.md) — why the epic exists, its scope, constraints and acceptance; no solution chosen. Conditional: section 4 of the create-epic skill decides. Copy it, fill every brace, delete this front matter and instructional comments. |
| `templates/decision.md` | template | on demand, copied | The format of a decision record (ADR, Nygard 2011) inside an epic — decisions/DECISION_{date}_{slug}.md. Copy it, fill every brace, delete this front matter. |
| `templates/derisk.md` | template | on demand, copied | The format of an epic's De-risk index in the README.md of the epic's derisk/ folder (Tasks/epics/README.md) — throwaway experiments that confirm or overturn provisional decisions, one file per experiment beside it. Conditional: section 4 of the create-epic skill decides. Copy it, fill every brace, delete this front matter and instructional comments. |
| `templates/discover.md` | template | on demand, copied | The format of an epic's Discover survey in the README.md of the epic's discover/ folder (Tasks/epics/README.md) — the system read before any technical decision, layer by layer, ending in the unknowns De-risk must prove. Conditional: section 4 of the create-epic skill decides. Copy it, fill every brace, delete this front matter and instructional comments. |
| `templates/epic.md` | template | on demand, copied | The format of an epic's README.md under Tasks/epics/EPIC-nnn_slug/ (Tasks/epics/README.md). Copy it, fill every brace, delete this front matter. |
| `templates/proposal.md` | template | on demand, copied | The format of an unaccepted proposal under Tasks/proposal/PRO-nnn.md (ONBOARDING §3). Copy it, fill every brace, delete this front matter and instructional comments. |
| `templates/skill.md` | template | on demand, copied | The format of a repository skill under .claude/skills/<name>/SKILL.md (create-skill). Copy it, fill every brace, delete this front matter and instructional comments. |
| `templates/task.md` | template | on demand, copied | The format of a standalone task under Tasks/backlog/ or an epic child under its incomplete/ directory (ONBOARDING §3), as an Executable Task Contract (Planner – Executor – Reviewer). Copy it, fill every brace, delete this front matter and instructional comments. |
| `templates/tracking.md` | template | on demand, copied | The format of an epic's TRACKING.md under Tasks/epics/EPIC-nnn_slug/ — required for every epic; its Gantt is required and refreshed whenever a child changes state. Copy it, fill every brace, delete this front matter and instructional comments. |
<!-- manifest:end -->

## Adding one

- **A rule**: a file under `rules/` with a `description:` and, when it belongs to a kind of file, a `paths:` list of globs that match tracked files; a row in `CLAUDE.md`'s table and in `ONBOARDING.md` §1; every clause tagged `[gate: <step>]`, `[guard: <test file>]`, `[review: <ID>]` or `[eye]`, which `scripts/check_skill_prompt_references.py` checks (a table row is not a clause, so an obligation belongs in a list item or paragraph). A rule without `paths:` costs every session; the guard holds the total under its ceiling, which only falls.
- **A pitfall**: one line in the `rules/pitfalls/` file for its area, with the bug or case-study id.
- **A skill**: `skills/<name>/SKILL.md` whose `name` is the directory name; scaffold or validate via `.claude/skills/create-skill/SKILL.md`; a scheduled one obeys `ONBOARDING.md` §13.
- **A subagent**: `agents/<name>.md` with `name`, `description`, `tools`, and the skill it runs.
- **A template**: a file under `templates/` with a `description:`; the rule that governs the document points at it.
- Then `python3 scripts/check_skill_prompt_references.py` (every cited path must exist) and the re-rendered inventory above.
