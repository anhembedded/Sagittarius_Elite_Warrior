# ADR — The host publishes its read queue in a file of its own and the VPS tab shows it; the new-bot refusal is a fix, the Connect wait is a development

**Epic:** [EPIC-047](README.md)
**Date:** 2026-12-20
**Status:** Proposed
**Decided by:** Pending — the owner. The owner asked: *"I need a UI that shows the buffer of this queue, and check the root cause, and see whether it needs a FIX or a DEV."* This record answers the three parts and stops at the owner's answer; nothing in `src/` is built before it.
**Supersedes / superseded by (optional):** none. It extends [the 2026-10-27 record](DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md) D1, D2 and D4 and keeps them unchanged.

| Label | Meaning |
| :--- | :--- |
| ✅ Established | confirmed on the real code tree at the commit §1 names; cited as `file:line` there (`commit-rule.md` §1, "Citing code") |
| 🔵 Proposed | an option awaiting a decision; not accepted |
| 🟢 User decision | decided by the user; quoted verbatim, then translated |
| ❓ Open | blocks the named phase until answered |

## 1. Context

**The incident (2026-12-20, local time, the owner's desktop log).** New bot `MAIN_NET_ETH` (id `uc6bf3`, Futures Mainnet) in the VPS tab:

| Time | What the log says |
| :--- | :--- |
| 14:48:29 | `[vps-command] add on new-bot: host says done` |
| 14:48:30, 14:48:33 | `refresh-facts on uc6bf3: host says refused` |
| 14:48:55 | `refresh-facts on uc6bf3: host says done` |
| ~14:51 | the banner turns Connected: "0.00 USDT available as margin · read 07:51:29 (UTC)" (14:51:29 local) |

About 2 min 34 s from the accepted ask to Connected, 2 min after the bot existed.

**The host's journal (added the same day; host `nathan-vps`, local time, the desktop's clock about 4 s ahead):**

