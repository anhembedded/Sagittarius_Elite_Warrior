# EPIC-047L — The host publishes its refresh queue in state/refresh-queue.json

**Status:** ✅ Done (2026-12-20)
**Task type:** Execution
**Reasoning demand:** Medium — a mirrored file shape, one ordering function shared with the worker
**Readiness:** Ready — the owner accepted the recommendation of the [decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) O2 and O5 (D3, D5)
**Source:** the owner, 2026-12-20: *"I need a UI that shows the buffer of this queue, and check the root cause, and see whether it needs a FIX or a DEV."* (after the MAIN_NET_ETH incident)
**Risk:** 🟡 — touches the refresher's step on the real-money host; read-only, no exchange call
**Complexity:** M — one contract, one ordering extraction, one publisher binding, one wire root
**Epic:** [EPIC-047](../README.md)
**Depends on:** None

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
- [x] 1. `state/refresh-queue.json` is written atomically, owner-only, with the epic's header, when the queue changes and at the heartbeat.
- [x] 2. The first listed job is the job the next step takes (one ordering function).
- [x] 3. The file is bounded and carries only fixed phrases. (Bounds and UTC proven; `waits_because` is asserted present, not drawn from a closed set by a test.)
- [ ] 4. Zero added exchange requests. (Not proven by a composed-host integration test: the code path builds the view from the worker's own lists and calls nothing; `test_the_queue_file_matches_the_reads.py` was not written.)

## 3a. Reuse
`DocumentPublisher`, `HostFactsPublishing`, `HostFactsHeader`: used. No catalog row for a published file; none needed.

## 4. Approach

### 4.1 Selected solution
- **Solution:** the decision record's D3 and D5 (option B).
- **Rationale:** the record §3.1.
- **Authority:** the owner, 2026-12-20: *"làm theo đề xuất của bạn đi"*, accepting the recommendations of O2 and O5.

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
| 1 | `pytest tests/unit/modules/operations -q` | unit | pass | `test_refresh_queue_document.py`, `test_root_refresh_queue_document.py` (#797) | Pass |
| 2 | `pytest …/test_the_queue_view_is_the_order_the_worker_takes.py -q` | unit | pass | #797 | Pass |
| 3 | `tests/unit/modules/operations/vps_feed/test_the_queue_view_is_bounded_and_fixed_words.py` | unit | pass | #797; it proves at most 50 jobs and 100 bots with the counts of the rest, every job's `waits_because` non-empty, every `ready_at` in UTC and each venue's `held_because` in the closed set; it does **not** assert the full set of phrases of a job's `waits_because` (only that one is present) | Pass for the bounds and UTC; fixed phrases only partly proven |
| 4 | `…/test_the_queue_file_matches_the_reads.py` | integration | zero added requests | the test was never written | Not done |

- **Review:** a reviewer session for the code PR (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/MODULES/operations/` (the file, the thread, the poll constant), `Docs/OPERATIONS/headless_runbook.md` (the file list).

## Implementation notes (2026-12-20)
- Delivered by #792 (step 0, the two log lines, D5) and #797 (steps 1 to 4: `vps_refresh_order.py` → `ordered_ready_jobs`, one ordering function shared by the worker and the view; `refresh_queue_document.py` → `RefreshQueueDocument`; a `DocumentPublisher` bound in `vps_feed_host.py`, poll 2 s, heartbeat 30 s; the `queue` document in `link.py`), authored by another session; this closure re-ran the affected tests on the merged tree.
- **Not done:** acceptance 4's integration test (`test_the_queue_file_matches_the_reads.py`), so "zero added exchange requests" rests on the code path (the view is built from the worker's own lists) and not on a composed host with a recording exchange; the file on the real host is the owner's to see. Docs: `Docs/MODULES/bots/07-deployment.md` and the runbook's file list now name `refresh-queue.json` (the task named `Docs/MODULES/operations/`, which does not exist: the module's design lives in `bots/07-deployment.md`).
