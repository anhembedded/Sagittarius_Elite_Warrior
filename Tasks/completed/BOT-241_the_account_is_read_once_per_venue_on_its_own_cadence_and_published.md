# BOT-241 — The account is read once per venue on its own cadence and published

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** High — a new read kind spends a venue's weight beside the bots' orders, and the file, the port and the tab's line change together.
**Readiness:** Ready — the seven Definition-of-Ready gates are filled below; the owner accepted the decision (D1 to D4) and saw this plan (pull request #780).
**Board:** Every venue with a stored bot, a bot at rest included, has its account read once on its own cadence (Futures 120 s, Spot 60 s, floors 15 s and 30 s) and published as `accounts`; the Connect line takes its balance from it, so a draft follows the exchange (E4 of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19: *"duyệt hết làm đi"* ([decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md), D1 to D4, child E4); the trigger is the line "Spot Mainnet: Connected · 140.33 USDT available" that stayed through a balance change.
**Risk:** 🟡 — a new routine read on the venue's weight, inside D4's ceiling (`BUG-216`, `BUG-247`); an added field in a wire file older hosts do not write.
**Complexity:** L — one read kind, one port method, one record, one file field, one tab function, a setting, two docs and a runbook row; each is small, the number of places is the size.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `BOT-240` (merged): its test pins the weight this task must not raise.

---

## 1. Context and problem

### 1.1 Context
A draft's account line is built by `remote_connection.py` → `connection_of` from one **bot's** `ExchangeFacts` (`_account_of`), and a bot at rest is never scheduled (`RefreshTarget.exposure`), so the figure is as old as the last read somebody asked for. The decision record settled that the account is the venue's: read once per account source, bots at rest included. The static read is already a **venue job** with its own due time (`ReadKind.STATIC`, `_static_due`, `IBotReadRefresh.refresh_static`): this task adds the account as its twin, which is the precedent that answers CR-4.

### 1.2 Problems (PRB-n)
| ID | Problem | Cause |
| :--- | :--- | :--- |
| PRB-1 | A bot at rest never has its account refreshed on the schedule | the unit is the bot and only exposed bots are scheduled |
| PRB-5 | The tab reads an account out of a bot's facts, not the venue's | `_account_of(bot_id, held)` |
| PRB-6 | The figure carries no age the person can see | closed by `BOT-239`; this task keeps `read_at` truthful |

(PRB-2, the per-bot cost of the account part, is `E7`.)

### 1.3 Required inputs
| Input | Section or symbol | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/operations/application/vps_facts_refresher.py` | `_candidate`, `_do`, `_settle`, `_static_due` | Authoritative (the static twin) | `ba17ff6` |
| `src/modules/operations/application/vps_refresh_costs.py` | `ReadKind`, `PLANNING_WEIGHT`, `UNMEASURED_KINDS` | Authoritative | `ba17ff6` |
| `src/modules/operations/application/vps_refresh_work.py` | `STATIC_EVERY_S`, `Job`, `State` | Authoritative | `ba17ff6` |
| `src/modules/bots/contracts/i_bot_read_refresh.py` | `IBotReadRefresh.refresh_static` | Authoritative (the port gaining a method) | `ba17ff6` |
| `src/modules/bots/application/services/host_reads/exchange_bot_read_refresh.py` | `refresh_static`, `_read_facts` | Authoritative | `ba17ff6` |
| `src/modules/bots/contracts/exchange_reads.py` | `HostExchangeReads`, `SymbolRulesRead` | Authoritative (the record to add) | `ba17ff6` |
| `src/modules/bots/adapters/remote_host/remote_connection.py` | `connection_of`, `_account_of`, `_Account` | Authoritative | `ba17ff6` |
| `src/modules/trading/contracts/exchange_connection_status.py` | `ExchangeConnectionStatus` | Reference (what `check_connection` answers) | `ba17ff6` |
| `tests/integration/modules/bots/test_a_venues_reads_cost_what_the_account_costs_not_what_the_bots_number_on_the_fake_exchange.py` | `CEILING` | Authoritative (must not rise) | PR #779 |

### 1.4 Scope
- **In scope:** `ReadKind.ACCOUNT`; `IBotReadRefresh.refresh_account(venue)`; `AccountRead` and `HostExchangeReads.accounts` (default empty); `ILatestExchangeReads.record_account`; the refresher's due time per venue, from a setting per market; `connection_of` preferring the venue's account read and falling back to a bot's facts for an older host; the doc rows.
- **Out of scope:** the per-bot facts reuse (E7), the symbol part (E5), the command (E6), the ceiling's value (D4, the owner's), the Engine.
- **Invariants:** a routine read: waits at the 70 % line and never takes the exit reserve (`BOT-226`); a failed read leaves the last good record and its `read_at`; `EXIT_GUARD` reads are untouched and never served from this record; the tab opens no exchange connection (2026-10-27 D1); the file field is added with a default within the schema version.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement |
| :--- | :--- | :--- |
| CR-1 | One account read per venue per cadence whatever the bot count | the fake exchange's request count for 1 and 5 bots on one venue over a simulated stretch is equal |
| CR-2 | A bot at rest shows an account no older than the cadence plus one round | the draft's `read_at` in the published file, in a simulated-clock test |
| CR-3 | The weight stays in D4's 3 % | the simulated-venue ceiling test of `vps_feed` holds with the account job included |
| CR-7 | The exit guards read as before | `test_the_weight_reserve_keeps_the_exit_guards_reading_on_the_fake_exchange` unchanged and green |

## 3. Acceptance criteria
- [x] 1. A venue with a stored bot, at rest or not, has its account read on the cadence of its market (default 120 s Futures, 60 s Spot, settings `operations.vps_account_refresh_futures_s` and `…_spot_s`, never below 15 s and 30 s), and the result is in `host-reads.json` as `accounts`.
- [x] 2. The Connect line for a draft shows the balance of the venue's latest account read; a venue the host has not read yet answers from a bot's own facts, and the newer of the venue's account and a bot's own facts is shown. Host and desktop run one revision: the wire codec refuses a document with a field missing or extra (`wire_codec.py`), so no older host is answered for.
- [x] 3. A failed account read keeps the last record and says which part failed without the exchange's words.
- [x] 4. `CEILING` of the cost test does not rise; the new job's weight is charged to the ceiling and measured from the header.
- [x] 5. Runbook §14 gains a row that reads the line on a real host after a balance change; the design pages name the new job, the record and the setting.

## 3a. Reuse
`refresh_static` and `_static_due` are the template (a venue-scoped job); `RecordedVenueFacts` and `ILatestExchangeReads` are the record's home; `check_connection` is the read (`ports.account_snapshot`), the one the facts read already makes. No new mechanism; `BoundedAgeReading` is E7's.

## 4. Approach

### 4.1 Selected solution
**Solution:** a venue-scoped `ReadKind.ACCOUNT`, scheduled like `STATIC` with its own due time per venue, reading `check_connection` once and publishing an `AccountRead(venue, read_at, available, quote_asset, can_trade)`. **Rationale:** the account is the venue's (D1); the twin of the static job costs a branch, not a mechanism (P5). **Authority:** the owner's acceptance of D1 to D4.

### 4.2 Plan
| Step | Target | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `exchange_reads.py` | add `AccountRead` and `HostExchangeReads.accounts: tuple[AccountRead, ...] = ()` | a frozen record with a timezone-aware `read_at`; the wire round-trips (`WireRoots`) |
| 2 | `i_bot_read_refresh.py`, every implementer (`ExchangeBotReadRefresh`, `vps_feed_bindings.py`, the two test worlds: grep `src`, `scripts`, `tests`) | add abstract `refresh_account(venue) -> RefreshOutcome` | mypy over `src`+`scripts` green; no implementer left behind (`BUG-026`) |
| 3 | `ExchangeBotReadRefresh.refresh_account` | read `ports.account_snapshot.check_connection()` at ROUTINE; on success `record_account`; a failure is a word, never the exchange's text | the same refusal for a non-routine scope as `refresh_static` |
| 4 | `vps_refresh_costs.py` | `ReadKind.ACCOUNT` with a planning weight from the Futures figure 12 and the Spot figure E2 measured (26 plus a ticker a holding) | `ExpectedCosts` observes it like the others |
| 5 | `vps_facts_refresher.py`, `vps_refresh_work.py` | `_account_due[venue]`, `Job(ReadKind.ACCOUNT, venue)` from `_candidate` after the static job; cadence from the setting per market, floored by what the ceiling allows | the job is paced by `VenueBudget` like the static one |
| 6 | `app_config.json`, `vps_feed_settings.py` | the two settings with the defaults above | the setting is read, clamped, logged at boot as the others are |
| 7 | `remote_connection.py` → `connection_of` | prefer `reads.accounts` for the venue; fall back to `_account_of` | a draft's line follows the venue; an older host's file still renders |
| 8 | tests, docs | the tests of §6, runbook §14 row, `Docs/MODULES/bots` and `operations` pages | design in step |

### 4.3 Stop conditions and fallbacks
- **Stop:** a read of the account that cannot be charged to the ceiling (the header does not move for it) — report, do not guess a weight; a need to raise the ceiling (D4, the owner's); a need to change `EXIT_GUARD` behaviour.
- **Fallback:** where `check_connection` is not enough for the Spot equity tickers, publish the balance only (the line does not show equity).

## 5. Changes, per file
`exchange_reads.py`, `i_bot_read_refresh.py`, `exchange_bot_read_refresh.py`, `i_latest_exchange_reads.py` and `latest_exchange_reads.py`, `vps_refresh_costs.py`, `vps_facts_refresher.py`, `vps_refresh_work.py`, `vps_feed_settings.py`, `app_config.json`, `remote_connection.py`, the test worlds, `Docs/MODULES/bots/06-runtime.md` and `07-deployment.md`, `Docs/OPERATIONS/headless_runbook.md` §14.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `test_a_venue_with_only_a_draft_has_its_account_read_on_the_cadence`, `test_five_bots_on_one_venue_cost_one_account_read_a_cadence_as_one_bot_does`, `test_a_venue_with_no_bot_has_no_account_read`, `test_a_faster_cadence_reads_more_and_never_below_the_floor` | unit | the account of a venue with a draft is read each cadence, once for five bots, never for a venue with no bot, never faster than the floor | `tests/unit/modules/operations/vps_feed/`: 57 passed | Passed |
| 1 | `test_five_drafts_cost_one_account_request_and_the_read_is_held` (Futures, Spot) | integration | one account request for five drafts; `accounts` holds the venue with the outcome's `read_at` | `tests/integration/modules/bots/` | Passed |
| 2 | `test_a_draft_with_no_facts_of_its_own_is_connected_with_the_venues_balance` and its three siblings | unit over the bridge | the draft is connected with the venue's balance, `read_at` and flag; a venue not read yet is still "not read"; the newer of the venue's account and a bot's own facts wins; another venue's account is never used | with `_venue_account_of` bypassed the first test failed; restored, 3 passed | Passed |
| 2 | the wire round trip with `accounts` | unit | a document with the field decodes and re-encodes equal (a document without it is refused by design: one revision) | `tests/unit/support/wire`: green with `accounts` in `full_host_reads` | Passed |
| 3 | `test_a_failed_read_says_which_part_and_leaves_the_last_good_one` (Futures, Spot) | integration | `problem` is "the account was not read", holds none of the exchange's words, the last record stays | with a queued 500 on `/account` | Passed |
| 4 | `test_the_account_job_with_five_bots_keeps_every_minute_inside_the_ceiling`; E2's `CEILING` test | unit, integration | inside 72 plus one read; no ceiling raised | green; `CEILING` unchanged | Passed |
| 1 | `test_the_account_cadences_are_read_from_the_config_and_judged` | unit | each market takes its key, below the floor is raised with a note, not positive falls back to the default | 4 cases | Passed |
| 3 | `test_the_read_is_refused_inside_an_exit_guards_scope_and_sends_nothing` (Futures, Spot) | integration | outside ROUTINE the read sends no request | meter empty | Passed |
| 5 | `python3 scripts/check_skill_prompt_references.py`, the module-doc citation guard | doc guard | `OK`; 97 passed | the first citation read two files as one symbol and was fixed | Passed |

- **Review:** a reviewer session (a code PR touching the host's weight), by default.
- **Not verified:** a real host (runbook §14.6 row 19), the Spot account read's measured weight (the fake charges the documented weights), and the cost of the Futures position-mode read inside `check_connection`, which the simulation does not model.

## 7. Docs touched
`Docs/MODULES/bots/06-runtime.md` (the job beside the static read), `Docs/MODULES/bots/07-deployment.md` (the setting, the file field), `Docs/OPERATIONS/headless_runbook.md` §14 (a row), the decision record's §9.

## Implementation notes (written when done)
- **The default cadence is not D3's figure.** D3 says "at least 15 s on Futures and 30 s on Spot". Those are the floors (a setting below them is raised). The defaults are **120 s on Futures and 60 s on Spot**: a Futures `check_connection` also reads the position mode (30 weight, cached 60 s in `PositionModeMemory`), so a 30 s cadence costs about 44 of the 72 a minute, and the first simulation with the account job at 30 s stretched a lone bot's refresh gap from 140 s to 152 s. The record's D3 is read as a floor.
- **One revision.** The wire codec refuses a missing or an extra field, so a document with `accounts` is not readable by an older desktop nor an older document by this one: host and desktop are updated together (review round 1, S1; the first draft promised a fallback to an older host that cannot exist).
- **Not the per-bot saving yet.** The account is still read again inside every bot's facts read; E7 removes that. This task only makes the account the venue's, for bots at rest too.
- **The price and the fee on a draft's line** are still its planner's, read when the planner was last read; the line says when the *account* was read. A draft's planner on the schedule is E5.
- **A light read would help.** The balance and the key's flag need `futures_account` only (5), not the position mode; a port that returns just that would cut the Futures read from about 37 to 7. A follow-up for `trading`, not done here.
- **The pacing tests** run the account job at cost 0 (`SimulatedSource(account_cost=0)`), since they are about the bots' reads; the job's own tests give it a cost.
- `vps_facts_refresher.py` was at the 400-line ceiling, so the due times of the account job live in `VenueDues` (`vps_refresh_work.py`).