| Host time | Line |
| :--- | :--- |
| 14:48:25.5 | `Created bot uc6bf3 … DRAFT`; `add on new-bot -> executed` |
| 14:48:26.5, 14:48:29.5 | `refresh-facts uc6bf3 -> refused` (no bot has that id on an enabled venue) |
| 14:48:51.5 | `refresh-facts uc6bf3 -> executed` (QUEUED) |
| 14:49:51.6 | executed again, 60 s later (the tab's tick) |
| 14:50:05.6, 14:50:09.6 | executed again (the tab asked twice more) |
| 14:56:57.9 | the only `[vps-refresh]` line: `50 reads for the tab spent 2255 weight since the last line` |

What it **proves**: (1) the refresher did not know the bot 4 s after it was stored; the lag is between 4 s and 26 s, not more precisely (no line says when the worker first listed it). (2) The tab was still asking, so the Connect step still read "the host has not read this bot yet", at 14:50:09, 78 s after QUEUED: the two-minute wait is real and not the tab's own delay. (3) The 60 s re-ask at 14:49:51 does **not** show that no read had been published: `ALREADY_FRESH` needs a facts read under 30 s old, and a read at ~14:48:52 would be 59 s old by then. (4) The round was still running at each re-ask, so `_asked.setdefault` kept one round: the repeated-round risk below did **not** happen here. What it does **not** prove: the 158 s to 14:51:29 is the time of the first read the owner *saw*; the banner shows the newer of the venue's account read and the bot's facts, and the account is read on its own 120 s cycle, so Connected may have come earlier than 14:51:29. The 2255-weight line has no time span: 2255 over 50 reads is 45 weight a read, but whether the budget was saturated needs the gap to the previous summary line (at 72 weight a minute, 2255 weight is at least 31 minutes of ceiling).

**What is established (read at `master-warrior` `a7496d6f`; not run on the host).** Two separate mechanisms, not one:

| # | Mechanism | Where | Proof |
| :--- | :--- | :--- | :--- |
| M1 | The ask is judged against `State.known`, which only the worker's `_sync` refreshes at the start of a step; `add` wakes nothing. A new bot is "unknown" until the worker's next step: at most `IDLE_S` = 5 s of sleep plus any read in flight | `vps_facts_refresher.py:127`, `:160-161`, `:153`; `vps_refresh_work.py:25`; `facts_refreshing.py:79-82`; `vps_feed_bindings.py:172` | the refusal: code. Its duration: inferred. Filed as [BUG-282](../../bug_report/incomplete/BUG-282_the_host_refuses_refresh_facts_for_a_bot_it_has_just_created_as_an_unknown_bot.md) |
| M2 | The Connect step shows Connected only when the host has published all three of the account, the planner's inputs and the symbol's rules. An asked round reads `FACTS, CANDLES, PLANNER, FILLS` in that order (`ASKED_ROUND`); the symbol rules are the *static* read, which `_candidate` takes only after every asked job is done. Between two reads of a venue the budget holds the whole venue for `cost / ceiling × 60 s` (`VenueBudget.pace`), so the round's order decides when Connect completes | `remote_connection.py:126-130` (needs all three); `vps_refresh_work.py:27`; `vps_facts_refresher.py:185-193` (asked first, static after); `vps_refresh_budget.py:86` (`pace`); `vps_refresh_costs.py:62-74` (planning weights) | the order and the pacing: code. The weights actually spent: **unmeasured** |

**M2 worked through with the planning figures** (Futures: ceiling 3 % of 2 400 = 72 weight a minute, one worker, one read at a time; from `PLANNING_WEIGHT`, the cold facts read of 81 in 047H A5 not counted):

| Step in the asked round | Weight | Venue held after it | Needed by Connect? | Reads start at (about) |
| :--- | :-: | :-: | :--- | :-: |
| FACTS | 20 | 17 s | yes (account) | 0 s |
| CANDLES (five syncs, unmeasured) | 50 | 42 s | **no** | 17 s |
| PLANNER | 25 | 21 s | yes | ~77 s (waits for CANDLES' 50 to leave the 60 s window: 20 + 50 + 25 > 72) |
| FILLS | 30 | 25 s | **no** | ~98 s |
| STATIC (symbol rules) | 5 | 4 s | yes | ~123 s |

Connected needs the last of these: about **2 min** from the first read, plus read durations, plus the file publication (`HOST_READS_POLL_SECONDS` = 5, the host-facts file every `FACTS_POLL_SECONDS` = 2) and the tab's own tick (`REFRESH_MS` = 60 000 in `connect_step.py`). The journal's bounds (still asking at +78 s, banner seen at +158 s) bracket it. This is arithmetic on planning figures and a fit to one observation, **not a measurement**. Two of the five steps (CANDLES, FILLS, 55 of the ~100 weight and ~67 s) are not needed by Connect.

**Three more things the code shows and the incident does not prove:**
1. Asked jobs go before static, account and scheduled reads (`_candidate`, `:186-188`), so each ask is a burst of four reads at the front of the queue, bounded only by the ceiling. Nothing tells the owner that is where the venue's weight went.
2. A bot still "not read" after its round ended (rules missing: `_ask_for_the_rules` brings static forward only when the last one is older than `ASKED_STATIC_MIN_S` = 300 s) is asked again by the tab every 60 s and queues a whole new round each time (`request` → `pending` → `_take_requests`). Inferred, unobserved.
3. The journal does not show the reads, as the owner's paste confirms (no per-read line for `uc6bf3`): `RefreshReport.read` writes a DEBUG line for a read that worked (`vps_refresh_report.py`), and `BUG-281`'s verification already noted the asked read leaves no INFO line. The host's own `state/host-reads.json` holds each read's `read_at`.

**The queue is invisible today.** `RefreshReport` is a log-once filter, not a state; the worker's `_asked`, `Slot.queue`, `_deferred`, `VenueBudget.held_until` and the `WeightLedger` exist only in the worker thread's memory.

**Constraints that bind any answer.** The VPS tab opens no connection to Binance and reaches no Binance client (2026-10-27 D1, D2; guards `test_the_vps_tab_opens_no_connection_to_the_exchange.py`, `test_the_vps_tab_reaches_no_binance_client.py`), so the queue must be a host-published file read through the bridge, as `host-facts.json`, `market-data.json`, `host-reads.json` and `venue-symbols.json` are (atomic, owner-only write, `HostFactsHeader` revision, `written_at`, `heartbeat_s`, pid; `DocumentPublisher`). The worker is the only thread that touches the refresher's lists (`vps_facts_refresher.py` docstring "Threads"), and a publisher must never wait on it (`HostFactsPublishing`). UI: QtWidgets only, stock controls, no style sheet (`ui-presentation-rule.md` §1, §3).

## 2. Decisions

| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | **FIX.** `request` stops judging an id against the worker's copy: when the id is not in `known` it asks `IBotReadRefresh.targets()` (a store read, never the exchange) before answering `UNKNOWN_BOT`, and `known` is brought up to date by the worker at the step that takes the request. Regression test red today. One bug, [BUG-282](../../bug_report/incomplete/BUG-282_the_host_refuses_refresh_facts_for_a_bot_it_has_just_created_as_an_unknown_bot.md), repaired under `fix-bug-rule.md` | 🔵 Proposed | Pending (the owner's go-ahead to fix) | A defect against `IFactsRefreshRequests` ("no stored bot has that id") and `EPIC-047J` CR-6. Costs one store read per unknown id; buys the verb's honesty for the CLI too |
| D2 | **DEV.** An asked round reads what the Connect step needs first, and the rest after: the symbol rules if the venue holds none for the bot's symbol, then FACTS, then PLANNER, then CANDLES and FILLS. A bot already queued is not queued again (one round at a time per bot, already so while the round runs; extend to "until Connected" only if D3's view shows the re-ask in §1 item 2). Calculated on the same figures: Connected about **40 s** after the ask instead of about **2 min** (to be measured) | 🔵 Proposed | Pending (owner) | New behaviour the design never promised (047H D4 promises a bounded weight and "at most one ask per 30 s", no time to Connected). It reorders the reads, spends no more weight, and touches no order or limit. Needs a host-side measurement before and after |
| D3 | **DEV.** The host publishes the refresher's queue as `state/refresh-queue.json` (option B below), built by the worker at the end of each step from the lists it already holds and handed to a `DocumentPublisher` under a lock, like `RecordedVenueFacts` | 🔵 Proposed | Pending (owner) | A fifth published file; the worker does a little more per step (a copy of a few small lists). No new wire verb, no tab-to-host traffic |
| D4 | **DEV.** The VPS tab gains a "Host reads" view (§3.2) over that file, and the Connect banner says in the host's words why the bot waits ("the host reads it after 2 reads, about 40 s") | 🔵 Proposed | Pending (owner) | Read-only; the tab asks for nothing new. Disabled with the reason while the link is down or the host publishes no queue (an older build) |
| D5 | **DEV, small, before the rest.** Two INFO lines, per operation and not per read (`logging-rule.md` §4, §6): `[vps-refresh-known] bot uc6bf3 is known to the refresher, N s after it was stored`, and one per asked round when it ends, `[vps-refresh-asked] <bot>: queued <time>; facts +<s> s (<w> weight measured), candles +<s> s, planner +<s> s (waited <s> s: <ceiling|hold|gate>), fills +<s> s, rules +<s> s; done` (the shape, not figures). The summary line also says how many seconds it covers | 🔵 Proposed | Pending (owner) | Turns M1's duration and M2's timings and weights from inferred to measured on the next new bot, at the cost of two lines per new bot. Delivered inside 047L as its first step, or alone |

