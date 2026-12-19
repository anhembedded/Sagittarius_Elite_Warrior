# BOT-238 — A venue's account facts are read once and shared by the bots that need them (investigation and design)

**Status:** ✅ Done (2026-12-19)
**Task type:** Research
**Reasoning demand:** High — the read units of the host's refresh, the bots' own shared reads and the desktop's screens overlap, and each choice moves weight between the refresh and the bots' orders.
**Readiness:** Ready — the seven Definition-of-Ready gates are filled below; the choice among options is the task's output and goes to the owner as a Proposed decision record.
**Priority:** P2
**Board:** Settled which reads are really a venue's or a symbol's (measured on the Futures fake: facts +20 and planner +25 a bot, fills 0), and proposed that a venue's account be read once, bots at rest included, on a cadence inside the ceiling; the owner decides ([decision](epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md)).
**Source:** the owner, 2026-12-19, after the VPS tab's account line for a draft bot stayed at 140.33 USDT through a balance change and an app restart: *"đây là thông số của tài khoản mà liên quan gì tới bot. phải có 1 class lo vụ tài khoản chứ nhỉ? sao nó lại dính với bot, chổ này tui cân nhắc là red flag thiết kế"* and *"bạn phải đánh giá xem lỗi tương tự k"*, then *"viết lại 1 task đi, task đó sẽ điều tra lại các lỗi này, những gì bạn thấy, và có thể là sâu hơn, bảo task đó đưa ra giải pháp"* (the account figures have nothing to do with a bot, there should be a class for the account, find whether the same fault is elsewhere, write a task that investigates what you saw and deeper, and gives a solution).
**Risk:** 🟡 — documents only, but its recommendation touches how much of a venue's minute weight the host spends beside the bots' own orders (`BUG-216`, `BUG-247`).
**Complexity:** M — five read kinds, three readers of one account, one weight policy; the work is reading, counting and scoring.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `PRO-020` merged (pull request #775); reads [DECISION 2026-10-27](../epics/EPIC-047_vps_bots_tab/DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md) D4 (weight ceiling) and `BOT-184` (the bots' shared reads) as inputs.

---

## 1. Context and problem

### 1.1 Context
The VPS tab's Connect line for a draft bot, "Spot Mainnet: Connected · 140.33 USDT available · key can trade", did not follow a balance change made on the exchange, and did not change after the desktop was reopened (owner's screenshot, 2026-12-19). The cause found in the tree at `d5599c7`: the host's scheduled refresh reads only bots that are not at rest (`RefreshTarget.exposure`, "A bot at rest is read on demand only"), and the unit of the read is one bot's `ExchangeFacts`, which holds the account's balances, the symbol's open orders and the bot's own orders together. The line carries no age for the read, though `connection_of` has the host's `read_at`. The same shape, a read made per bot of something a venue or a symbol holds, looks present in more places (§1.2).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A bot at rest never has its account figures refreshed on the schedule | The refresh's unit is the bot, and only exposed bots are scheduled (`vps_facts_refresher.py` → `exposed`) |
| PRB-2 | N bots on one account read the same balances N times, 20 weight each per round | `ReadKind.FACTS` is per bot (`vps_refresh_costs.py` → `PLANNING_WEIGHT`); established |
| PRB-3 | The planner's inputs (fee, mid price, ATR, Bollinger) are read per bot though their arguments are a venue and a symbol | `_read_planner` dispatches `GetPlannerMarketQuery(venue, symbol)` per bot; whether the handler shares it is **not checked** |
| PRB-4 | A bot's fills are read per bot from the venue's order history | `_read_fills`; may be right, since fills belong to a bot; **not checked** |
| PRB-5 | One account is read by three mechanisms that do not share a result: the running bots' `VenuePositionReads` (shared per venue, bounded age, invalidated by orders), the host refresher's per-bot facts, the trading screen's `AccountTabs`; the Connect step adds a 30 s cache of its own (`FRESH_SECONDS`) | `BOT-184`'s mechanism (`bounded_age_reading.py`) was not reused by `EPIC-047H`; established for the first two, **to verify** for the rest |
| PRB-6 | A figure read at some time looks live: the line shows no age | `remote_connection.py` carries `read_at`; the Connect view does not show it (`domain-truth-rule.md`, truthful UI) |
| PRB-7 | What the weight service protects is not what the owner assumed | `ExchangeCallPolicy` keeps the sum under the exchange's limit (gate at 70 %, hard at 90 %) but all `ROUTINE` reads share one pool with placement, so an over-spending refresh closes the gate for the bots (`BUG-247`); D4's 3 % is the refresh's own budget, a policy figure |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/operations/application/vps_facts_refresher.py` | module docstring; `_sync` | Authoritative | `d5599c7` |
| `src/modules/operations/application/vps_refresh_costs.py` | `ReadKind`, `PLANNING_WEIGHT` | Authoritative | `d5599c7` |
| `src/modules/bots/application/services/host_reads/exchange_bot_read_refresh.py` | `_read_facts`, `_read_planner`, `_read_fills`, `targets` | Authoritative | `d5599c7` |
| `src/modules/bots/contracts/i_bot_read_refresh.py` | `RefreshTarget`, `RefreshScope` | Authoritative | `d5599c7` |
| `src/modules/bots/contracts/exchange_facts.py` | `ExchangeFacts` | Authoritative | `d5599c7` |
| `src/modules/bots/application/services/risk/bounded_age_reading.py`, `shared_position_reads.py` | the shared-reading mechanism | Reference (the precedent) | `d5599c7` |
| `src/modules/trading/contracts/i_venue_accounts.py`, `i_venue_account_reader.py`, `request_priority.py` | the venue-account readers and the priority classes | Reference | `d5599c7` |
| `src/modules/bots/adapters/remote_host/remote_connection.py` | `connection_of`, `_Account` | Authoritative | `d5599c7` |
| `src/modules/bots/ui/bots_screen/connect_step.py`, `connect_view.py` | `FRESH_SECONDS`, `connection_read` | Reference | `d5599c7` |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md` | D4 | Authoritative | owner's decision |
| `Tasks/proposal/PRO-020.md` | whole | Reference (folded into this task's options) | PR #775 |
| the host's log for 19:13:28–19:14:27 on 2026-12-19, if the owner supplies it | `[vps-feed]`, static and reads lines | Reference | owner's host |

### 1.4 Scope
- **In scope:** reading the inputs and the code they point at; counting, for each read kind, how many exchange calls N bots on one venue cause (from the code, and from a unit-test double that counts calls); scoring options; a decision record; a list of execution children with sizes.
- **Out of scope:** any change under `src/`, `tests/` or `scripts/`; changing the weight ceiling (the owner's decision, D4); the Engine.
- **Invariants to preserve:** `EXIT_GUARD` reads keep the reserve and are never shared with a stale answer (`BUG-247`, `bounded_age_reading.py`); a read that confirms something never comes from a shared reading; modules reach one another only through `contracts/`; the figure the screen shows says how old it is.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | A fact of a venue or a symbol is read at most once per window whatever the number of bots | calls counted for 1, 2 and 5 bots on one venue in a test double; ratio of 1:1:1 | PRB-2, PRB-3, PRB-5 |
| CR-2 | A bot at rest shows account figures no older than a stated bound | the bound, in seconds, written in the record | PRB-1 |
| CR-3 | The weight the refresh spends stays within D4's ceiling unless the owner changes it | planning weights summed per minute for the proposed cadence, against 72 (Futures) and 180 (Spot) | PRB-2, PRB-7 |
| CR-4 | No second mechanism where one exists | the option names the existing class it reuses, or says why none fits | PRB-5 |
| CR-5 | The person can ask for a read now | the option names the command and the wait it states | PRB-1 (PRO-020) |
| CR-6 | The screen says how old a figure is | the option says where `read_at` is shown | PRB-6 |
| CR-7 | An exit guard's read is as fresh as today | the option leaves `EXIT_GUARD` reads outside the shared reading | PRB-7 |

## 3. Acceptance criteria
- [x] 1. Each of PRB-2 to PRB-5 is marked confirmed, refuted or not decidable, with the symbol read and, where a count is claimed, the test double's count for 1, 2 and 5 bots; PRB-3 and PRB-4 are settled by reading the handlers and not by the argument list.
- [x] 2. At least three options are scored against CR-1 to CR-7: (A) the venue's reading shared through the bots' `BoundedAgeReading`, (B) one account service per venue refreshing on a fixed cadence (the owner's idea), (C) the on-demand command of `PRO-020` alone; each cell cites its evidence.
- [x] 3. A decision record, status Proposed, holds the recommendation, its Constitution check and the questions for the owner; the weight ceiling is named as the owner's.
- [x] 4. `PRO-020` says it is folded into this task's options, and the execution children are listed with an id, an outcome and a size.
- [x] 5. Documentation-only: no file under `src/`, `tests/` or `scripts/` changes.

## 3a. Reuse
None: no UI or application need, the task writes documents. It checks `capabilities.md` for the shared-read mechanism and finds none catalogued, which is itself a finding to carry into the record.

## 4. Approach

### 4.1 Selected solution
- **Solution:** a read-only investigation, then an options table scored against CR-1 to CR-7 and a Proposed decision record.
- **Rationale:** the owner asked for the investigation and a solution; the choice moves weight between the refresh and the bots' orders, so it is the owner's (`ONBOARDING.md` §7, a setting-level trade-off), and the task recommends without deciding.
- **Authority:** the owner's request above; the Research type.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `exchange_bot_read_refresh.py` → `_read_facts`, `_read_planner`, `_read_fills` | follow each call to the exchange; list the arguments and what could be shared | a table of read kind, arguments, true scope (bot, symbol, venue) |
| 2 | the handlers of `GetPlannerMarketQuery`, `GetBotFillsQuery`, `AccountTabs`' queries | read whether a result is cached or shared | PRB-3, PRB-4, PRB-5 settled |
| 3 | `tests/unit/modules/operations/vps_feed/` doubles | in a scratch test (not committed), count the exchange calls for 1, 2 and 5 bots on one venue | the three counts per read kind, recorded in this file |
| 4 | `bounded_age_reading.py`, `shared_position_reads.py` | state what must change for the host's facts to use it (a per-venue key, the priority class, invalidation) | the gap list for option A |
| 5 | the owner's host log, if supplied | name where the minute between "done" and the bar clearing went | PRB cause or "unknown" |
| 6 | a decision record in the epic folder | options, scores, recommendation, Constitution check, owner questions | acceptance 2 and 3 |
| 7 | `Tasks/proposal/PRO-020.md` | add the folding note; list the execution children | acceptance 4 |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** without the host log, record the minute as unknown and do not guess; without a way to count calls in a double, count them by reading the call sites and say so.
- **Stop conditions:** a finding that a shared reading would serve a stale answer to an exit guard (record it and stop that option); an option that needs a weight ceiling above D4's (the owner's decision, report it); a step that needs a change under `src/`.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| this file | the findings, counts and the result of each acceptance criterion |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_{date}_{slug}.md` | the Proposed decision record (new) |
| `Tasks/proposal/PRO-020.md` | the folding note |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | read the findings table against the symbols it cites | manual | each PRB has a verdict and a cited symbol or count | decision record §1.2 (counts for 1, 2, 5 bots), §1.3, §2 | Passed on the Futures fake; Spot not measured, said so in §1.5 and §6 |
| 2 | read the options table | manual | three options, seven criteria, no empty cell | decision record §3 (A, B, C and the composition D, CR-1 to CR-7) | Passed |
| 3 | `python3 scripts/check_skill_prompt_references.py` | doc guard | `OK` | `OK: 7 checks over 49 prompt document(s)`; `tests/unit/test_task_board_is_consistent.py` and the module-doc citation guard: 113 passed | Passed |
| 4 | read `PRO-020.md` and the list of children | manual | the note and the list are there | `PRO-020.md` "Folded into" line; decision record §7 lists E1 to E6 with sizes | Passed |
| 5 | `git diff --name-only origin/master-warrior...HEAD` | manual | only `*.md` paths | the diff of this branch is the decision record, this file and `PRO-020.md`; the scratch test was deleted before the commit | Passed |

