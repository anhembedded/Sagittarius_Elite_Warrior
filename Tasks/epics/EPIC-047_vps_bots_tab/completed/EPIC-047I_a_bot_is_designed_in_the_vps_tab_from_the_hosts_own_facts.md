# EPIC-047I — The design that lets the VPS Bots tab create a bot from the host's own facts is written, compared and put to the owner

**Status:** ✅ Done (2026-12-19) — designed, reviewed (PR #770, round 2 PASS), the owner chose OPT-A2 (*"Chọn A2, trễ 24h"*) and [EPIC-047J](../incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) is `Ready`
**Task type:** Design
**Reasoning demand:** High — the symbol list must reach the tab without a Binance connection from the desktop, under the host's REST weight ceiling, without a free-text symbol field; three constraints that pull against each other
**Readiness:** Ready — inputs localised at `ec5a74a8`, the options framed below; the choice between them was this task's work, and it ended at the owner's answer
**Source:** the owner, 2026-12-19, after the tab first connected to a real host: *"tui muốn VSP là serve á, còn UI là client, vậy khi kết nối được rùi thì UI phải làm được mấy việc đó chứ nhỉ?"* ("I want the VPS to be the server and the UI the client, so once connected the UI should be able to do those things, no?"); rewritten as an executable contract on the owner's request of the same day
**Risk:** 🟢 — documents only; no code, setting or order changes
**Complexity:** M — about fifteen files to read, one design section, one decision record, one downstream contract
**Epic:** [EPIC-047](../README.md)
**Depends on:** [EPIC-047E](../completed/EPIC-047E_the_vps_bots_tab.md) and [EPIC-047H](../incomplete/EPIC-047H_the_host_serves_market_data_and_refreshed_facts_to_the_bridge.md) (merged). Advised, not decided by the owner (decision O1): the owner runs row 11 of [`headless_runbook.md`](../../../../Docs/OPERATIONS/headless_runbook.md) §14.6 first.

---

## 1. Context and problem

### 1.1 Context
In the VPS Bots tab `New bot…` is off with `NO_NEW_BOT_HERE` ("Create a bot in the Bots tab and send it with Add to VPS: this tab reads no symbol list from the exchange"), set by `vps_arrangement`. The owner wants the tab to create a bot itself. Read at `ec5a74a8`, the write path already exists: the tab's dispatcher translates `CreateBotCommand` into the host's `add` and `EditBotCommand` into `edit`, and carries delete and move. What it refuses on purpose: a rename (`NOT_CARRIED_RENAME`) and a start that carries edits (`NOT_CARRIED_START_EDITS`, so Save and start). What has no source on the host side: **the venue's symbol list** for `NewBotDialog`, which today comes from `ISymbolCatalog` on the desktop's own container, a Binance read the tab may not make. The host publishes per-bot market data (`MarketDataDocument.symbols` holds the bots' symbols, not the venue's list), venue choices and per-bot exchange facts.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | New bot in the VPS tab has no list of the venue's tradeable symbols to offer | The dialog's list is the desktop's `ISymbolCatalog`; the host publishes no venue-wide list; the rule of 2026-10-27 D1 forbids the desktop to read Binance in this tab |
| PRB-2 | It is not known which of the editor's helpers (`Suggest from ATR`, `Suggest from Bollinger`, `Fit levels`, the Plan rows' checks) work over the host's published facts | Nobody has traced each helper's reads for the VPS tab |
| PRB-3 | Save and start and a rename are refused in the tab | Deliberate limits of `remote_requests.py` (one command, one audit line, the host's own gate); whether version one lifts them is undecided |
| PRB-4 | A symbol the owner types by hand would bypass the picker | `BUG-155`: a free-text symbol field beside `SymbolPickerOverlay` is a reuse defect (review A7) |
| PRB-5 | A bot made in the tab, like one added with Add to VPS, stays at "Not connected: exchange unreachable" and its Plan stays locked | [`BUG-281`](../../../bug_report/completed/BUG-281_a_new_draft_in_the_vps_tab_reads_exchange_unreachable_and_the_tab_cannot_ask_the_host_to_read_it.md): the host reads a DRAFT's facts only when asked, and the tab sends no `refresh-facts`; the words name the network, not the missing publication |

### 1.3 Required inputs
All at commit `ec5a74a8` unless stated.
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md` | D1–D3, O1–O3 | Authoritative | 2026-12-19 |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md` | §2 D1, D2, D4, D6, D7; §6 | Authoritative | 2026-10-27 |
| `Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md` | §3, §5, §6 | Authoritative | Current |
| `src/modules/bots/ui/bots_screen/vps_backend.py` | `NO_NEW_BOT_HERE`, `vps_dependencies`, `vps_arrangement` | Authoritative | `ec5a74a8` |
| `src/modules/bots/adapters/remote_host/remote_requests.py` | `request_of`, `_on_bot`, `_edit`, `_add` | Authoritative | `ec5a74a8` |
| `src/modules/bots/adapters/remote_host/remote_queries.py` | `RemoteQueries.answer` (the queries served) | Authoritative | `ec5a74a8` |
| `src/modules/bots/ui/bots_screen/new_bot_dialog.py` | `NewBotDialog` | Authoritative | `ec5a74a8` |
| `src/modules/bots/ui/bots_screen/new_bot_symbols.py` | module docstring, `NewBotSymbols`, `new_bot_symbols` | Authoritative | `ec5a74a8` |
| `src/modules/bots/ui/bots_screen/bot_venues.py` | `BotVenues.new_bot` | Reference | `ec5a74a8` |
| `src/modules/market_data/contracts/i_symbol_catalog.py` | `ISymbolCatalog` | Authoritative | `ec5a74a8` |
| `src/modules/operations/contracts/market_data_document.py` | `SymbolMarket`, `MarketDataDocument` | Authoritative | `ec5a74a8` |
| `src/modules/operations/application/host_command_codec.py` | module docstring (the `add` entry) | Reference | `ec5a74a8` |
| `src/modules/bots/contracts/i_vps_tab.py` | `IVpsTab` | Authoritative | `ec5a74a8` |
| `tests/unit/shell/vps_link/test_the_vps_tab_opens_no_connection_to_the_exchange.py`, `tests/unit/architecture/test_the_vps_tab_reaches_no_binance_client.py` | the whole files | Authoritative | `ec5a74a8` |
| `.claude/rules/capabilities.md` | the `SymbolPickerOverlay` row | Authoritative | Current |
| `Docs/MODULES/bots/` | the file that draws the VPS tab and Add to VPS (`05-building-blocks.md` "Built: Add to VPS…", `06-runtime.md` "Add to VPS…") | Reference | Current |

### 1.4 Scope
- **In scope:** a design section in this file (§4.1 filled with the options compared and a recommendation); a decision record `DECISION_<date>_the_vps_tab_lists_the_hosts_symbols.md` in the epic folder, Proposed until the owner answers; the contract of [EPIC-047J](../incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) brought to `Ready` once the owner answers.
- **Out of scope:** any change under `src/`, `tests/`, `scripts/`; the Backtest workbench in the tab (decision O3 of 2026-12-19); editing keys, alert channels or the loss cap remotely (epic README §5).
- **Invariants to preserve:** the VPS tab opens no connection to Binance, signed or public (2026-10-27 D1; held by the two tests above, baseline 0); the bridge calls no exchange and loads no key, new data reaches it as files the host writes (D2); the host's REST reads stay under the weight ceiling of D4 (3 % of the venue's minute weight by default) and never use the exit reserve; one `QAction` per command and the symbol is chosen in `SymbolPickerOverlay`, never typed (`BUG-155`); a mainnet start still asks for the venue's name and the host judges it; no threshold on orders, positions or money is set here.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | No Binance connection from the desktop in the tab | The two tests above stay green, unchanged | PRB-1 |
| CR-2 | Host REST weight added | Within the D4 ceiling; stated in weight per minute against the venue's limit | PRB-1 |
| CR-3 | Freshness of the list | A symbol listed or delisted reaches the picker within a stated bound (hours, not days) | PRB-1 |
| CR-4 | Reuse | The Bots tab's `NewBotDialog` and `SymbolPickerOverlay` reused; no second dialog | PRB-1, PRB-4 |
| CR-5 | Size of the change | Files touched per option, counted | PRB-1, PRB-2, PRB-3 |
| CR-6 | A new bot's Connect step completes from the tab | The tab asks the host for the read (the `refresh-facts` verb) and shows the host's answer; the words for "the host has not published this yet" are not a network failure | PRB-5 |