D1 stands alone and can ship first. D3 and D4 are the owner's request. D2 is the owner's to choose after seeing D3's numbers; shipping D3 first would show the cost of the order on the real host without guessing.

## 3. Design (Part 2, for the owner's answer; no code)

### 3.1 Options, one trade-off table

| Option | What | Latency to the tab | Cost | Why not / why |
| :--- | :--- | :--- | :--- | :--- |
| A Journal only | the worker logs each decision at INFO; the owner reads `journalctl` | none live | a log line per read: `logging-rule.md` §6 "never INFO in a hot loop" is about per-tick; per-read is allowed but unreadable as a queue | no UI; the owner asked for one |
| **B A file of its own, `state/refresh-queue.json`** (recommended) | worker builds an immutable `RefreshQueueView` each step; a `DocumentPublisher` writes it on a short beat, only when it changed, with a heartbeat | ≤ 2–5 s (the poll of the beat) | one small atomic write when the queue changes; one more root in the wire codec | mirrors four proven files (P5); no new verb; tab opens nothing |
| C Fold the queue into `host-reads.json` | one more field of `HostExchangeReads` | the file's 5 s poll | the file is rewritten on every queue change, though the reads change rarely; every reader of the file re-decodes the queue | mixes a fast-moving fact with slow ones; `host-reads.json` revision churn |
| D A new bridge verb `queue-status` | the tab asks, the host answers from the worker's memory | on demand | a new verb in the forced-command surface, a thread-safe read of the worker's lists from the bridge process (a second process: not possible without a file anyway) | the bridge is a separate process; it can only read files. D reduces to B |
| E Only a sentence in the banner (no view) | the host's refusal or ack carries "queued, 3rd, about 40 s" | per ask | cheap; no new file for the sentence if it rides the reply | answers the incident, not "show me the buffer"; kept as D4's second half |

