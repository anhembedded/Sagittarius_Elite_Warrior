# ADR — The VPS tab's New bot lists the venue's symbols from a file the host publishes

**Epic:** [EPIC-047](README.md)
**Date:** 2026-12-19
**Status:** Accepted 2026-12-19 — D1 by the owner (OPT-A2, 24 h bound); D2 to D4 stand as defaults, none vetoed. Nothing is implemented yet: delivery is [EPIC-047J](incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) (§5).
**Decided by:** the owner, relayed by the coordinating session after the owner saw the options table, the recommendation and D2 to D4 with their right to veto. Owner's words, once: *"Chọn A2, trễ 24h"* ("Choose A2, 24 h delay"). The relay is the coordinator's; the owner's own message is not in this repository.
**Supersedes / superseded by (optional):** Completes the open half of D6 of [the 2026-10-27 record](DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md) ("editing a plan's symbol … needs the host's published symbol list") that [the 2026-12-19 record](DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md) D1 reopened. Designed by [EPIC-047I](completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md).

| Label | Meaning |
| :--- | :--- |
| ✅ Established | read in the tree at commit `b87f2b3` (master head after PR #769); cited `path` → `symbol` |
| 🔵 Proposed | an option awaiting a decision; not accepted |
| 🟢 User decision | decided by the user; quoted verbatim, then translated |
| 🤖 Default, owner may veto | settled on its recommendation if the Constitution check passes; reverted on a veto |
| ❓ Open | blocks the named phase until answered |
| ≈ Estimate | a figure not measured here; named as such |

## 1. Context

**The question the owner asked.** *"tui muốn VSP là serve á, còn UI là client"* ([2026-12-19 record](DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md) §1): the tab should create bots itself. The write path exists: `remote_requests.py` → `_add` turns `CreateBotCommand` into the host's `add`, `_edit` carries `edit`, `_on_bot` carries start, stop, delete and move. The one source the tab lacks is the **venue's symbol list** for `NewBotDialog`.

**What was checked, at `b87f2b3` (the inputs differ from their `ec5a74a8` description only by the `BUG-281` fix, PR #768: no root added, no refusal removed).**

- ✅ The picker's list is `ISymbolCatalog.list_symbols(market)` (`new_bot_symbols.py` → `NewBotSymbols`; `i_symbol_catalog.py` → `ISymbolCatalog`). Its implementation reads the desktop's stored copy and **calls Binance when that copy is empty** (`list_available_symbols/handler.py` → `SymbolCatalogService.list_symbols` → `IExchangeClient.get_available_symbols`). The stored copy is a bare list in `tradeable_symbols[_<market>].json` with no timestamp (`json_symbol_catalog_repository.py` → `JsonSymbolCatalogRepository.save_symbols`), so its age is unknown.
- ✅ `vps_backend.py` → `vps_dependencies` replaces `commands`, `feeds`, `workbench_ports`, `consent` and keeps `local.symbols`; the New bot command is turned off by `vps_arrangement` (`NO_NEW_BOT_HERE`).
- ✅ The host publishes **no venue-wide symbol list**. The wire roots (`bots/composition/wire_roots.py`, `operations/composition/wire_roots.py`, `market_data/contracts/closed_candle_window.py` → `CANDLE_WINDOW_ROOT`) carry per-bot facts, planner inputs, fills, venue choices, per-symbol live prices of the bots' own symbols (`market_data_document.py` → `MarketDataDocument.symbols`) and `SymbolRulesRead`, which `exchange_bot_read_refresh.py` → `ExchangeBotReadRefresh.refresh_static` records **only for the symbols of existing bots**. The pre-authorised fallback of the task ("the host already publishes it under another name") therefore does not apply.
- ✅ **But the host already downloads the whole list, once a day.** `refresh_static` calls `provider.refresh()`, which reads the venue's complete `exchangeInfo` and puts every symbol into the host's metadata cache (`futures_metadata_provider.py` → `FuturesMetadataProvider.refresh`); the refresher schedules it at start and every `STATIC_EVERY_S` = 24 h (`vps_refresh_work.py`), `ReadKind.STATIC`. The list is read and then not published: one more read is not needed for most of it.
- ✅ Two facts make "just publish the cache" less simple than it sounds. (a) The cache port has no enumerator (`i_symbol_order_metadata_cache.py` → `ISymbolOrderMetadataCache`: `get`, `put`, `has`, `clear`). (b) The desktop's list keeps only `TRADING` **perpetual** contracts (`market_data/adapters/binance/client.py` → `get_available_symbols`); the trading cache's entries carry `status` but no contract type (`symbol_order_metadata.py` → `SymbolOrderMetadata`), so a projection from the cache alone would list Futures delivery contracts the Bots tab does not.
- ✅ The static read is scheduled only for a venue that has an exposed bot or an asked bot (`vps_facts_refresher.py` → `_sync`, `_ask_for_the_rules`). A host with no bot on a venue never reads it, so the **first** bot on a venue could not be created: the list is needed before any bot exists.

**Weights (CR-2).** Limits and lines: Futures 2 400 per minute (`venue_sessions.py` → `FUTURES_WEIGHT_LIMIT`), Spot 6 000 (`exchange_call_policy.py` → `SPOT_WEIGHT_LIMIT`); soft line 70 %, hard 90 % (`SOFT_WEIGHT_RATIO`, `HARD_WEIGHT_RATIO`); the D4 ceiling for everything the refresh adds is 3 %: **72 per minute Futures, 180 Spot** ([2026-10-27 §4](DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md)). `exchangeInfo` costs **1** on Futures (measured on testnet, 2026-10-27 §4, A5); on Spot the repository records **20** (`trading/adapters/binance/listed_symbols.py` module docstring: "weight 20 and several megabytes each on the real endpoint"; recorded in the tree, not re-measured here). The refresher's planning figure for a static read is 5 (`vps_refresh_costs.py` → `PLANNING_WEIGHT`), raised by observation, so Spot's 20 is learned after one read.

## 2. Decisions

| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | **The host publishes each enabled venue's tradeable symbols as a file of its own; the tab's picker reads it** (OPT-A, form A2: `state/venue-symbols.json`, written atomically and owner-only with the facts header, a revision and a heartbeat, only when the list changes and at the heartbeat). The host's daily static read supplies it (no extra call); the read is scheduled for **every enabled venue**, not only venues with an exposed bot. **The file is keyed by venue** (four venues; a testnet lists other symbols than mainnet), so `NewBotSymbols` reads a per-venue port instead of the per-market `ISymbolCatalog` (it already receives the venue in `use_venue`): the Bots tab's implementation maps the venue to its market and calls `ISymbolCatalog` as today; the VPS tab's `RemoteSymbolCatalog` reads the host's world. `NewBotDialog` and `SymbolPickerOverlay` are reused untouched. | Accepted | 🟢 User decision ("Chọn A2, trễ 24h" = choose A2, accept the 24 h bound) | The tab creates a bot with the Bots tab's own dialog and the host's own gate. Extra REST ≈ 0 on a venue that already has a bot (the daily read exists); ≤ 1 read per enabled venue per day otherwise (1 weight Futures, 20 Spot). Freshness ≤ 24 h. About 17 `src/` files, ≈ estimate (task §4.1). |
| D2 | **Version one keeps `Save and start` and rename refused in the tab**, each with its sentence (`NOT_CARRIED_START_EDITS`, `NOT_CARRIED_RENAME`). A new bot's name is chosen in `NewBotDialog` and travels in `add`; a start follows a save. What the host's door would need to lift them is in the task file §4.1 (PRB-3). | Accepted (a default, not vetoed) | 🤖 Default, owner may veto | No change to the codec, the audit or the gate; the cost is one extra click (Save, then Start). |
| D3 | **The list is the desktop's rule, applied once on the host:** status `TRADING` and, on Futures, `PERPETUAL`, so the Bots tab and the VPS tab offer the same symbols. The rule lives in one function the host's projection and `get_available_symbols` share (P3), not a copy. | Accepted (a default, not vetoed; holds with D1) | 🤖 Default, owner may veto | Costs one shared function (the contract type kept) and its test; avoids two tabs listing different symbols for one venue. |
| D4 | **The picker's refresh button in the VPS tab re-reads the host's last list (`force_refresh` is ignored); it does not ask the host to read Binance.** A missing or stale file shows words with the file's age, never an empty picker. There is no per-venue refresh verb in version one (the owner accepted the 24 h bound, O2); the age is stated in a note of New bot's own dialog under the Symbol row, the shared picker (used by three screens) staying untouched. | Accepted (a default, not vetoed; holds with D1) | 🤖 Default, owner may veto | No new host verb or weight. A symbol listed in the last hours is missing until the next daily read; the host's Start re-reads the symbol's status anyway (`symbol_status_gate.py` → `SymbolStatusGate`), so a stale list cannot start a bot on a delisted symbol. |

### 2a. Constitution check (D2 to D4, the defaults)

| Invariant | Passes? | Evidence |
| :--- | :--- | :--- |
| P1 Mechanism over memory | ✅ | D2: the two refusals are existing code, tested by the dispatcher's tests. D3: one shared function with one test that both callers agree on a fixture `exchangeInfo`. D4: the picker's footer is read from the file's own age, not from this record. The no-Binance rule stays held by `test_the_vps_tab_reaches_no_binance_client.py` and `test_the_vps_tab_opens_no_connection_to_the_exchange.py`, unchanged. |
| P2 Verify, don't restate | ✅ | §1 was read in the tree at `b87f2b3`; the figures are the code's constants or the 2026-10-27 measurements, and the Spot weight and every size are named as recorded or estimated. |
| P3 A copy drifts | ✅ | D3 is one rule for two lists; D1 publishes a projection of the host's own read, not a second reader. |
| P4 Green proves only what was tested | ✅ | The zero-call test (047J, AC3) composes New bot over a fake host with a recording exchange; D4's staleness is covered by a test of a list older than a day. A green unit test does not prove the list on a real venue: the owner's step (047J AC7) does. |
| P5 Apply before you invent | ✅ | Mirrors `MarketDataDocument` / `HostReadsDocument` (header, atomic owner-only write, heartbeat) and reuses the picker, the dialog and `ISymbolCatalog`. |
| P6 Fix the mechanism | ✅ | The mechanism is "the source of the list is the desktop's own container"; D1 changes the source, not one screen. |
| P7 Seam now, variant later | ✅ | `RemoteSymbolCatalog` is a second `ISymbolCatalog`, one class behind an existing seam; a venue-level refresh verb (a later variant of D4) is one new action word. |
| P8 Ratchets only fall | ✅ | No guard is loosened; `baseline_ui_doors.json` is not raised: the per-venue port is a `contracts` type that replaces `NewBotSymbols`' import of `ISymbolCatalog`, not an addition (047J confirms with the guard). |
| P9 Decide alone | ✅ | D2 to D4 set no threshold on orders, positions or money. |
| P10 Pyramid and units | ✅ | The answer first; weights in weight per minute, ages in hours. |
| P11 Prompt-grade artifacts | ✅ | Each decision names its file, symbol and delivery task. |
| Reversible; no real money, dependency, setting, Engine, user data or secret | ✅ | D2 to D4 change no order path, setting, dependency or Engine file. D1 is the owner's, not a default, for exactly the host-file and REST reasons. A new file can be switched off by removing the writer; the tab then says "not published by the host" (2026-10-27 D5). |

## 3. Alternatives considered

Scored in the task's [§4.1](completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md). In short:

| Option | Idea | Verdict |
| :--- | :--- | :--- |
| OPT-A2 (D1) | A file of its own, `state/venue-symbols.json` | Recommended: fits the zero-connection rule, adds no Binance traffic on a venue that has a bot, one reader pattern already in the tree. |
| OPT-A1 | A field `venue_symbols` in the existing `host-reads.json` (the docstring of `exchange_reads.py` → `HostExchangeReads` names exactly this extension) | Fewer new files, but every five-second write and every bridge snapshot would carry names for up to four venues (≈ estimate: hundreds to low thousands of names a venue; to be measured in 047J) beside fills that change often. The fallback if the owner wants fewer files. |
| OPT-B | The picker reads the desktop's stored copy | Rejected: age unknown, empty copy falls to Binance, venues the host enables may be missing; contradicts the 2026-10-27 §1 row that makes the picker's list a host fact. |
| OPT-C | Keep New bot in the Bots tab, point to it | Rejected: it is today's behaviour; the owner chose otherwise (2026-12-19 D1). |

## 4. Open questions

| # | Question | Blocks | Asked on | Answer |
| :-- | :--- | :--- | :--- | :--- |
| O1 | **Owner: may the host publish the venue's symbol list in a file of its own (D1), and are D2 to D4 acceptable?** Current state: the tab cannot offer New bot because the host publishes no list, though it downloads the list daily. Why now: the owner asked for the tab to create bots (2026-12-19). Options and trade-offs: **A2** (recommended): a file of its own, ≈ 17 files, no new Binance traffic on a venue with a bot, one daily read per enabled venue otherwise, up to 24 h stale; **A1**: a field in `host-reads.json`, ≈ 14 files, but a larger file rewritten on every five-second change; **B**: the desktop's stored list, ≈ 4 files, age unknown and a Binance read when it is empty, so it breaks the owner's rule; **C**: keep Add to VPS, 1 file, does not meet the owner's goal. Recommendation: A2. | EPIC-047J | 2026-12-19 | **Answered 2026-12-19:** A2; D2 to D4 not vetoed (*"Chọn A2, trễ 24h"*) |
| O2 | Is a 24 h bound for a newly listed symbol acceptable (D4), or does the owner want a venue-level refresh verb in version one? | 047J scope | 2026-12-19 | **Answered 2026-12-19:** the 24 h bound is accepted ("trễ 24h"); no venue-level refresh verb in version one |

## 5. Implementation evidence

Implemented on a local branch on 2026-12-19, not pushed and not merged (it waits for the PR of this record to merge); the full gate on GitHub and the owner's real-host step are pending. Delivery: [EPIC-047J](incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md).

| Decision | Delivery task | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1 | 047J | Implemented locally, not merged | 047J §6: the picker lists the host's published list, Create sends `add`, no connection to the outside (641 focused tests, five mutations); the real host is acceptance 7, not run |
| D2 | 047J | Implemented locally, not merged (nothing changed: the refusals stand) | The refusals exist at `b87f2b3` (`remote_requests.py` → `NOT_CARRIED_START_EDITS`, `NOT_CARRIED_RENAME`); not yet verified for a tab-created bot (047J acceptance 5) |
| D3 | 047J | Implemented locally, not merged | `tradeable_listing.py` is the one rule for both lists (047J §6, acceptance 4) |
| D4 | 047J | Implemented locally, not merged | the picker's source ignores any refresh and never falls back; words, not an empty list; the age note (047J §6, acceptance 2) |
