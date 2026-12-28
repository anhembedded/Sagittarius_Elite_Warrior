# EPIC-050H — Independent review of Wave 1 (UI, VPS refresh, and bridge shard handle reuse)

**Status:** 🔵 Backlog
**Task type:** Review
**Reasoning demand:** Low — bounded review of two small Execution PRs and one SQLite benchmark verdict.
**Readiness:** Draft — waits on `EPIC-050A`, `EPIC-050B`, and `EPIC-050G`.
**Source:** Owner request (2026-12-29): *"ủa mà từng tầng thì có task review đi, chứ review design cuối nhièu tần thì ko hợp lý"* — "Each layer should have its own review task; one final design review spanning many layers doesn't make sense."
**Risk:** 🟢 — read-only audit in a fresh reviewer session.
**Complexity:** S — Wave 1 scope only (`050A`, `050B`, `050G`).
**Epic:** [../README.md](../README.md)
**Depends on:** [EPIC-050A](EPIC-050A_coalesce_bot_log_and_guard_host_line.md), [EPIC-050B](EPIC-050B_account_refresh_cooldown_and_idle_queue_view.md), [EPIC-050G](EPIC-050G_evaluate_readonly_candle_shard_connection_reuse.md)

---

## 1. Context and problem

### 1.1 Context
Wave 1 covers low-risk UI rendering (`050A`), VPS refresh cooldown/idle rebuilds (`050B`), and the read-only bridge SQLite handle-reuse evaluation (`050G`). Reviewing this layer right at Wave 1 exit catches drift before Wave 2 and Wave 3 build on top.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Wave 1 mixes two Execution PRs and one evaluation verdict across UI, VPS refresh, and bridge; without a layer gate, cross-cutting regressions (e.g. `BOT-241` E6 cooldown conflict, `mode=ro` invariant) could slip past wave close. | No Wave 1 review task existed. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `incomplete/EPIC-050A_*.md`, `completed/EPIC-050A_*.md` | Acceptance criteria & evidence | Authoritative | Wave 1 PRs |
| `incomplete/EPIC-050B_*.md`, `completed/EPIC-050B_*.md` | Acceptance criteria & evidence | Authoritative | Wave 1 PRs |
| `incomplete/EPIC-050G_*.md`, `completed/EPIC-050G_*.md` | Benchmark numbers & reuse verdict | Authoritative | Wave 1 PRs |
| `.claude/skills/pr-review/references/rubric.md` | Full 111 Check ID rubric | Authoritative | current `master-warrior` |

### 1.4 Scope
- **In scope:** Read-only check of Wave 1 outcomes only: batched `BotLogPanel` update + scroll preservation, `HostLineBar` no-op guard, `ACCOUNT` cooldown preserving `BOT-241` E6, `vps_facts_refresher.py <= 400`, idle queue-view skip, and `ReadOnlyCandleShards` `mode=ro` benchmark verdict.
- **Out of scope:** Wave 2 (`050C`/`050D`/`050F`) and Wave 3 (`050E`) — each has its own review task (`050I`, `050J`).
- **Invariants to preserve:** Reviewer independence (`task-contract.md` §5); never modify code directly.

## 2. Acceptance criteria
- [ ] 1. Fresh reviewer session posts `Verdict: PASS` or `NEEDS_REVISION` covering `050A`, `050B`, and `050G`.
- [ ] 2. Every finding is triaged as `execution defect` or `design/contract defect` with its owner task id.
- [ ] 3. `README.md` §2 rows for Wave 1 have verified before/after evidence.

## 3a. Reuse
None: read-only `Review` task reusing `.claude/skills/pr-review/references/rubric.md`.

## 4. Approach

### 4.1 Selected solution
Fresh read-only audit of Wave 1 PR verdicts, tests, and benchmark evidence at Wave 1 exit.

### 4.2 Plan
| Step | Target | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `050A` & `050B` PRs / logs | Verify `ci-local.ps1 -Full` green, review verdicts, and metrics | Evidence confirmed |
| 2 | `050G` benchmark & verdict | Confirm `mode=ro` & WAL safety checked; check follow-up DoR if reuse chosen | Clear verdict |
| 3 | Verdict note | Record `PASS` / `NEEDS_REVISION` and triage | Wave 1 gate closed |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** Any `BOT-241` E6 regression, god-file breach (`> 400`), or `mode=ro` violation blocks Wave 1 close.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/incomplete/EPIC-050H_review_wave1_ui_and_vps.md` | Record verdict and triage (move to `completed/` on `PASS`) |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–3 | Fresh reviewer session report + `pytest tests/unit/test_task_board_is_consistent.py -q` | manual/unit | `Verdict: PASS` | Not done | Not done |

- **Review:** This task *is* the independent Wave 1 review.

## 7. Docs touched
none (read-only audit).

## Implementation notes (written when done)
Not started yet.
