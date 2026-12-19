# EPIC-047I — The design that lets the VPS Bots tab create a bot from the host's own facts is written, compared and put to the owner

**Status:** 🔵 Planned — not started; the owner starts it when they choose ([decision of 2026-12-19](../DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md) D3)
**Task type:** Design
**Reasoning demand:** High — the symbol list must reach the tab without a Binance connection from the desktop, under the host's REST weight ceiling, without a free-text symbol field; three constraints that pull against each other
**Readiness:** Ready — inputs localised at `ec5a74a8`, the options framed below; the choice between them is this task's work, and it ends at the owner's answer
**Source:** the owner, 2026-12-19, after the tab first connected to a real host: *"tui muốn VSP là serve á, còn UI là client, vậy khi kết nối được rùi thì UI phải làm được mấy việc đó chứ nhỉ?"* ("I want the VPS to be the server and the UI the client, so once connected the UI should be able to do those things, no?"); rewritten as an executable contract on the owner's request of the same day
**Risk:** 🟢 — documents only; no code, setting or order changes
**Complexity:** M — about fifteen files to read, one design section, one decision record, one downstream contract
**Epic:** [EPIC-047](../README.md)
**Depends on:** [EPIC-047E](../completed/EPIC-047E_the_vps_bots_tab.md) and [EPIC-047H](EPIC-047H_the_host_serves_market_data_and_refreshed_facts_to_the_bridge.md) (merged). Advised, not decided by the owner (decision O1): the owner runs row 11 of [`headless_runbook.md`](../../../../Docs/OPERATIONS/headless_runbook.md) §14.6 first.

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
| PRB-5 | A bot made in the tab, like one added with Add to VPS, stays at "Not connected: exchange unreachable" and its Plan stays locked | [`BUG-281`](../../../bug_report/incomplete/BUG-281_a_new_draft_in_the_vps_tab_reads_exchange_unreachable_and_the_tab_cannot_ask_the_host_to_read_it.md): the host reads a DRAFT's facts only when asked, and the tab sends no `refresh-facts`; the words name the network, not the missing publication |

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
- **In scope:** a design section in this file (§4.1 filled with the options compared and a recommendation); a decision record `DECISION_<date>_the_vps_tab_lists_the_hosts_symbols.md` in the epic folder, Proposed until the owner answers; the contract of [EPIC-047J](EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) brought to `Ready` once the owner answers.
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
- [ ] 1. §4.1 holds at least the three options below, each scored against CR-1 to CR-5 with the evidence (`path` → `symbol` at a named commit), and one recommendation.
- [ ] 2. PRB-2 is answered: a table of each editor helper and Plan check, what it reads, and whether the host already serves it (name the query and the wire root), with the cost of each gap.
- [ ] 3. PRB-5 is answered: where the tab asks the host to read a new bot's facts (the verb exists host-side, `bot refresh-facts`), whether `BUG-281` is fixed in this task's execution child or first on its own, and the words for the unpublished case.
- [ ] 4. PRB-3 is answered: a recommendation for Save and start and rename in version one, with what the host's door would need.
- [ ] 5. A decision record in the epic folder, Proposed, with the Constitution check for any default it proposes, and the owner's question in the form of `report-rule.md` §2.
- [ ] 6. After the owner answers: the decision record Accepted with the owner's words, and [EPIC-047J](EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) filled to all seven Definition of Ready gates and marked `Ready`.

## 3a. Reuse
None: no UI or application need — this task writes documents. The design it produces must name the reuse for 047J (`NewBotDialog`, `SymbolPickerOverlay`, `ISymbolPickerSource`, the tab's existing `RemoteCommandDispatcher`).

## 4. Approach

### 4.1 Selected solution
Options to compare (the task may add one; it does not drop one without a reason):
- **OPT-A — the host publishes the venue's symbol list as a file the bridge reads.** The host already holds exchange info for its venues; it writes the tradeable symbols per venue (owner-only, atomic, with a revision), refreshed on a slow schedule inside the D4 ceiling; a new query or root serves it; the tab's picker reads it through an `ISymbolPickerSource` backed by the link.
- **OPT-B — the picker in the tab reads the desktop's last cached list.** No new host data; but the list is the desktop's own earlier Binance read, of unknown age, and the owner's rule says Binance data comes through the VPS.
- **OPT-C — keep New bot in the Bots tab and Add to VPS** (today's path), and only lift `NO_NEW_BOT_HERE` to point at it more clearly. Smallest; does not meet the owner's D1.
- **Recommendation:** written by this task. **Authority:** the owner chooses (the 2026-12-19 record D1 sets the goal, not the mechanism; OPT-A adds REST load and a host file, so it waits for the owner under `ONBOARDING.md` §7).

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
| 1–4 | A reader opens each cited `path` → `symbol` at the named commit | manual | every citation resolves and says what §4.1 claims | Not done | Not done |
| 4 | `python3 scripts/check_skill_prompt_references.py` and `PYTHONPATH=.. python -m pytest tests/unit/test_task_board_is_consistent.py -q` | document guards | exit 0 | Not done | Not done |
| 5 | The owner's answer quoted in the record; 047J's seven DoR sections filled | manual | `Readiness: Ready` on 047J with no open fork | Not done | Not done |

- **Review:** documentation-only, so no reviewer session unless the owner asks; the owner's answer is the gate.

## 7. Docs touched
None under `Docs/`, because this task decides; `Docs/MODULES/bots/` and `SPEC-018` change with 047J's code.

## Notes
Rewritten 2026-12-19 in the contract format the owner adopted the same day (`.claude/skills/execute-task/references/task-contract.md`). Facts found while rewriting, at `ec5a74a8`: the write path (`add`, `edit`, delete, move) already exists in `remote_requests.py`; the only missing source for New bot is the venue's symbol list. No code written.