**Recommendation: B, with E's sentence as the banner's use of B.** One mechanism serves both the view and the sentence, and the file is what the owner can `cat` on the host when no desktop is connected.

### 3.2 The file

`/var/lib/sew/state/refresh-queue.json`, owner-only, atomic, same `HostFactsHeader` as its siblings (`revision` above the clock's seconds at start, `written_at`, `heartbeat_s` 30, `pid`). Poll 2 s, written when the payload changed or at the heartbeat (`DocumentPublisher.tick`). Times are **wall-clock UTC** (the worker's monotonic seconds are converted with `wall() - (clock() - t)` when the view is built; a monotonic number is meaningless to the reader). The payload is a closed, typed contract (`operations/contracts/refresh_queue_document.py`, frozen dataclasses, no free dict; added to `operations_wire_roots`, contract test per root):

```text
RefreshQueueDocument
  header                       HostFactsHeader
  queue: RefreshQueueView
    settings                   refresh_interval_s, ceiling_pct, fills_every_rounds, refresh_enabled
    venues[]                   per venue (TradingVenue value):
      ceiling_weight           int      the venue's ceiling in weight a minute (ceiling_pct of its limit)
      spent_weight             int      charged in the last 60 s (WeightLedger.spent)
      held_until               datetime | null   VenueBudget.held_until, wall time
      held_because             hold | gate | ceiling | too_dear | unmeasured | null   (the verdict's own word)
      expected_cost            {kind: weight}   ExpectedCosts.expected per ReadKind
      static_due, account_due  datetime         the venue's next static / account read
    jobs[]                     ordered as _candidate would take them now, at most 50, then "n more":
      position                 int
      kind                     facts | candles | planner | fills | static | account
      bot_id                   str | ""         "" for a venue's read
      venue                    str
      origin                   asked | scheduled
      ready_at                 datetime | null  when it may go (deferred release or the venue's hold)
      waits_because            words (a fixed phrase per cause, never an exchange's text)
    bots[]                     per stored bot of an enabled venue (at most 100):
      bot_id, venue, symbol, exposed (bool)
      round_remaining[]        the kinds still to read of its running round
      last_read{kind: datetime|null}   facts, planner, fills, candles
      next_round_at            datetime | null  Slot.due_s
```

