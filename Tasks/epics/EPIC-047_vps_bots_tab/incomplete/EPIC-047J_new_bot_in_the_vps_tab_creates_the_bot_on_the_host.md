# EPIC-047J — New bot in the VPS Bots tab creates the bot on the host, over the host's own facts

**Status:** 🔵 Planned — not started
**Task type:** Execution
**Reasoning demand:** Medium — the option is locked by the owner (OPT-A2); the work is wiring existing pieces to one new source, plus one host-side file and one schedule change
**Readiness:** Ready — all seven gates hold (2026-12-19): inputs localised at `b87f2b3`, scope and invariants inlined, OPT-A2 locked by the owner's answer, no open fork, an ordered plan with symbols, stops written, every acceptance criterion has a runnable row
**Source:** the owner, 2026-12-19 ([decision of 2026-12-19](../DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md) D1): the VPS is the server, the desktop the client, so the tab creates bots itself; and the owner's answer *"Chọn A2, trễ 24h"* ("Choose A2, 24 h delay") in [the symbol-source record](../DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md) D1
**Risk:** 🟡 — a write path to a real-money host and a new host file; the bot is created as DRAFT through the host's gate and a mainnet start still asks for the venue's name, so no new way to place an order is added; the risk is a regression of the tab's no-Binance rule or of the host's weight ceiling
**Complexity:** L — about 17 `src/` files (estimate from [EPIC-047I §4.1](../completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md): the plan below lists them) plus tests and documents
**Epic:** [EPIC-047](../README.md)
**Depends on:** [EPIC-047I](../completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md) (done), EPIC-047E and EPIC-047H (merged)

---

## 1. Context and problem

### 1.1 Context
In the VPS Bots tab `New bot…` is off (`vps_backend.py` → `vps_arrangement`, `NO_NEW_BOT_HERE`) because the picker's symbol list is the desktop's own `ISymbolCatalog`, a Binance read the tab may not make. The write path already exists: `remote_requests.py` → `_add` turns `CreateBotCommand` into the host's `add` and the host creates the bot DRAFT behind its own gate. The host already downloads the whole `exchangeInfo` of a venue once a day and keeps only its bots' symbols; this task makes it publish the venue's tradeable symbols in a file, and the tab read it.