## 3. Acceptance criteria
- [x] 1. §4.1 holds at least the three options below, each scored against CR-1 to CR-5 with the evidence (`path` → `symbol` at a named commit), and one recommendation. — Done: four options (A split in A1/A2) in §4.1 at `b87f2b3`.
- [x] 2. PRB-2 is answered: a table of each editor helper and Plan check, what it reads, and whether the host already serves it (name the query and the wire root), with the cost of each gap.
- [x] 3. PRB-5 is answered: where the tab asks the host to read a new bot's facts (the verb exists host-side, `bot refresh-facts`), whether `BUG-281` is fixed in this task's execution child or first on its own, and the words for the unpublished case.
- [x] 4. PRB-3 is answered: a recommendation for Save and start and rename in version one, with what the host's door would need.
- [x] 5. A decision record in the epic folder, Proposed, with the Constitution check for any default it proposes, and the owner's question in the form of `report-rule.md` §2.
- [x] 6. After the owner answers (done 2026-12-19: the record's D1 is Accepted with the owner's words, O1 and O2 answered; 047J carries all seven gates and `Readiness: Ready`): the decision record Accepted with the owner's words, and [EPIC-047J](../incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) filled to all seven Definition of Ready gates and marked `Ready`.

## 3a. Reuse
None: no UI or application need — this task writes documents. The design it produces must name the reuse for 047J (`NewBotDialog`, `SymbolPickerOverlay`, `ISymbolPickerSource`, the tab's existing `RemoteCommandDispatcher`).

## 4. Approach

### 4.1 Selected solution

Everything below was read at `b87f2b3` (master after PR #769). The inputs differ from their `ec5a74a8` description only by the `BUG-281` fix (PR #768), which adds no root and removes no refusal, so no stop condition of §4.3 holds. Citations are `path` → `symbol`.

**What step 1 found, and the one option added.** The host publishes no venue-wide symbol list under any name (`SymbolRulesRead` is recorded only for the symbols of existing bots: `exchange_bot_read_refresh.py` → `ExchangeBotReadRefresh.refresh_static`), so the pre-authorised fallback does not apply. But the host **already downloads the whole list once a day** and discards all but its bots' symbols (`futures_metadata_provider.py` → `FuturesMetadataProvider.refresh` puts every entry in the cache; `vps_refresh_work.py` → `STATIC_EVERY_S`). OPT-A is therefore cheaper than the task assumed, and it splits into two forms: **A2** a file of its own, **A1** a field in the existing `host-reads.json` (`exchange_reads.py` → `HostExchangeReads`, whose docstring names this extension). OPT-B and OPT-C stand as written.

| Criterion | OPT-A2 — own file `state/venue-symbols.json` | OPT-A1 — field in `host-reads.json` | OPT-B — desktop's stored list | OPT-C — keep Add to VPS |
| :--- | :--- | :--- | :--- | :--- |
| **CR-1** no Binance from the desktop | **Pass.** The tab reads the host's world through a `RemoteSymbolCatalog` in `adapters/remote_host/`, whose import closure the guard walks (`test_the_vps_tab_reaches_no_binance_client.py` → `_REMOTE_HOST`); the zero-call test (`test_the_vps_tab_opens_no_connection_to_the_exchange.py`) stays unchanged | **Pass**, same | **Pass the two tests, fail the rule.** `vps_dependencies` keeps `local.symbols` = `SymbolCatalogService`, which calls `IExchangeClient.get_available_symbols` when the stored copy is empty (`list_available_symbols/handler.py` → `SymbolCatalogService.list_symbols`); it needs a read-only wrapper with no fallback to be safe, and still is not "from the host" (2026-10-27 §1 row "the symbol picker … new: published by the host") | **Pass** (no change) |
| **CR-2** host REST weight | **≈ 0 extra on a venue that has a bot** (the daily read exists). A venue with no bot adds one static read a day: **1 weight** Futures (measured on testnet, 2026-10-27 §4 A5), **20** Spot (recorded in `listed_symbols.py` module docstring; not re-measured). Against the D4 ceiling of **72 per minute Futures / 180 Spot** (3 % of 2 400 / 6 000: `venue_sessions.py` → `FUTURES_WEIGHT_LIMIT`, `exchange_call_policy.py` → `SPOT_WEIGHT_LIMIT`), at most four enabled venues (`TradingVenue`: two Futures at 1, two Spot at 20): **≤ 42 weight a day in all**, each read `ROUTINE` priority (waits at the 70 % line, never touches the exit reserve) and charged to the ceiling | same as A2 | **0** on the host (the desktop's own read on a cache miss is the problem, not a host cost) | **0** |
| **CR-3** freshness | **≤ 24 h** by the schedule (`STATIC_EVERY_S`), shown with the file's age; brought forward when a bot is asked for, at most once per 300 s (`ASKED_STATIC_MIN_S`). A new listing waits up to a day; a delisted symbol cannot start (`symbol_status_gate.py` → `SymbolStatusGate`) | same | **Unknown**: the stored file has no timestamp (`json_symbol_catalog_repository.py`) | The Bots tab's own picker (a stored copy; a refresh button reads Binance) |
| **CR-4** reuse | **Dialog and picker untouched** (`NewBotDialog`, `SymbolPickerOverlay`); no free-text field (`BUG-155`). **`NewBotSymbols` changes:** its catalog port is per market (`ISymbolCatalog.list_symbols(market)`) but the file is per venue (trap 3), so the port it reads becomes per venue; the Bots tab keeps its own implementation of it over `ISymbolCatalog` | same | Full | Full (nothing new) |
| **CR-5** size, files touched (≈ estimate, counted from the grep of the existing document: the reads document is named in 7 `src/` files, the market-data document in 6) | **≈ 17 `src/`**: a new document contract, `wire_roots`, `vps_feed_host`, `link.py`, `host_event_publisher`, `link_host_world`, `HostWorld`, `RemoteSymbolCatalog`, `vps_backend` + preview, `IBotReadRefresh` + `ExchangeBotReadRefresh` (static for every enabled venue, the list out), `vps_facts_refresher` (`_sync`), the parser and cache enumerator (contract type kept; `ISymbolOrderMetadataCache` has 2 implementers to keep complete: `InMemorySymbolOrderMetadataCache`, `UnarrangedMetadataCache`), plus `new_bot_symbols.py` and a per-venue symbol port | **≈ 14**: no new document, wire root or link route; the same refresher, parser and tab files | **≈ 4** | **1** (the sentence) |
| **Constraint: D4 weight and exit reserve** | holds | holds | n/a | n/a |
| **Constraint: mainnet start asks the venue name** | unchanged (`TypedVenueConsent`) | unchanged | unchanged | unchanged |
| **Owner's goal (2026-12-19 D1)** | **Met** | **Met** | Met in letter, not in the source rule | **Not met** (the status quo) |

**Why A2 over A1.** Same scores except size of files touched and of what is written. A1 puts names for up to four venues in a file the host rewrites on every five-second change and heartbeat (`host_reads_document.py` → `HOST_READS_POLL_SECONDS`, `HOST_READS_HEARTBEAT_SECONDS`) and the bridge reloads in each snapshot, beside fills that change often; the symbol list changes once a day. Hundreds to low thousands of names per venue is an ≈ estimate (not measured: the author's region cannot reach the mainnet endpoint, 2026-10-27 A2) that 047J's first step measures. A1 is the fallback if the owner prefers three files fewer.

**Three traps found that the task did not list; all are inside A's cost, none breaks an invariant.**
1. *The first bot on a venue.* The static read runs only for a venue with an exposed bot or an asked bot (`vps_facts_refresher.py` → `_sync`, `_ask_for_the_rules`): on a host with no bot on a venue there is no list, so New bot could not create the first one. The schedule must cover every enabled venue.
2. *The rule for "tradeable".* The desktop lists `TRADING` perpetuals only (`market_data/adapters/binance/client.py` → `get_available_symbols`); the trading cache holds `status` but no contract type (`symbol_order_metadata.py` → `SymbolOrderMetadata`). One shared function, not a copy (P3): decision D3.
3. *Per market versus per venue.* `ISymbolCatalog.list_symbols(market: MarketType)` and `NewBotDialog` (`market_of(venue)`) ask by Spot or Futures; the host has four venues, and a testnet lists other symbols than mainnet. A `RemoteSymbolCatalog` cannot tell which venue's list to return, and a union would offer a symbol the venue lacks. Decision D1 keys the file by venue and gives `NewBotSymbols` a per-venue port (it already receives the venue in `use_venue`); the Bots tab's implementation maps the venue to its market and calls `ISymbolCatalog`. The alternative, one list per market from "the enabled venue of that market", is wrong on a host that enables both testnet and mainnet.

**The picker's refresh and a missing file.** `force_refresh` (the picker's refresh button) is ignored by the host-backed source: it re-reads the host's last list and never reaches a Binance fallback. A missing or stale file is words, not an empty picker: `NewBotSymbols.catalog_failed` carries the sentence "the host has not published the symbol list" with the file's age (`SymbolListReader` failure path in `new_bot_symbols.py`).

**Recommendation: OPT-A2.** It is the only option that meets both the owner's goal and the 2026-10-27 rule that every Binance-derived fact reaches the tab from the host; it adds no Binance traffic on a venue that already has a bot; the one reader pattern (`HostReadsDocument`, `MarketDataDocument`) is in the tree. **Authority:** the owner chooses (the 2026-12-19 record D1 sets the goal, not the mechanism; A adds a host file and, on an empty venue, a read, so it waits for the owner under `ONBOARDING.md` §7). Decision record: [DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md](../DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md), Proposed.

#### PRB-2 — what each editor helper reads, and whether the host serves it

A bot made in the tab is a DRAFT on the host, and every helper below works on **that selected bot**, so each read is "the bot's venue and symbol". "Served" means answered by `remote_queries.py` → `RemoteQueries.answer` from a file the host publishes.

| Helper or check | What it reads (`path` → `symbol`) | Query → wire root | Served by the host today? | Cost of the gap |
| :--- | :--- | :--- | :--- | :--- |
| The New bot dialog's symbol list | `new_bot_symbols.py` → `NewBotSymbols` → `ISymbolCatalog.list_symbols` | none | **No.** No query, no root | PRB-1: OPT-A (≈ 17 `src/` files) |
| The New bot dialog's venues | `bot_venues.py` → `BotVenues.new_bot` → `GetVenueChoicesQuery` | `GetVenueChoicesQuery` → `sew.venue-choices/1` (`_choices`) | **Yes** | none |
| The dialog's kinds, favourites, recents | `IBotKindCatalog` (pure code); `SymbolPreferences` (the desktop's own file) | none | not host facts | none (no exchange read) |
| Suggest from ATR / from Bollinger | `grid_editor_parts.py` → `suggest_for` over `PlannerMarket.atr_range`, `.bollinger`, `.terms`, `.market`, the account and the risk | `GetPlannerMarketQuery` → `sew.planner-market/1` (`_planner`, from the host's `BotPlannerRead` in `host-reads.json`, `sew.host-reads-document/1`) | **Yes, once the host has read that bot** (`ReadKind.PLANNER`; an asked round carries it: `vps_refresh_work.py` → `ASKED_ROUND`). Gap: a symbol no bot has yet; the editor opens on a created bot, so none in practice | the tab asks the host to read (PRB-5); ≈ 125 planning weight a round (`vps_refresh_costs.py` → `PLANNING_WEIGHT`: facts 20 + candles 50 + planner 25 + fills 30; a cold facts read costs more, 2026-10-27 §4), which at the Futures ceiling of 72 a minute is about two minutes before the first answer, ≈ estimate, 047J's owner step times it |
| Fit levels | `bot_chart.py` → `BotChart.fit_levels`: the overlay's own lines and bands, no read; the chart's closed candles | `sew.candle-window/1` (bridge call over `IBridgeCandles`); the forming candle `MarketDataDocument.symbols` (`sew.market-data-document/1`) | **Yes** for the closed candles; a DRAFT has no live stream (`BotPriceWatch` streams the bots not at rest) so no live price: the tab says "not published by the host" | none for Fit levels; a draft's chart is not live |
| Plan rows' checks, account and risk | `selected_bot.py` (account, risk); `fenced_reads.py` → `BotQueries.exchange`, `.risk` | `GetExchangeFactsQuery` → `sew.exchange-facts/1`, `sew.venue-snapshot/1`; `GetPlanRiskFactsQuery` → `sew.plan-risk-read/1` (`plan_risk_of`) | **Yes**, from `host-facts.json` once the facts round has run | as above |
| Plan rows' checks, run facts (leases, venue enabled, caps) | `BotQueries.run_facts` | `GetBotRunFactsQuery` → `sew.bot-run-facts/1` (`_run_facts`, from `host_run_facts`) | **Yes**; raises `NotPublishedError` until the facts file is live | none |
| Parameter checks that judge no exchange | `IBotKind.parameter_problem` | none | local pure code | none |
| Precision of orders and fills | `selected_bot_precisions.py` over `PlannerMarket.terms` | `GetPlannerMarketQuery` | **Yes** (as the planner) | none |
| Connect step | `connect_step.py` → `GetVenueConnectionQuery` | `sew.venue-connection/1`, `sew.connection-read/1` (`remote_connection.py` → `connection_of`) | **Yes**; `HostNotRead` until read; see PRB-5 | none after `BUG-281` |

No helper needs a Binance read; the one gap is the symbol list. No command changes a bot's symbol (`remote_requests.py` → `request_of` has none), which matches D6 of the 2026-10-27 record.

#### PRB-5 — answered by `BUG-281` (PR #768, merged `a25d7f8`)

For a bot created in the tab, the path is already: the tab selects the new DRAFT, the Connect step asks `GetVenueConnectionQuery` (`connect_step.py`); `remote_connection.py` → `connection_of` answers `HostNotRead` (`host_not_read.py`) when nothing is published; `remote_command_dispatcher.py` → `RemoteCommandDispatcher._asking_the_host_to_read` sends the host's `refresh-facts` built by `remote_requests.py` → `refresh_request_of` (the first bot by id on that venue and symbol) and puts the host's own sentence in `HostNotRead.host_said`; `connect_failure_words.py` words it as "the host has not read this bot yet", not as a network failure; `vps_facts_refresher.py` → `_ask_for_the_rules` brings the venue's static read forward (no more often than `ASKED_STATIC_MIN_S` = 300 s) and an asked bot gets `ASKED_ROUND`. The owner saw this work on a real host for an Add to VPS bot; a tab-created bot reaches the host by the same `add`, so the path is the same. **What 047J still has to add:** a test that composes create-in-tab → select → Connect over the fake host and sees `refresh-facts` sent on that first read; nothing in the production path. The test states what the code does: `refresh-facts` is sent on the first Connect read and again at each later tick of the step (60 s) only while the host still reports the bot not read, and is not sent once the facts are published. The only new interaction is trap 1 above (the first bot on a venue), which is part of OPT-A.

#### PRB-3 — Save and start, rename: recommendation for version one

**Keep both refused** (decision D2, a default). Why: each is one command, one audit line, one gate on the host (`remote_requests.py` module docstring); `Save and start` is an `edit` followed by a `start`, and the in-process Start saves the edits only if the bot is ready with them, which two requests cannot promise (`NOT_CARRIED_START_EDITS`). For a new bot the name is set in `NewBotDialog` and travels in `add` (`_add`), so rename is rarely needed. The cost is one extra click.

What the host's door would need to lift them later (a decision for the owner, not built here):
- **Save and start:** a new action word, or `set` accepted with `start`, in `host_command_codec.py` (the codec states `set` is "refused for any other action"); the executor `bot_host_command_executor.py` maps it to one use case under `BotCommandLock` so it is one audit line; an older host reads the new word as malformed and executes nothing (the codec's "Older hosts" rule: REJECTED, never half-applied), so the tab must check the host's `hello` build first.
- **Rename:** a `name` on `edit` (or a `rename` action), and the identity rule of `add_bot_for_host/handler.py` (no bot with this name on this venue) applied under the same lock.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `new_bot_symbols.py` → `new_bot_symbols`; `i_symbol_catalog.py` → `ISymbolCatalog` | Trace where the symbol list comes from and what the picker needs | The list's source and shape written in §4.1 |
| 2 | `remote_queries.py` → `RemoteQueries.answer`; `market_data_document.py` → `MarketDataDocument` | List what the host serves today | A table of served queries and roots |
| 3 | The editor helpers reached from `bots_commands.py` (Suggest from ATR, Suggest from Bollinger, Fit levels) | Trace each helper's reads | PRB-2's table |
| 4 | `remote_requests.py` → `_on_bot`, `_edit`; `remote_connection.py` → `connection_of`; `vps_facts_refresher.py` → `_sync`, `_candidate`; `connect_failure_words.py` | Read the deliberate refusals and where a refresh could be asked | PRB-3's recommendation; PRB-5's answer |
| 5 | The 2026-10-27 record D4 | Price OPT-A's REST weight against the ceiling | CR-2 stated per venue |
| 6 | §4.1 of this file; a new decision record | Score OPT-A/B/C against CR-1–CR-5; recommend | Acceptance 1–4 |
| 7 | The owner | Put the question (`report-rule.md` §2) | An answer, quoted |
| 8 | 047J's file | Fill the seven DoR gates for the chosen option; mark it `Ready` | Acceptance 5 |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** if step 1 shows the host already publishes a venue-wide list under another name, say so, drop OPT-A's new file from the comparison and keep the rest.
- **Stop conditions:** an input differs from its `ec5a74a8` description in a way that changes the options (a new root, a removed refusal); every option breaks an invariant of §1.4; a step needs a change to a guard or a test (out of scope here).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| this file | §4.1 filled; Implementation notes |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_<date>_the_vps_tab_lists_the_hosts_symbols.md` | new decision record |
| `Tasks/epics/EPIC-047_vps_bots_tab/incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md` | filled to `Ready` after the owner answers |
| `Tasks/epics/EPIC-047_vps_bots_tab/README.md`, `TRACKING.md` | the rows and bars of 047I and 047J |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–4 | A reader opens each cited `path` → `symbol` at `b87f2b3` | manual | every citation resolves and says what §4.1 claims | The author read every file cited in §4.1 and the decision record at `b87f2b3` (2026-12-19); the independent re-read is the reviewer's round 1 on PR #770, whose F1 to F6 this revision answers | Author: done; independent: PR #770 round 1 NEEDS_REVISION (F1 to F6, fixed) and round 2 PASS |
| 4 | `python3 scripts/check_skill_prompt_references.py` and `PYTHONPATH=.. python -m pytest tests/unit/test_task_board_is_consistent.py -q` | document guards | exit 0 | See the PR's Verification section | See PR |
| 6 | The owner's answer quoted in the record; 047J's seven DoR sections filled | manual | `Readiness: Ready` on 047J with no open fork | The record's header and O1, O2 quote *"Chọn A2, trễ 24h"* (relayed by the coordinating session); 047J §1.3 to §6 hold the seven gates, no open owner question | Pass (the relay of the owner's words is the coordinator's) |

- **Review:** the owner asked for a design review of this PR before the question reaches them (docs-only PRs normally get none); one reviewer session, its verdict one PR comment.

## 7. Docs touched
None under `Docs/`, because this task decides; `Docs/MODULES/bots/` and `SPEC-018` change with 047J's code.

## Notes
Rewritten 2026-12-19 in the contract format the owner adopted the same day (`.claude/skills/execute-task/references/task-contract.md`). Facts found while rewriting, at `ec5a74a8`: the write path (`add`, `edit`, delete, move) already exists in `remote_requests.py`; the only missing source for New bot is the venue's symbol list. No code written.

## Implementation notes (2026-12-19, author session)
- **Established, at `b87f2b3`:** no venue-wide symbol list is published; the host already reads the whole `exchangeInfo` daily and keeps only its bots' symbols in `host-reads.json`; the static read is scheduled only for a venue with an exposed or asked bot; the trading cache has no enumerator and no contract type; the desktop's stored list has no timestamp and falls to Binance when empty. Every editor helper but the symbol list is served by an existing query and root (PRB-2).
- **Not established:** the size of a venue's name list on the wire (≈ estimate, 047J measures it); Spot `exchangeInfo` weight 20 is the tree's recorded figure, not re-measured; the time to the first Plan check on a new bot (≈ two minutes at the Futures ceiling by planning weights) is not timed on a real host.
- **Acceptance 6, 2026-12-19:** the owner answered O1 and O2 (A2; the 24 h bound accepted; no venue-level refresh verb); D1 Accepted, D2 to D4 stand. 047J was completed to all seven Definition of Ready gates and marked `Ready`: its plan has twelve steps, about 17 `src/` files; the Found-in-047I rows (the first bot on a venue, the shared tradeable rule, the per-venue port) are its steps 1 to 8. The plan avoids the cache enumerator 047I priced: `listed_symbols()` is taken from the payload `refresh()` already parses.
- **Docs touched:** none under `Docs/`; the design changes `Docs/MODULES/bots/` with 047J's code.