*Why the order is computed once.* `_candidate` and the view must give the same order or the view lies (P3, a copy drifts). The task extracts `_candidate`'s ordering into one pure function, `ordered_jobs(state, now)`, that both the worker (take `[0]`) and the view (take all) call; the view is a property of the same function, not a second opinion. A test proves the view's first job is the job the next step takes.

*Bounded.* At most 50 jobs and 100 bots are written, with a count of the rest, so the file stays a few kilobytes at any bot count; `held_because` and `waits_because` come from fixed phrases (`logging-rule.md`: never an exchange's words, which may carry what a key or URL carried).

### 3.3 The view

A stock QtWidgets panel in the VPS tab, **Host reads**, reached from the host line's "Reads…" action and View → Host reads (a command is one `QAction`, `ui-presentation-rule.md` §6), non-modal, remembered geometry (§2). It is the Bots screen's own class family only where one exists; nothing is hand-drawn.

```text
┌ Host reads ─────────────────────────────────────────── read 14:52:03 UTC · 2 s old ┐
│ Futures Mainnet  ceiling 61 / 72 weight a minute   ▮▮▮▮▮▮▮▮▯  held 12 s: ceiling   │  HeadlineStrip + StateBadge
│ Spot Mainnet     ceiling  4 / 180                  ▯▯▯▯▯▯▯▯▯  free                  │
├──────────────────────────────────────────────────────────────────────────────────┤
│ #  Bot          Read      Origin     Ready      Why it waits                       │  SpecTable (RowTableModel)
│ 1  MAIN_NET_ETH facts     asked      now        next                              │
│ 2  MAIN_NET_ETH planner   asked      14:52:15   the venue is held 12 s (ceiling)  │
│ 3  MAIN_NET_ETH candles   asked      14:52:36   after planner                      │
│ 4  MAIN_NET_ETH fills     asked      14:52:36   after candles                      │
│ 5  Futures Mainnet static scheduled  14:55:00   next in 3 min                      │
├ Bots ──────────────────────────────────────────────────────────────────────────────┤
│ Bot          Exposure  Facts read  Planner read  Fills read  Next round              │  SpecTable
└──────────────────────────────────────────────────────────────────────────────────┘
```

- **Controls reused** (`capabilities.md`, task §3a): `HeadlineStrip` for the venues' budget row, `StateBadge` for held/free, `SpecTable` + `RowTableModel` for both tables, `NoticeBar` for "the host publishes no queue (older build)" and "last read N s ago, the host may be stopped", `empty_page` for an empty queue ("The host has nothing to read right now"), `paint_label_tone` for the budget's tone (warning at 80 %, never a hex), `UiThreadRelay` if a read leaves the UI thread. The weight bar is the headline's own figure plus a word, never colour alone.
- **Truthful:** every label describes the published fact; a time shows in the display time zone beside its UTC, the data's age is always shown (`domain-truth-rule.md` "Truthful UI"); a missing field is "not published by the host", never an empty value.
- **Read-only.** There is no "read now" button here; the tab's one ask stays the Connect step's (`BUG-281`).
- **Where the data comes from:** `HostWorld.refresh_queue` (a new field with a default `None`, `pitfalls/source.md` 1) filled by the bridge like `venue_symbols`; the screen reaches it through the doors only (`architecture-rule.md` §3.1: a query through `ICommandDispatcher`; no port import).

### 3.4 Tests (the first ones, written red before the code)

| What | Test (new) | Tier |
| :--- | :--- | :--- |
| D1: an ask right after `add`, no step in between, is queued | `tests/unit/modules/operations/vps_feed/test_a_new_bot_is_asked_for_before_the_worker_steps.py` | unit |
| The view's first job is the job the next step takes; the order is one function | `…/test_the_queue_view_is_the_order_the_worker_takes.py` | unit |
| The view is bounded (50 jobs, 100 bots) and carries no exchange words | `…/test_the_queue_view_is_bounded_and_fixed_words.py` | unit |
| The file: atomic, owner-only, revision above the clock, unchanged → no rewrite until the heartbeat | `tests/unit/modules/operations/test_refresh_queue_document.py` (mirrors the host-reads one) | unit |
| The roots cross the wire and back equal | the wire roots' contract test (`src/support/wire`) | unit |
| The tab opens no connection to the exchange with the view open | the two existing guards stay green; a new case opens the view over a fake host and records zero exchange calls | unit |
| The panel at 1024×700, 1366×768, 1920×1080 | `test_workbench_conformance.py` (existing) | unit |
| A composed host with a recording exchange: the queue file and the real order of reads agree (the new bot's Connect completes in the D2 order) | `tests/integration/…/test_the_queue_file_matches_the_reads.py` | integration |
| On the owner's host: ask for a new bot, watch the file, record the time to Connected before and after D2 | runbook §14 row (owner) | manual |

## 4. Open questions

| # | Question | Blocks | Asked on |
| :-- | :--- | :--- | :--- |
| O1 | Fix BUG-282 now, alone and first (D1)? Recommended: yes — a real defect, small, independent | D1 | 2026-12-20 |
| O2 | Build the queue file and the Host reads view (D3, D4) as recommended (option B)? | D3, D4 | 2026-12-20 |
| O3 | Change the asked round's order (D2), after D3 has shown the real numbers, or now on the calculated ones? Recommended: after, so the change is measured, not assumed | D2 | 2026-12-20 |
| O4 | The journal is read (above). Still wanted, to turn M2 from inferred to measured: the `read_at` of the bot's facts, planner and fills and of the symbol's rules in `/var/lib/sew/state/host-reads.json` (no balances needed), and the timestamps of the two `[vps-refresh-summary]` lines before 14:56:57 (the budget's saturation) | proof only, not the decision | 2026-12-20 |
| O5 | Add the two log lines of D5 first (recommended: yes, so the next new bot settles what this journal cannot) | D5 | 2026-12-20 |

## 5. Alternatives considered
- **Tab-side retry of a refused ask (instead of D1).** Hides M1 for the tab only; the CLI verb and any future caller keep the wrong refusal. A symptom patch (P6).
- **A faster worker (shorter `IDLE_S`) or a wake on `add`.** `IDLE_S` = 5 s is the worker's idle tick; a wake narrows M1 but does not remove it (a read in flight still delays the step), and does nothing for M2. Allowed as an addition to D1, never instead of it.
- **Raise the ceiling or lower the pacing to make Connect faster.** Spends the venue's weight to hide an ordering; the ceiling is 047H's safety rule and stays (D4 of 2026-10-27).
- **Drop CANDLES and FILLS from the asked round.** The Bots tab shows the chart and fills for the selected bot; they are what "everything the tab shows for one bot" meant (`ASKED_ROUND`'s comment). D2 keeps them, later.
- **The tab reads Binance's own used-weight header to show the budget.** Forbidden (D1/D2 of 2026-10-27).

## 6. Implementation evidence

| Decision | Delivery task | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1 | [BUG-282](../../bug_report/incomplete/BUG-282_the_host_refuses_refresh_facts_for_a_bot_it_has_just_created_as_an_unknown_bot.md) | Not started | Not yet verified |
| D2 | [EPIC-047N](incomplete/EPIC-047N_an_asked_round_reads_what_the_connect_step_needs_first.md) | Not started (Draft) | Not yet verified |
| D3 | [EPIC-047L](incomplete/EPIC-047L_the_host_publishes_its_refresh_queue.md) | Not started (Draft) | Not yet verified |
| D5 | [EPIC-047L](incomplete/EPIC-047L_the_host_publishes_its_refresh_queue.md) step 0 | Not started (Draft) | Not yet verified |
| D4 | [EPIC-047M](incomplete/EPIC-047M_the_vps_tab_shows_the_hosts_refresh_queue.md) | Not started (Draft) | Not yet verified |
| Design | [EPIC-047K](incomplete/EPIC-047K_design_the_vps_tab_shows_the_hosts_refresh_queue.md) | Done as far as the owner's answer; waits on it | this record |
