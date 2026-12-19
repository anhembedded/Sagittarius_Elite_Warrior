# ADR — A venue's account is read once and shared; a bot asks for its own part only

**Epic:** [EPIC-047](README.md)
**Date:** 2026-12-19
**Status:** Accepted
**Decided by:** the owner, 2026-12-19, in chat, answering the report that listed D1 to D4 and the log request: *"tui bỏ đi, duyệt hết làm đi"* (forget the log, approve all of it, do it). The weight ceiling (D4 of [the 2026-10-27 record](DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md)) is unchanged: the owner approved the record as written, which raises nothing.
**Produced by:** [BOT-238](../../completed/BOT-238_a_venues_account_facts_are_read_once_and_shared_by_the_bots_that_need_them.md); folds [PRO-020](../../proposal/PRO-020.md).

| Label | Meaning |
| :--- | :--- |
| ✅ Established | read in the tree at `ba17ff6`, or measured by the scratch test of §1.2 on that tree |
| 🧮 Computed | arithmetic over ✅ figures; not a measurement |
| 🔵 Proposed | an option awaiting the owner |
| ❓ Open | needs something this task did not have |

## 1. Context

### 1.1 The trigger
The VPS tab's line for a draft bot, "Spot Mainnet: Connected · 140.33 USDT available", did not follow a balance change and did not change after the desktop was reopened (owner, 2026-12-19). The owner called the design a red flag: the figures are the account's, so a class for the account should read them, once, and the bots should only register with it.

### 1.2 What was measured
A scratch integration test (not committed) booted the composed host over the Futures fake exchange, which charges each request the weight Binance documents (`tests/sanity/fake_exchange/request_weight.py`), stored N bots on **one venue and one symbol**, and called `IBotReadRefresh.refresh(bot, scope)` for each, counting the requests the fake received. A warm read is what a round costs; the first facts read also pays the position mode and the Multi-Assets mode (30 each).

| Scope | 1 bot | 2 bots | 5 bots | Per added bot | What repeats per bot (path × weight) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| FACTS | 81 (cold) | 101 | 161 | **+20** | `account` 5, `positionRisk` 5, `ping`+`time` 2, `symbolConfig` 5, `leverageBracket` 1, `openOrders` 1, `openAlgoOrders` 1 |
| PLANNER | 27 | 52 | 127 | **+25** | `commissionRate` 20, `bookTicker` 2, `openOrders` 1, `openAlgoOrders` 1, `premiumIndex` 1 |
| FILLS | 11 | 11 | 11 | **0** | one `allOrders` + one `allAlgoOrders` whatever N |

Read straight from the three rows: the position mode, the Multi-Assets mode, `exchangeInfo` and the fills are already read once per venue or symbol; the **account**, the **positions**, the **fee**, the **price** and the **open orders** are read again for every bot, though none of them is the bot's.

