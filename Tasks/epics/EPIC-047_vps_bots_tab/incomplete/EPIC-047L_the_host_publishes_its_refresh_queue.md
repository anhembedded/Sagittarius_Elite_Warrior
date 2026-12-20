# EPIC-047L — The host publishes its refresh queue in state/refresh-queue.json

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Medium — a mirrored file shape, one ordering function shared with the worker
**Readiness:** Draft — waits on the owner's answer to [the decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) §4; the Definition of Ready is completed when it is given
**Source:** the owner, 2026-12-20: *"I need a UI that shows the buffer of this queue, and check the root cause, and see whether it needs a FIX or a DEV."* (after the MAIN_NET_ETH incident)
**Risk:** 🟡 — touches the refresher's step on the real-money host; read-only, no exchange call
**Complexity:** M — one contract, one ordering extraction, one publisher binding, one wire root
**Epic:** [EPIC-047](../README.md)
**Depends on:** None once the owner answers O2

---

## 1. Context and problem

### 1.1 Context
The refresher's queue exists only in the worker's memory (record §1). This publishes it, as `host-facts.json`, `host-reads.json` and `venue-symbols.json` are published.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-3 | The queue cannot be seen | it is held only by the worker (record §1) |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| [the decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) | §1, §2, §3 | Authoritative | 2026-12-20 |
| `src/modules/operations/application/vps_facts_refresher.py` | `FactsRefresher` | Authoritative | `a7496d6f` (to be re-pinned when Ready) |

### 1.4 Scope
- **In scope:** `operations/contracts/refresh_queue_document.py` (frozen dataclasses), `operations/application/vps_refresh_order.py` (`ordered_jobs`, shared by `_candidate`), a `RefreshQueueView` built at the end of `FactsRefresher.step`, its publisher binding in `vps_feed_bindings.py`, the wire root, `Docs/MODULES/operations/`, the runbook's file list.
- **Out of scope:** the tab's view (047M); the order change (047N); any new exchange call.
- **Invariants to preserve:** The worker is the only thread that touches the refresher's lists; the view is an immutable copy handed over under a lock; the publisher never waits on the worker; no exchange text in the file; the file is bounded (50 jobs, 100 bots); no setting or dependency.

## 2. Evaluation criteria (CR-n)
Cited from the decision record §3 and the Design task's CR-1 to CR-5 ([EPIC-047K](EPIC-047K_design_the_vps_tab_shows_the_hosts_refresh_queue.md)).

## 3. Acceptance criteria
- [ ] 1. `state/refresh-queue.json` is written atomically, owner-only, with the epic's header, when the queue changes and at the heartbeat.
- [ ] 2. The first listed job is the job the next step takes (one ordering function).
- [ ] 3. The file is bounded and carries only fixed phrases.
- [ ] 4. Zero added exchange requests.

## 3a. Reuse
`DocumentPublisher`, `HostFactsPublishing`, `HostFactsHeader`: used. No catalog row for a published file; none needed.

## 4. Approach

### 4.1 Selected solution
- **Solution:** as the decision record's D-number for this task; not locked until the owner answers.
- **Rationale:** the record §3.1.
- **Authority:** Pending (the owner).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 0 | `vps_facts_refresher.py` → `_sync`, `_settle`; `vps_refresh_report.py` → `RefreshReport` | the two INFO lines of decision D5 (`[vps-refresh-known]`, `[vps-refresh-asked]`) and the summary's span; `python3 scripts/render_log_templates.py --write` | the next new bot's journal shows its lag, its read times and weights |
| 1 | `vps_facts_refresher.py` → `_candidate` | extract the order into `ordered_jobs` | behaviour unchanged, tests green |
| 2 | the contract and the view | build `RefreshQueueView` at the end of `step` | an immutable value |
| 3 | `vps_feed_bindings.py` | a `DocumentPublisher` for it | file appears |
| 4 | wire roots | add the root and its contract test | round trip equal |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** an input off its baseline; the plan needs a setting, a dependency or an Engine file; a step needs the tab to read the exchange.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/modules/operations/…` | as the plan |
| `Docs/MODULES/operations/` | the published-file table and the thread note |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `pytest tests/unit/modules/operations -q` | unit | pass | Not done | Not done |
| 2 | `pytest …/test_the_queue_view_is_the_order_the_worker_takes.py -q` | unit | pass | Not done | Not done |
| 3 | `…/test_the_queue_view_is_bounded_and_fixed_words.py` | unit | pass | Not done | Not done |
| 4 | `…/test_the_queue_file_matches_the_reads.py` | integration | zero added requests | Not done | Not done |

- **Review:** a reviewer session for the code PR (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/MODULES/operations/` (the file, the thread, the poll constant), `Docs/OPERATIONS/headless_runbook.md` (the file list).