- **Review:** none, documentation-only, unless the owner asks (`ONBOARDING.md` §7).

## 7. Docs touched
none, because the module design under `Docs/MODULES/` changes in the execution children, not in this investigation; the decision record is the task's output.

## Implementation notes (written when done)
- **Method.** The three read handlers and the readers beneath them were read whole at `ba17ff6`; the counts come from a scratch integration test (deleted, not committed) that booted the composed host over the Futures fake exchange, stored 1, 2 and 5 bots on one venue and one symbol and called `IBotReadRefresh.refresh` per scope, counting the fake's requests by path. The plan said a unit double; the existing integration world already charges Binance's weights, so it was used and the counts are in weight, not only in calls.
- **Result in one line.** Facts cost +20 a bot (12 the account's, 8 the symbol's), planner +25 a bot (20 of it the fee), fills 0 (already shared by `CachedHistoryReader`); PRB-4 is refuted.
- **Found beyond the task's list.** (1) The owner's "service every few seconds" already exists for the trading screen (`trading.position_refresh_interval_seconds` 5.0, per venue) and the host's facts do not use it; (2) the 2026-10-27 record's D4 refreshes only bots with exposure, so a draft's account being on demand was a written decision; (3) a 5 s cadence is over the 3 % ceiling on both markets; (4) `capabilities.md` lists no shared-read mechanism.
- **Not done, said so.** Spot weights are not measured (the fake charges Futures only); the 59 s of PRO-020 is unknown (no host log); whether the trading module's refresh services run on the headless host was not checked.
- **Deviations from the plan.** Step 3 used the integration world, not `tests/unit/modules/operations/vps_feed/` (that double has no per-path weights). Link fixed: the task named a 2026-10-27 record file that does not exist; the record is `DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md`.
