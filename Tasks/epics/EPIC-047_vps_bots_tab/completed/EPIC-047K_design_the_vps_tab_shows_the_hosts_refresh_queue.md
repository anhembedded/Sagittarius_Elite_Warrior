# EPIC-047K — Design: the VPS tab shows the host's refresh queue

**Status:** ✅ Done (2026-12-20) — the design is written and the owner answered the record's §4 (D2 and `BUG-283` option B excepted, see the record's header)
**Task type:** Design
**Reasoning demand:** High — two mechanisms in one incident (a race and an ordering), a new published file, a UI over it, and a FIX/DEV verdict the owner asked for
**Readiness:** Ready — a Design task chooses; its options are in the record and the owner's answer closes it
**Source:** the owner, 2026-12-20: *"I need a UI that shows the buffer of this queue, and check the root cause, and see whether it needs a FIX or a DEV."* (after the MAIN_NET_ETH incident)
**Risk:** 🟢 — documentation only; no source, setting or dependency changes
**Complexity:** M — code read across the refresher, the budget, the dispatcher and the connection answer; one decision record
**Epic:** [EPIC-047](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
In the VPS tab the owner created a Draft bot (`MAIN_NET_ETH`, `uc6bf3`, Futures Mainnet). The desktop log shows two refusals of `refresh-facts` seconds after `add`, an accepted ask at 14:48:55 and Connected at about 14:51:29. [the decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) holds the timeline, the code read at `a7496d6f` and its worked arithmetic.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | The host refuses an ask for a bot it has just created | `FactsRefresher.request` judges against `State.known`, refreshed only at the worker's next step (record §1, M1; [BUG-282](../../../bug_report/completed/BUG-282_the_host_refuses_refresh_facts_for_a_bot_it_has_just_created_as_an_unknown_bot.md)) |
| PRB-2 | A new bot takes about two minutes to Connect | the asked round reads CANDLES and FILLS before the symbol rules, each followed by a pace hold (record §1, M2) |
| PRB-3 | The owner cannot see what the host is reading or why it waits | the queue lives only in the worker's memory; `RefreshReport` is a log filter |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/operations/application/vps_facts_refresher.py` | `FactsRefresher.request`, `_sync`, `_candidate`, `_take_requests`, `_attempt` | Authoritative | `a7496d6f` |
| `src/modules/operations/application/vps_refresh_budget.py`, `vps_refresh_costs.py`, `vps_weight_ledger.py` | `VenueBudget.pace`, `PLANNING_WEIGHT`, `WeightLedger` | Authoritative | `a7496d6f` |
| `src/modules/bots/adapters/remote_host/remote_connection.py` | `connection_of` (needs account, planner and rules) | Authoritative | `a7496d6f` |
| `src/modules/operations/application/document_publisher.py` | `DocumentPublisher.tick`; `host_reads_document.py`, `venue_symbols_document.py` | Reference (the shape to mirror) | `a7496d6f` |
| [the 2026-10-27 record](../DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md) | D1, D2, D4 | Authoritative | 2026-10-27 |

### 1.4 Scope
- **In scope:** the decision record, BUG-282, the Execution tasks 047L, 047M and 047N as Draft, the learning page, the epic's bookkeeping.
- **Out of scope:** any change under `src/`, `tests/`, `scripts/`; the Bots tab's own screens; a venue-level refresh verb.
- **Invariants to preserve:** the VPS tab opens no connection to Binance; the refresh stays `ROUTINE` priority under its ceiling; nothing here touches an order, a position or a key.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | The tab opens nothing at Binance | both guards stay green with the view open | PRB-3 |
| CR-2 | The view's order is the worker's order | one ordering function, a test that the first listed job is the next job taken | PRB-3 |
| CR-3 | No new load on the exchange | the view and the file add zero requests; D2 reorders and adds none | PRB-2, PRB-3 |
| CR-4 | A new bot's Connect completes sooner | time from the accepted ask to the rules, planner and an account all published, measured on the real host before and after (D5's lines); the first host numbers are +49 s rules, +129 s planner | PRB-2 |
| CR-5 | A bounded file | at most 50 jobs and 100 bots whatever the bot count | PRB-3 |

## 3. Acceptance criteria
- [x] 1. The root cause is stated from code with file, symbol and commit, with what is proven, inferred and unverified separated (record §1).
- [x] 2. The FIX or DEV verdict is given and each defect is filed (BUG-282 for the race; the ordering is DEV).
- [x] 3. The queue view's options are in one trade-off table with a recommendation, the file shape, the layout, the reused controls and the tests (record §3).
- [x] 4. Execution tasks exist in Draft and the learning page is written.
- [ ] 5. The owner answers the record's §4 (O1 to O3); then 047L to 047N get their Definition of Ready.

## 3a. Reuse
Checked `.claude/rules/capabilities.md`: `HeadlineStrip`, `StateBadge`, `SpecTable`, `RowTableModel`, `NoticeBar`, `empty_page`, `paint_label_tone` and `UiThreadRelay` are listed for the view (047M §3a); on the host side `DocumentPublisher`, `HostFactsPublishing` and `HostFactsHeader` carry the file (047L). No new capability is proposed by this design task.

## 4. Approach

### 4.1 Selected solution
- **Solution:** option B of the record (a file of its own); D1 as a fix on its own; D2 after D3 has measured.
- **Rationale:** it mirrors four files the epic already ships (P5), adds no verb to the forced-command surface and keeps the bridge read-only (P7: the seam is the document, a second view is another reader).
- **Authority:** the owner, 2026-12-20: *"làm theo đề xuất của bạn đi"*, the recommendations of the record's O1, O2, O3 and O5 (the record's header says what that does not decide).

### 4.2 Plan
| Step | Target | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | the code, at `a7496d6f` | read the two mechanisms | M1 and M2 established, proof limits named |
| 2 | `Tasks/bug_report/incomplete/BUG-282_*` | file the defect | an Open report |
| 3 | the decision record | options, file shape, layout, tests | the owner can choose |
| 4 | 047L, 047M, 047N | Draft contracts | Execution waits on the answer |
| 5 | `Docs/LEARNING/009_*` | teach the concept | a durable page |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** the owner's answer changes a decision; an Execution task would need a setting or a dependency (ONBOARDING §7).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| The decision record, BUG-282, 047K to 047N, `Docs/LEARNING/009_*`, the epic README, TRACKING and `Tasks/epics/README.md` rows | documentation only |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 to 4 | `python3 scripts/check_skill_prompt_references.py` | document guards | exit 0 | the PR's `ci-local.ps1 -Full` job log | Not done |
| 1 to 4 | `pytest tests/unit/test_task_board_is_consistent.py tests/unit/architecture/test_claude_tree_is_wired.py -q` | document guards | pass | the PR's job log | Not done |
| 5 | the owner's answer in chat | manual | O1 to O3 answered | Not done | Not done |

- **Review:** none for a documentation-only PR unless the owner asks (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/LEARNING/README.md` (a row) and `Docs/LEARNING/009_*`. No `Docs/MODULES/` change: no source changes here; 047L names `Docs/MODULES/operations/`'s design file when built.

## Resume
Waiting on the owner's answer. Measured evidence still wanted (O4): the host's refusal audit lines and `host-reads.json`'s `read_at` fields for `uc6bf3`.