### 1.2 Problems (PRB-n)
Defined in [EPIC-047I §1.2](../completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md); this task delivers:
| ID | Problem | What this task does |
| :--- | :--- | :--- |
| PRB-1 | No list of the venue's tradeable symbols for New bot in the tab | The host publishes it per venue; the tab reads it (plan steps 1 to 9) |
| PRB-4 | A hand-typed symbol would bypass the picker (`BUG-155`) | No text field is added; the picker stays the only way |
| PRB-5 | A new bot stays "exchange unreachable" | Already fixed by `BUG-281` (PR #768); this task adds the test that a tab-created bot takes that path (step 10) |
| Found in 047I | The first bot on a venue (no static read without a bot); the tradeable rule differs between tabs; the port is per market and the file per venue | Plan steps 1 to 5 |

### 1.3 Required inputs
All at commit `b87f2b3` (master-warrior after PR #769; the code is unchanged by the documents of PR #770). Anchors are `path` → `symbol`; a design document under `Docs/MODULES/` cites by symbol only.
| Input | Section or symbol | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md` | D1 to D4, O1, O2, §2a | Authoritative | Accepted 2026-12-19 |
| `Tasks/epics/EPIC-047_vps_bots_tab/completed/EPIC-047I_…md` (moved to `completed/` by 047I) | §4.1 (traps 1 to 3), PRB-2, PRB-5, PRB-3 | Authoritative | 2026-12-19 |
| `Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md` | D1, D2, D4, D5; §4 | Authoritative | 2026-10-27 |
| `src/modules/operations/application/vps_facts_refresher.py` | `_sync`, `_candidate`, `_ask_for_the_rules` | Authoritative | `b87f2b3` |
| `src/modules/operations/application/vps_refresh_work.py` | `STATIC_EVERY_S`, `ASKED_STATIC_MIN_S`, `Job` | Authoritative | `b87f2b3` |
| `src/modules/bots/contracts/i_bot_read_refresh.py` | `IBotReadRefresh`, `RefreshTarget` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/services/host_reads/exchange_bot_read_refresh.py` | `ExchangeBotReadRefresh.refresh_static`, `.targets` | Authoritative | `b87f2b3` |
| `src/modules/bots/contracts/exchange_reads.py`, `i_latest_exchange_reads.py` | `SymbolRulesRead`, `HostExchangeReads`, `ILatestExchangeReads` (the pattern to mirror) | Reference | `b87f2b3` |
| `src/modules/trading/contracts/i_market_metadata_provider.py` | `IMarketMetadataProvider.refresh` | Authoritative | `b87f2b3` |
| `src/modules/trading/adapters/binance/futures_metadata_provider.py`, `spot/spot_metadata_provider.py` | `FuturesMetadataProvider.refresh`, `SpotMetadataProvider.refresh` | Authoritative | `b87f2b3` |
| `src/modules/market_data/adapters/binance/client.py` | `PythonBinanceClient.get_available_symbols` (the rule: `TRADING` and, absent a contract type or `PERPETUAL`) | Authoritative | `b87f2b3` |
| `src/modules/operations/contracts/market_data_document.py`, `host_reads_document.py` | the document pattern: header, file name, poll and heartbeat constants | Reference | `b87f2b3` |
| `src/modules/operations/composition/vps_feed_host.py` | `VpsFeedHost.begin`, `._write` | Authoritative | `b87f2b3` |
| `src/modules/operations/composition/wire_roots.py`, `src/modules/operations/link.py` | the roots and `bridge_documents` | Authoritative | `b87f2b3` |
| `src/shell/vps_link/link_host_world.py`, `src/modules/bots/contracts/host_world.py` | `LinkHostWorld`, `HostWorld`, `HostFile` | Authoritative | `b87f2b3` |
| `src/modules/bots/ui/bots_screen/new_bot_symbols.py` | `NewBotSymbols`, `new_bot_symbols` | Authoritative | `b87f2b3` |
| `src/modules/bots/ui/bots_screen/new_bot_dialog.py`, `bots_presenter.py` (the `new_bot_symbols(...)` call), `bots_dependencies.py` (`BotsDependencies.symbols`, `bots_dependencies_for`) | `NewBotDialog` | Authoritative | `b87f2b3` |
| `src/modules/bots/ui/bots_screen/vps_backend.py`, `vps/preview.py`, `src/modules/bots/contracts/i_vps_tab.py` | `vps_dependencies`, `vps_arrangement`, `NO_NEW_BOT_HERE`, `IVpsTab` | Authoritative | `b87f2b3` |
| `src/modules/bots/adapters/remote_host/remote_requests.py`, `remote_command_dispatcher.py`, `remote_connection.py` | `_add`, `RemoteCommandDispatcher._asking_the_host_to_read`, `connection_of` | Reference (unchanged) | `b87f2b3` |
| `src/support/ui_kit/symbol_picker/` | `SymbolPickerOverlay`, `ISymbolPickerSource`, `SymbolListReader` | Reference (unchanged) | `b87f2b3` |
| `tests/unit/shell/vps_link/test_the_vps_tab_opens_no_connection_to_the_exchange.py`, `tests/unit/architecture/test_the_vps_tab_reaches_no_binance_client.py` | the whole files | Authoritative, unchanged | `b87f2b3` |
| `.claude/rules/capabilities.md`, `architecture-rule.md` §2, §3.1, `code/quality.md`, `pitfalls/source.md` | the `SymbolPickerOverlay` row; every implementer of a port; the UI's doors | Authoritative | current |
| `Docs/MODULES/bots/05-building-blocks.md`, `06-runtime.md`, `07-deployment.md` (its table of the host's published files holds `market-data.json` and `host-reads.json`), `Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md` §5, §6, `Docs/OPERATIONS/headless_runbook.md` §14.6 | the sections that change | Reference | current |

### 1.4 Scope
- **In scope:** the host publishes `state/venue-symbols.json` keyed by venue; its daily static read is scheduled for every enabled venue; one shared tradeable rule; a per-venue symbol port for `NewBotSymbols` with two implementations (the Bots tab's, over `ISymbolCatalog`; the VPS tab's `RemoteSymbolCatalog`, over the host's world); `New bot…` on in the VPS tab while connected; the age note; the documents.
- **Out of scope:** the Backtest workbench in the tab; Save and start and rename (stay refused: decision D2); a venue-level refresh verb (the owner accepted the 24 h bound); editing keys, alert channels or the loss cap remotely; any change to `SymbolPickerOverlay`, `NewBotDialog`'s fields, the host's `add` verb, the codec, a setting, a dependency or an Engine file; any threshold on orders, positions or money.
- **Invariants to preserve (written out):**
  - The VPS tab opens no connection to Binance, signed or public: the two tests of §1.3 stay green **unchanged**, baseline 0. `RemoteSymbolCatalog` lives under `adapters/remote_host/`, whose import closure the static guard walks; it imports no client.
  - The bridge calls no exchange and loads no key; the new data reaches it as a file the host writes, owner-only and atomic, with a revision (2026-10-27 D2). The host opens no socket.
  - The host's reads stay under the D4 ceiling (3 % of the venue's minute weight: 72 Futures, 180 Spot) at `RequestPriority.ROUTINE`, never the exit reserve; the new read is the existing static read, once a day per enabled venue.
  - `ISymbolCatalog` is a `market_data` contract; modules import another module only through `contracts/` (`architecture-rule.md` §3). The shared rule lives in `support/binance_gateway/contracts/` (a support package imports no module), and the UI reaches the application only through its doors (§3.1): the new port is a `bots/contracts` type; `tests/unit/architecture/baseline_ui_doors.json` does not rise (it falls or stays).
  - A port gaining an `@abstractmethod` changes every implementer in `src/`, `scripts/` **and** `tests/` in the same commit (`pitfalls/source.md` 3; `architecture-rule.md` §2): `IMarketMetadataProvider`, `IBotReadRefresh`, and the new port.
  - A new field on a frozen dataclass carries a default (`pitfalls/source.md` 1): `HostWorld`, `HostExchangeReads` if touched.
  - One `QAction` per command; the symbol is chosen in `SymbolPickerOverlay`, never typed (`BUG-155`); a mainnet start still asks for the venue's name and the host judges it (`TypedVenueConsent`).
  - Typing on every signature, no function-local import, ≤ 400 lines a file, ≤ 15 public methods a class, ≤ 4 arguments (`code/quality.md`, `architecture-rule.md` §5); no `Any` at a seam; a log line under `logging-rule.md` (`App.*` logger, one line per operation), then `python3 scripts/render_log_templates.py --write`.
  - No UI thread blocking: `RemoteSymbolCatalog.list_symbols` reads the in-memory world; `SymbolListReader` already calls it on the thread pool.

## 2. Evaluation criteria (CR-n)
Locked upstream in [EPIC-047I §2](../completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md); the chosen option's scores are in its §4.1.
| ID | Criterion (from 047I) | Target for this task |
| :--- | :--- | :--- |
| CR-1 | No Binance connection from the desktop in the tab | the two tests of §1.3 green, unchanged; a new run-time test with a recording fake exchange records **zero** calls |
| CR-2 | Host REST weight added | ≤ one static read per enabled venue per day, `ROUTINE`, inside the D4 ceiling; the weight ceiling test (`tests/unit/modules/operations/vps_feed/test_the_weight_ceiling_holds.py`) stays green with the new venues |
| CR-3 | Freshness of the list | ≤ 24 h by schedule (the owner accepted it); the age is shown |
| CR-4 | Reuse | `NewBotDialog` and `SymbolPickerOverlay` unchanged; one port, two implementations |
| CR-5 | Size of the change | the files of §5; no more than the plan lists without a recorded reason |
| CR-6 | A new bot's Connect step completes | the `BUG-281` path covers a tab-created bot (acceptance 5) |

## 3. Acceptance criteria
- [ ] 1. In the VPS tab, while connected, `New bot…` opens the Bots tab's own `NewBotDialog`; its picker lists the chosen venue's tradeable symbols read from the host's `venue-symbols` file; Create sends `add` and the bot appears on the host as DRAFT with the host's own Checks and the host's words shown.
- [ ] 2. The tab never offers a symbol list the host did not publish: with the link down `New bot…` is off with the reason and the data's age; with the file missing, an old host build, or older than 24 h the picker shows the host's words, never an empty list and never a Binance read; the dialog states the list's age; `force_refresh` is ignored.
- [ ] 3. The two no-Binance tests pass unchanged, and a new test creates a bot in the VPS tab over a fake host with a recording fake exchange and records zero exchange calls (CR-1).
- [ ] 4. The host lists each enabled venue's tradeable symbols by one shared rule (status `TRADING` and, on Futures, `PERPETUAL`) that `get_available_symbols` also uses; a host with no bot on an enabled venue publishes that venue's list after the start grace; the static read stays inside the ceiling (CR-2).
- [ ] 5. A mainnet start of the tab-created bot still asks for the venue's name and the host judges it (charter AC4); Save and start and rename are still refused with their sentences (decision D2); a tab-created DRAFT's Connect step asks the host once on its first read and again only while the host still reports it not read (`BUG-281` path, CR-6); the Bots tab is unchanged (AC8), shares the same classes (AC7), and `Add to VPS host…` still works.
- [ ] 6. `Docs/MODULES/bots/` (`07-deployment.md`'s table of published files included), `SPEC-018` (§5's New bot row, §6) and the runbook's §14.6 say what changed; `baseline_ui_doors.json` is lower or equal.
- [ ] 7. **Owner step:** on a real host, create a bot in the VPS tab on a testnet venue, see it as DRAFT, start it; check the list's age and its size on the wire. Not run.

## 3a. Reuse
Checked against `.claude/rules/capabilities.md`: the picker (`SymbolPickerOverlay`, `ISymbolPickerSource`) and `NewBotDialog` are reused untouched; `RemoteCommandDispatcher` and `_add` carry the create; `HostFactsHeader` and the file pattern of `MarketDataDocument` and `HostReadsDocument` (header, atomic owner-only write, heartbeat, `WireRoot`) are mirrored, not invented (P5); `SymbolListReader` already reads off the UI thread. New: one port and its two implementations, one document type, one shared rule. No second dialog and no free-text symbol field (`BUG-155`).

## 4. Approach

### 4.1 Selected solution
**OPT-A2**, locked by the owner on 2026-12-19: *"Chọn A2, trễ 24h"* ([decision D1](../DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md), Accepted; D2 to D4 stand as defaults, none vetoed). The host publishes a file of its own, `state/venue-symbols.json`, keyed by venue; the daily static read feeds it and runs for every enabled venue; one shared function decides what is tradeable; `NewBotSymbols` reads a per-venue port, implemented over `ISymbolCatalog` in the Bots tab and over the host's world in the VPS tab. Why: the only option that meets the owner's goal and the 2026-10-27 rule that Binance-derived facts reach the tab from the host, at about no extra REST on a venue that has a bot ([047I §4.1](../completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md)). No open fork remains: the file's name, the port's name and the age note's place are fixed below.

### 4.2 Plan
Each step ends with its tests green and the commit tier (`ci-rule.md` §1) before the next; commit per step or per pair of steps (atomic, `commit-rule.md` §3). New file names are proposals the executor keeps unless a guard objects.
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | new `src/support/binance_gateway/contracts/tradeable_listing.py` → `is_tradeable_listing(entry)`; `src/modules/market_data/adapters/binance/client.py` → `PythonBinanceClient.get_available_symbols` | Write the rule once (status `TRADING`; a contract type, when present, `PERPETUAL`); `get_available_symbols` calls it instead of its inline test | The Bots tab's list is unchanged; `tests/unit/support/binance_gateway/test_tradeable_listing.py` pins the rule on a fixture `exchangeInfo` of spot, perpetual, delivery and halted symbols |
| 2 | `i_market_metadata_provider.py` → `IMarketMetadataProvider`; `FuturesMetadataProvider.refresh`, `SpotMetadataProvider.refresh`; every implementer and fake (`grep` `src/`, `scripts/`, `tests/`) | Add `listed_symbols()`: the tradeable symbols of the last `refresh()`, taken from the payload `refresh` already parsed, via `is_tradeable_listing`; no new request and no cache enumerator | One download feeds the cache and the list; `tests/unit/modules/trading/adapters/test_metadata_providers_list_symbols.py` shows the same payload gives the same list as `get_available_symbols` (decision D3) |
| 3 | `i_bot_read_refresh.py` → `IBotReadRefresh`; `ExchangeBotReadRefresh` (+ `SimulatedSource` in `tests/unit/modules/operations/vps_feed/vps_feed_world.py` and every other implementer); `vps_facts_refresher.py` → `_sync` | Add `venues()` (the enabled venues); `_sync` gives every enabled venue a `_static_due`, not only venues with an exposed bot | A host with no bot on an enabled venue reads that venue's static info after `STARTUP_GRACE_S`; `tests/unit/modules/operations/vps_feed/test_a_venue_without_a_bot_is_read.py` |
| 4 | `exchange_reads.py` (new `VenueSymbolsRead`: venue, `read_at`, symbols); a recording port `ILatestVenueSymbols` and a reading port `IHostVenueSymbols` with one in-memory adapter, mirroring `i_latest_exchange_reads.py`, `i_host_exchange_reads.py` → `IHostExchangeReads` and `adapters/held_host_exchange_reads.py`; `ExchangeBotReadRefresh.refresh_static`; `bots/composition/host_facts_bindings.py` | After `provider.refresh()` record `VenueSymbolsRead` from `provider.listed_symbols()`; a failed read keeps the last list (`RefreshOutcome.problem`) | The host holds each venue's list and its `read_at`; `tests/unit/modules/bots/adapters/test_the_host_holds_the_venue_symbols.py` |
| 5 | new `src/modules/operations/contracts/venue_symbols_document.py` → `VenueSymbolsDocument`, `VENUE_SYMBOLS_FILE_NAME = "venue-symbols.json"`, poll and heartbeat constants; `operations/composition/vps_feed_host.py` → `VpsFeedHost.begin` (a third `DocumentPublisher` on a worker of its own beside "host-reads", reading `IHostVenueSymbols.read`); `operations/composition/wire_roots.py` (`sew.venue-symbols-document/1`) | Write the file atomically and owner-only with `HostFactsHeader`, only when a list changed and at the heartbeat (`HostReadsDocument` and its publisher as the pattern) | `tests/unit/modules/operations/vps_feed/test_the_venue_symbols_file.py`: written on change, heartbeat, mode `0600`, atomic replace, absent while no list was read |
| 6 | `operations/link.py` → `bridge_documents`; `shell/vps_link/link_host_world.py` → `LinkHostWorld`; `bots/contracts/host_world.py` → `HostWorld` (new field with a default, a `HostFile` for its liveness) | The bridge serves the file, the desktop's world parses it with the other documents | `HostWorld` carries the venues' symbols and their file state (`NOT_PUBLISHED`, `LIVE`, `STALE`); `tests/unit/shell/vps_link/test_the_venue_symbols_reach_the_world.py` |
| 7 | new `src/modules/bots/contracts/i_venue_symbol_catalog.py` → `IVenueSymbolCatalog.list_symbols(venue)`; new `src/modules/bots/adapters/bots_venue_symbol_catalog.py` → `BotsVenueSymbolCatalog` (over `ISymbolCatalog` via `market_of(venue)`); `new_bot_symbols.py` → `NewBotSymbols`, `new_bot_symbols`; `bots_dependencies.py` → `BotsDependencies.symbols`, `bots_dependencies_for`; `bots_presenter.py` (the call) | `NewBotSymbols` reads the per-venue port (its `SymbolListReader` keyed by `TradingVenue`); the Bots tab keeps its behaviour through `BotsVenueSymbolCatalog` | The Bots tab's New bot lists exactly what it listed (`tests/unit/modules/bots/ui/bots_screen/test_new_bot_follows_the_venues_market.py` and `test_new_bot_names_one_grid_and_lists_every_venue.py` updated and green); `baseline_ui_doors.json` not raised |
| 8 | new `src/modules/bots/adapters/remote_host/remote_symbol_catalog.py` → `RemoteSymbolCatalog`; `i_vps_tab.py` → `IVpsTab` (a `symbols()` door); the shell's tab implementation (`src/shell/vps_tab/`); `vps_backend.py` → `vps_dependencies` | `RemoteSymbolCatalog.list_symbols(venue)` returns the host's list for that venue from the world; a missing, not-yet-published or `STALE` file raises the failure `SymbolListReader` already shows as words ("the host has not published the symbol list", with the file's age); it never returns an empty list and never falls back | `tests/unit/shell/vps_link/test_new_bot_lists_the_hosts_symbols.py`: live, missing, old-build, stale and link-down cases |
| 9 | `vps_backend.py` → `vps_arrangement`, `NO_NEW_BOT_HERE`; `vps/preview.py`; `new_bot_dialog.py` → `NewBotDialog` (one note label under the Symbol row for the list's age) | `New bot…` is on while the link is connected and off with the reason and the age while it is down; the dialog states "symbols from the host, read N h ago"; the shared picker is untouched | `tests/unit/modules/bots/ui/bots_screen/test_the_vps_tab_new_bot.py`; the preview shows both frames |
| 10 | tests under `tests/unit/shell/vps_link/` | The run-time zero-call test (acceptance 3); the Connect test for a tab-created DRAFT (`refresh-facts` sent on its first read and again only while the host reports not read, `RemoteCommandDispatcher._asking_the_host_to_read`); the typed-venue question on a mainnet start; Save and start and rename refused | `test_a_bot_created_in_the_vps_tab_is_draft_on_the_host.py`, `test_the_vps_tab_creates_a_bot_without_the_exchange.py` pass |
| 11 | `Docs/MODULES/bots/05-building-blocks.md`, `06-runtime.md`, `07-deployment.md` (the table of the host's published files gains `venue-symbols.json`); `Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md` §5, §6; `Docs/OPERATIONS/headless_runbook.md` §14.6; `python3 scripts/render_log_templates.py --write` | Say what changed (a component, a port, an edge, a stored file, a timing constant, a sequence); the owner's check in the runbook | Design in step (`commit-rule.md` §1): the PR's `## Design` lists the files |
| 12 | Push; the reviewer protocol | Pull request from `.github/PULL_REQUEST_TEMPLATE.md`; a reviewer session at push (`ONBOARDING.md` §7) | Gate green on the head; reviewer verdict on the PR |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** if `listed_symbols()` cannot be added without a port change on an implementer outside `src/`, `scripts/` or `tests/`, stop (it is the Engine's); if the list is too large for the file's poll, split nothing: record the size in the notes and apply the fallback OPT-A1 only on the owner's say (a field in `host-reads.json`); if a venue's `exchangeInfo` read fails, the last list stays with its `read_at` and the picker shows its age, never empty.
- **Stop conditions:** a change would make the VPS tab reach Binance (either no-Binance test red); the host's weight ceiling would be exceeded or the exit reserve touched; a step needs a setting, a dependency, an Engine change, or a change to a guard or to a no-Binance test; `baseline_ui_doors.json` would rise; an `Authoritative` input no longer matches its baseline (re-read before the first edit: `git diff b87f2b3 HEAD -- <the inputs>`); the trading cache or the provider turns out to need an enumerator or a second `exchangeInfo` request (that is a different cost than the owner accepted).

## 5. Changes, per file
Estimated at ≈ 17 `src/` files; the executor records the real count in the notes.
| File | Change |
| :--- | :--- |
| `src/support/binance_gateway/contracts/tradeable_listing.py` | new: the one rule |
| `src/modules/market_data/adapters/binance/client.py` | `get_available_symbols` uses the rule |
| `src/modules/trading/contracts/i_market_metadata_provider.py`; `futures_metadata_provider.py`; `spot/spot_metadata_provider.py`; the fakes under `contracts/testing/` | `listed_symbols()` |
| `src/modules/bots/contracts/i_bot_read_refresh.py`; `exchange_bot_read_refresh.py` | `venues()`; `refresh_static` records the list |
| `src/modules/bots/contracts/exchange_reads.py`; `i_latest_venue_symbols.py`, `i_host_venue_symbols.py`; one in-memory adapter; `bots/composition/host_facts_bindings.py` | `VenueSymbolsRead` and where it is held |
| `src/modules/operations/application/vps_facts_refresher.py` | `_sync` schedules every enabled venue |
| `src/modules/operations/contracts/venue_symbols_document.py` (new); `composition/vps_feed_host.py`; `composition/wire_roots.py`; `link.py` | the file and its writer and its bridge route |
| `src/shell/vps_link/link_host_world.py`; `src/modules/bots/contracts/host_world.py` | the world carries it |
| `src/modules/bots/contracts/i_venue_symbol_catalog.py`; `adapters/bots_venue_symbol_catalog.py`; `adapters/remote_host/remote_symbol_catalog.py` (new) | the port and its two implementations |
| `src/modules/bots/ui/bots_screen/new_bot_symbols.py`; `bots_dependencies.py`; `bots_presenter.py`; `new_bot_dialog.py`; `vps_backend.py`; `vps/preview.py`; `i_vps_tab.py`; `src/shell/vps_tab/` | the tab reads the port; New bot on; the age note |
| `tests/…` (the paths of §4.2) | new and updated tests |
| `Docs/MODULES/bots/` (05, 06, 07), `SPEC-018`, `headless_runbook.md` | step 11 |

## 6. Verification
Every check is run before a box of §3 is ticked; evidence is the command output or the log path, never a count.
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 3 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/shell/vps_link/test_the_vps_tab_opens_no_connection_to_the_exchange.py tests/unit/architecture/test_the_vps_tab_reaches_no_binance_client.py -q` | unit | pass, files unchanged (`git diff --stat` shows neither) | Not done | Not done |
| 3 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/shell/vps_link/test_the_vps_tab_creates_a_bot_without_the_exchange.py -q` | unit | zero recorded exchange calls while the Bots tab beside it records some | Not done | Not done |
| 1 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/shell/vps_link/test_a_bot_created_in_the_vps_tab_is_draft_on_the_host.py tests/unit/shell/vps_link/test_new_bot_lists_the_hosts_symbols.py -q` | unit | the picker lists the host's symbols; the bot is DRAFT with the host's words | Not done | Not done |
| 2 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/modules/bots/ui/bots_screen/test_the_vps_tab_new_bot.py -q` | unit | off with reason and age when down; words, not an empty list, for a missing, old or stale file; the age note shown | Not done | Not done |
| 4 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/support/binance_gateway/test_tradeable_listing.py tests/unit/modules/trading/adapters/test_metadata_providers_list_symbols.py tests/unit/modules/operations/vps_feed -q` | unit | one rule for both lists; a venue with no bot is read; the ceiling test holds | Not done | Not done |
| 5 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/shell/vps_link -q` | unit | typed-venue question, the two refusals, the Connect ask, Add to VPS all pass | Not done | Not done |
| 4, 5 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/integration/modules/bots/test_the_host_serves_the_vps_tab_on_the_fake_exchange.py -q` | integration | the composed host publishes the file and serves a tab-created bot | Not done | Not done |
| 6 | `PYTHONPATH=.. python -m pytest tests/unit/architecture -q` and `python3 scripts/check_skill_prompt_references.py` | architecture, docs | green; `baseline_ui_doors.json` not raised | Not done | Not done |
| all | The PR's GitHub Actions `ci-local.ps1 -Full` on the head sha: grep its job log for `FAILED\|ERROR\|Traceback\|ResourceWarning` | full gate | none | Not done | Not done |
| 7 | The owner's run on a real host (runbook §14.6) | manual | the bot is DRAFT on the host and starts on testnet; the list's age and size are read off the file | Not done | Not done |

- **Review:** a code PR, so a reviewer session at push (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/MODULES/bots/` (the VPS tab and Add to VPS sections), `07-deployment.md` for the new file and the schedule, `Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md` (§5, §6), `Docs/OPERATIONS/headless_runbook.md` §14.6.

## Resume
Contract completed 2026-12-19 after the owner's answer; `Readiness: Ready`. Next action: step 1 of §4.2. Before the first edit re-check each `Authoritative` input against `b87f2b3`.