### 1.3 Why each read has the scope it has (read in the code)
| Read | Argument it really takes | Scope the refresh uses | Shared already by |
| :--- | :--- | :--- | :--- |
| `account` (balances, `can_trade`) | the API key | per bot (`ExchangeFactsReader.read` → `check_connection`) | nothing |
| `positionRisk` | the API key | per bot | nothing (the bots' risk watch shares its own at `EXIT_GUARD`, `VenuePositionReads`) |
| `symbolConfig`, `leverageBracket`, `openOrders`, `openAlgoOrders` | a symbol | per bot | nothing |
| `commissionRate` | a symbol (and the account's VIP tier) | per bot (`GetPlannerMarketQueryHandler` → `read_planner_numbers` → `exchange_terms_for`) | nothing; Spot answers it by reading `get_account` again (`SpotCommissionRateReader`) |
| `bookTicker`, `premiumIndex` | a symbol | per bot | nothing |
| `allOrders`, `allAlgoOrders` | a symbol and a start | per bot | `CachedHistoryReader`, `HISTORY_CACHE_TTL` = 15 s, keyed by `(symbol, since)` |
| position mode | the account | per venue | `PositionModeMemory`, 60 s |
| exchange info | the venue | per venue | the static read, 24 h |
| daily ATR and Bollinger | stored candles | not an exchange read | — |

The only part of `ExchangeFacts` that belongs to a bot is the split of the symbol's open orders by the bot's tag and `earlier_runs_inventory` (read from the cached history). Everything else is the venue's or the symbol's.

### 1.4 What already exists
- **The owner's "service every few seconds" exists, for the desktop's trading screen.** `Module.boot` of `trading` schedules, per enabled venue, a refresh every `trading.position_refresh_interval_seconds` (5.0 s): positions on Futures, `HoldingsRefreshService` on Spot, `AccountSummaryRefreshService` on both, each publishing an event. Each is a no-op while that venue's `TradingSessionState.enabled` is false. The host's facts refresher does not consume them. ❓ Whether they run on the headless host, and whether the switch is on there, was not checked: it needs the host's log.
- **The shared, bounded-age reading exists, in `bots`.** `BoundedAgeReading` (`BOT-184`): one read per venue, served while younger than `max_age`, dropped by `invalidate()` on an order or a fill, a failed read never kept, a read that confirms something never served from it. It lives under `bots/application/services/risk/` and reads at `EXIT_GUARD`.
- **Three more readers of one account:** the host's per-bot facts, `GetVenueConnectionQuery` → `IVenueAccountReader.read(symbol)` (the Connect step, with a 30 s cache of its own in `connect_step.py`, `FRESH_SECONDS`), and the trading screen's account tabs. `AccountSource` has exactly four members (`futures_testnet`, `spot_testnet`, `futures_mainnet`, `spot_mainnet`), the owner's "four kinds of account".
- `capabilities.md` lists no shared-read mechanism, so a developer building a new reader cannot find `BoundedAgeReading` there (a finding, not a defect of this record).

### 1.5 The weight arithmetic 🧮
D4's ceiling is 3 % of the venue's minute: 72 on Futures (2 400), 180 on Spot (6 000). One warm round (FACTS + PLANNER + FILLS), from §1.2's components:

| Bots | Today | Shared by venue and symbol | Shared, and the fee held 24 h | Minutes of ceiling, today → shared |
| :--- | :--- | :--- | :--- | :--- |
| 1 | 56 | 56 | 56 | 0.8 → 0.8 |
| 5 on one symbol | 236 | 56 | 36 | 3.3 → 0.8 |
| 5 on five symbols | 280 | 232 | 132 | 3.9 → 1.8 |

(Shared = account 12 once + per symbol 8 + planner 25 + fills 11; the fee held 24 h leaves 5 of the planner's 25.) With the default 120 s interval, today three bots already need more than one interval of ceiling, so the refresh is behind by design before it reaches five. A cadence of **5 s cannot sit inside the ceiling**: one Futures account read (account, positions, ping and time) weighs 12, so 5 s is 144 a minute against 72; 15 s is 48. On Spot, measured by E2 ([BOT-240](../../completed/BOT-240_the_fake_exchange_weighs_spot_and_a_test_pins_what_n_bots_cost.md), the fake charging Spot's documented weights): five bots on one symbol weigh 560 for facts (112 a bot: `ping`, `time`, `account` 20, two equity tickers, `openOrders` 6, and the earlier-runs history read, `allOrders` and `myTrades` twice each, 80 of the 112), 140 for the planner (28 a bot: `account` 20 for the fee, `bookTicker`, `openOrders`) and 0 for fills. Against Spot's 180 a minute the facts of **two** bots already take a full minute of the ceiling, and 5 s is 22 or more a read, above 260 a minute.

## 2. Problems, each with its verdict (BOT-238 PRB-n)
| ID | Verdict | Evidence |
| :--- | :--- | :--- |
| PRB-1 A bot at rest is never refreshed on the schedule | ✅ Confirmed | `RefreshTarget.exposure` false for DRAFT and STOPPED; `FactsRefresher` schedules `exposed` only |
| PRB-2 N bots on one account read the same balances N times | ✅ Confirmed, measured | FACTS +20 a bot, of which 12 are the account's and 8 the symbol's (§1.2) |
| PRB-3 The planner's inputs are read per bot | ✅ Confirmed, measured | PLANNER +25 a bot; `GetPlannerMarketQueryHandler` caches nothing; only `exchangeInfo` and `time` are read once |
| PRB-4 Fills are read per bot | ❌ Refuted for a shared symbol | FILLS 11 for 1, 2 and 5 bots: `CachedHistoryReader` (15 s, `(symbol, since)`). Two symbols are two reads, which is right |
| PRB-5 One account is read by several mechanisms that share nothing | ✅ Confirmed | the host's facts, the bots' `VenuePositionReads`, the Connect step's 30 s cache, the trading screen's 5 s services (§1.4). Not decided: whether the 5 s services run on the host |
| PRB-6 A figure read earlier looks live | ✅ Confirmed (PRO-020) | `connection_of` carries `read_at`; the line shows none |
| PRB-7 What the weight service protects is not what the owner assumed | ✅ Confirmed by reading | `ExchangeCallPolicy` keeps the sum under Binance's limit (gate 70 %, hard 90 %); it does not divide it among our own readers. D4's 3 % is the refresh's own budget, a policy figure the owner can change |

## 3. Options
| Option | In one line |
| :--- | :--- |
| **A** | Share the venue's and the symbol's reads through `BoundedAgeReading`; leave the schedule alone |
| **B** | One account service per `AccountSource` on a fixed cadence; every bot, at rest or not, reads from it (the owner's idea) |
| **C** | The "Refresh from host" command of PRO-020 only |
| **D** | B's service built on A's mechanism, plus C's command and the age on the line |

| Criterion | A | B | C | D |
| :--- | :--- | :--- | :--- | :--- |
| CR-1 a venue's or a symbol's fact read once per window, whatever N | ✅ 12 + 8 + … of §1.5, by key (venue; venue and symbol) | ✅ by construction for the account; the symbol part needs A's key | ❌ unchanged: +45 a bot | ✅ |
| CR-2 a bot at rest has figures no older than a stated bound | ❌ the age bound does nothing for a bot nobody schedules (PRB-1) | ✅ the cadence is the bound (15–30 s inside the ceiling, §1.5) | ❌ the bound is "when the person last asked" | ✅ |
| CR-3 weight inside D4 | ✅ 56 instead of 236 for five bots on one symbol | ⚠️ inside only at ≥ 15 s on Futures; the owner's 5 s needs the owner to raise D4 or give the service a budget of its own | ✅ spends nothing unasked; one ask costs a round | ✅ at 15–30 s; the cadence is a setting |
| CR-4 no second mechanism where one exists | ✅ reuses `BoundedAgeReading`, after lifting it out of `bots/…/risk/` | ⚠️ ✅ if it extends the trading module's per-venue refresh services (§1.4), ❌ if it is new | ✅ reuses `refresh-facts` | ✅ names both |
| CR-5 the person can ask now | ❌ | ❌ | ✅ | ✅ |
| CR-6 the screen says how old a figure is | ❌ | ✅ `read_at` is carried; shown by a child | ✅ if shown | ✅ |
| CR-7 an exit guard's read is as fresh as today | ✅ a separate ROUTINE instance; `VenuePositionReads` (EXIT_GUARD) is not touched | ✅ the exit guards do not use the service | ✅ | ✅ |

**Stop conditions of the task:** none fired. A shared reading would serve a stale answer to an exit guard only if the refresh's instance were the one the guards read; D keeps them two instances, and a test pins it (child E6).

## 4. Decisions
| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | The account's reads (balances, positions, ping and time) are scoped to the **account source**, the symbol's reads (symbol config, brackets, open orders, price, fee) to **venue and symbol**, and only the bot's own split and earlier runs to the bot | 🟢 Accepted | the owner, 2026-12-19 (quoted above) | `ReadKind.FACTS` splits into an account part, a symbol part and a bot part; the refresh's unit stops being the bot for two of the three |
| D2 | Option **D**: the account part is read by one service per `AccountSource` on a fixed cadence, through `BoundedAgeReading`, for every stored bot's venue **whether the bot is at rest or not**; the "Refresh from host" command asks it to read now; the line shows the read's age | 🟢 Accepted | the owner, 2026-12-19 (quoted above) | PRB-1, 2, 3, 5, 6 close; no change to the exit guards. **It changes a written decision**: the 2026-10-27 record's D4 refreshes "a bot with exposure" only, so a draft's account was on demand by that decision, not by accident |
| D3 | The cadence is **at least 15 s on Futures and 30 s on Spot** (inside D4's 3 %), a setting, not 5 s; read as a **floor**: the defaults E4 shipped are 120 s Futures and 60 s Spot, because a Futures account read also reads the position mode (30 weight a minute) | 🟢 Accepted | the owner, 2026-12-19 (quoted above) | The owner's 5 s needs the owner to raise D4's ceiling for the service, which this record does not do |
| D4 | The fee (`commissionRate`) is held **24 h** per account and symbol, as the static read is | 🟢 Accepted | the owner, 2026-12-19 (quoted above) | 20 of every 25 planner weight disappears; a fee-tier change shows within a day, or on the command |

## 5. Alternatives rejected
- **A alone:** shares the reads but leaves a draft unscheduled, so the owner's screenshot would repeat.
- **B with the owner's 5 s:** over the ceiling by §1.5; on Spot over twice.
- **C alone:** fixes the owner's button and nothing of PRB-2 or PRB-3: five bots still cost 236.
- **A new account class beside the trading module's refresh services:** a second mechanism (CR-4); the per-venue services exist and publish on the bus.

## 6. Risks and limits
- The Spot figures are the documented weights the fake charges, not a measurement of the real exchange (E2 gave the fake its Spot table).
- ❓ The 59 s between the host's "done" (19:13:28.718) and the bar clearing (19:14:27.878) on 2026-12-19 is **unknown**: no host log was supplied, and nothing in the code read here accounts for it.
- ❓ Whether the trading module's 5 s services run on the headless host, and with what `TradingSessionState.enabled`.
- A shared reading is bounded-age, not live: a balance changed on the exchange shows within the cadence, not at once; the command is the "now".
- The decision touches how much of a venue's minute the host spends beside the bots' orders (`BUG-216`, `BUG-247`): the child that changes the refresh is reviewed as real-money-adjacent code.

## 7. Execution children (accepted; each is filed as a task, with its own plan, when it is started)
| Ref | Outcome | Size | After |
| :--- | :--- | :--- | :--- |
| E1 | The Connect line shows the age of the account read (PRB-6); no behaviour change | S | — |
| E2 | The fake exchange charges Spot's weights; a test pins what five bots on one venue cost, per read scope, as a ceiling that only falls (the ratchet) — **done**, [BOT-240](../../completed/BOT-240_the_fake_exchange_weighs_spot_and_a_test_pins_what_n_bots_cost.md) | M | — |
| E3 | ~~`BoundedAgeReading` moves to a place `operations` and `trading` may import~~ **Dropped** (2026-12-19, author, planning E4): the host's facts and planner reads live in `bots` (`ExchangeBotReadRefresh`), where `BoundedAgeReading` already is; `operations` only schedules, through `IBotReadRefresh`. What remains of E3 is listing it in `capabilities.md`, done inside E7 | — | — |
| E4 | The account is read once per account source, **as a venue job like the static read** (`ReadKind.ACCOUNT`, venue-scoped, due on its own cadence), published as an `AccountRead` beside the planner reads, and the tab's Connect line takes its balance and key flag from it: a draft's line then follows the exchange (PRB-1, PRB-5, PRB-6) — [BOT-241](../../completed/BOT-241_the_account_is_read_once_per_venue_on_its_own_cadence_and_published.md) — **done** | L | E2 |
| E5 | The symbol part and the planner's inputs are read once per venue and symbol; the fee is held per D4 (PRB-3). **E5a done**, [BOT-243](../../completed/BOT-243_the_host_reads_a_symbols_planner_inputs_once_for_the_bots_that_trade_it.md): the planner's inputs once per (venue, symbol), 30 s. **E5b-1 done**, [BOT-244](../../completed/BOT-244_the_host_holds_a_symbols_terms_and_fee_for_a_day.md): a symbol's filters and fee held 24 h on the host's planner ports. **E5b-2 open**: the Spot earlier-runs history (80 of 86 a Spot bot; `ReadEarlierRunsCommandHandler` discards the remembered history on purpose, for Start) and the symbol part of the facts (8 a bot on Futures) | M | E2 |
| E6 | **Done**: the host brings the account read forward when asked ([BOT-245](../../completed/BOT-245_an_asked_refresh_brings_the_venues_account_read_forward.md)); Bots → **Sync from host** (named so because every letter of "Refresh from host" was another command's access key) asks it from the VPS tab ([BOT-246](../../completed/BOT-246_the_vps_tab_can_ask_the_host_to_read_now.md)); a test pins that the exit guard's reading and the refresh's are two instances (`BOT-242`'s wiring test) | M | E4 |
| E7 | **Done**, [BOT-242](../../completed/BOT-242_the_host_facts_share_a_venues_account_between_its_bots.md): the per-bot facts read takes the account part (ping, time, account, positions, equity tickers) from the shared reading E4 keeps, (PRB-2); listing `BoundedAgeReading` in `capabilities.md` is **deferred**: the catalogue scans `src/support`, `src/core` and `src/shell` only, so it needs a shared home first; lowers the Spot and Futures facts ceilings of E2's test | M | E4 |

## 8. Open questions
| # | Question | Blocks | Asked on |
| :-- | :--- | :--- | :--- |
| O1 | ~~Accept D1–D4?~~ Answered: accepted | — | 2026-12-19 |
| O2 | ~~Own budget for the service?~~ Answered by approval of the record as written: the 3 % ceiling stays; D3's cadence is inside it | — | 2026-12-19 |
| O3 | The host's log for 19:13:28–19:14:27 on 2026-12-19 | the 59 s cause | 2026-12-19: the owner withdrew it (*"bỏ đi"*); the 59 s stays unknown, and E4 starts by checking whether the trading refresh services run on the host |

## 9. Implementation evidence
| Decision | Delivery task | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1–D4 | Not assigned | Not started | Not yet verified; the counts of §1.2 are the baseline E2 pins |
