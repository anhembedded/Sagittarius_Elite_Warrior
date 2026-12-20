# EPIC-047M — The VPS tab shows the host's refresh queue

**Status:** ✅ Done (2026-12-20)
**Task type:** Execution
**Reasoning demand:** Medium — a read-only view over a typed document, through the screen's doors
**Readiness:** Ready — the owner accepted the recommendation of the [decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) O2 (D4)
**Source:** the owner, 2026-12-20: *"I need a UI that shows the buffer of this queue, and check the root cause, and see whether it needs a FIX or a DEV."* (after the MAIN_NET_ETH incident)
**Risk:** 🟢 — read-only; the tab asks for nothing new
**Complexity:** M — one panel, one view model, one `HostWorld` field, one action
**Epic:** [EPIC-047](../README.md)
**Depends on:** EPIC-047L

---

## 1. Context and problem

### 1.1 Context
The owner wants the buffer shown (record §3.3). The panel reads `HostWorld.refresh_queue` through the dispatcher's query; it opens nothing at Binance.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-3 | The owner cannot see what the host is reading | no view over the published queue |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| [the decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) | §1, §2, §3 | Authoritative | 2026-12-20 |
| `src/modules/operations/application/vps_facts_refresher.py` | `FactsRefresher` | Authoritative | `a7496d6f` (to be re-pinned when Ready) |

### 1.4 Scope
- **In scope:** `bots/ui/…/host_reads/` (view, presenter, view model, `preview.py`), `HostWorld.refresh_queue` (default `None`), the remote query, the `QAction`, `SPEC-018`'s row, `Docs/MODULES/bots/`.
- **Out of scope:** a "read now" button; the host side (047L); the order (047N).
- **Invariants to preserve:** QtWidgets only, stock controls, no style sheet or fixed size; reaches the application only through its doors (`baseline_ui_doors.json` does not rise); the two no-Binance guards stay green; the UI thread never blocks; a time is shown with its age and its UTC.

## 2. Evaluation criteria (CR-n)
Cited from the decision record §3 and the Design task's CR-1 to CR-5 ([EPIC-047K](EPIC-047K_design_the_vps_tab_shows_the_hosts_refresh_queue.md)).

## 3. Acceptance criteria
- [x] 1. A Host reads panel lists the venues' budget, the ordered jobs with their ready time and the host's reason, and the bots' last reads.
- [x] 2. With the link down, no queue published, or a stale file, it says so and shows the data's age, never an empty table.
- [x] 3. The tab opens no connection to the exchange with it open.
- [ ] 4. Usable at 1024×700 and keyboard reachable. (Reachable by keyboard through View → Host reads, access key R; the conformance suite is green in CI on this head (it fails only in the author's container, on the Backtest mode's size, before and after), but it judges modes, not this dialog, so the panel's own look at 1024×700, 1366×768 and 1920×1080 has not been captured.)

## 3a. Reuse
Catalog rows checked, per symbol: `NoticeBar`: used (the status line). `RowTableModel`: used (three subclasses, one per table) with `configure_item_view`. `plain_label`, `APP_VALUE_FORMATTER`/`write_value`: used. `SpecTable`: not used, the panel configures plain `QTableView`s from column specs like the Bots tab's tables. `HeadlineStrip`, `StateBadge`, `paint_label_tone`: not used, the budget is a table column, not a strip. `empty_page`: not used, an empty queue shows empty tables under the notice. `UiThreadRelay`: not used, nothing leaves the UI thread (the world is read by value).

## 4. Approach

### 4.1 Selected solution
- **Solution:** the decision record's D4 (the view; the Connect banner's sentence is not built).
- **Rationale:** the record §3.1.
- **Authority:** the owner, 2026-12-20: *"làm theo đề xuất của bạn đi"*, accepting the recommendation of O2.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `HostWorld` | add `refresh_queue` with a default | existing call sites unchanged |
| 2 | the remote query | answer it from the bridge | a typed value |
| 3 | the panel | planned: `HeadlineStrip`, two `SpecTable`s, `NoticeBar`; built: `NoticeBar` and three `QTableView`s over `RowTableModel` (§3a) | planned: opens from the host line and View; built: opens from View → Host reads only |
| 4 | `preview.py` | a fixture | preview builds |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** an input off its baseline; the plan needs a setting, a dependency or an Engine file; a step needs the tab to read the exchange.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/modules/bots/ui/…` | the panel |
| `src/modules/bots/contracts/host_world.py` | the field |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `pytest tests/unit/modules/bots/ui -q` | unit | pass | `test_host_reads_panel.py` (#798), `test_the_vps_tab_opens_the_host_reads_panel.py` and `test_host_reads_opener.py` (the closing PR: the command opens the panel; the open panel redraws from the picture each second; each mutation-checked red without its binding or its timer) | Pass |
| 2 | the stale and missing cases | unit | words shown | `test_host_reads_panel.py` | Pass |
| 3 | the two no-Binance guards | unit | green | `tests/unit/shell/vps_link` and `tests/unit/architecture` green on the closing PR | Pass |
| 4 | `test_workbench_conformance.py` | unit | pass | green in CI on this head (`ci-local.ps1 -Full`); it does not size this dialog | Not proven for the panel itself |

- **Review:** a reviewer session for the code PR (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md`, `Docs/MODULES/bots/`.

## Implementation notes (2026-12-20)
- The panel, the `HostWorld` field and the bridge's mapping were merged in #798 (another session) **without any way to open the panel**: no command, no menu. This task's closing change adds the one command of the tab's own, View → Host reads (`host_reads_command.py`, contributed beside the twins in `vps_tab_screen.py`, bound by `HostReadsOpener` through the VPS binder), and `IVpsTab.host_world()`, so the panel is drawn from the tab's picture every second while open.
- The task's "Reads… action on the host line" was not built: a command is one `QAction` in a menu (`ui-presentation-rule.md` §6), and a push button on the line would repeat it.
- **Not done:** the Connect banner's sentence of the record's D4 ("the host reads it after 2 reads, in N s"); the panel's use of `HeadlineStrip` and `StateBadge` (it uses `NoticeBar` and three `SpecTable`-style models); the panel on the real host.
