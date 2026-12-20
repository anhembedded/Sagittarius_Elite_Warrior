# EPIC-047M — The VPS tab shows the host's refresh queue

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Medium — a read-only view over a typed document, through the screen's doors
**Readiness:** Draft — waits on the owner's answer to [the decision record of 2026-12-20](../DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) §4; the Definition of Ready is completed when it is given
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
- [ ] 1. A Host reads panel lists the venues' budget, the ordered jobs with their ready time and the host's reason, and the bots' last reads.
- [ ] 2. With the link down, no queue published, or a stale file, it says so and shows the data's age, never an empty table.
- [ ] 3. The tab opens no connection to the exchange with it open.
- [ ] 4. Usable at 1024×700 and keyboard reachable.

## 3a. Reuse
`HeadlineStrip`, `StateBadge`, `SpecTable`, `RowTableModel`, `NoticeBar`, `empty_page`, `paint_label_tone`, `UiThreadRelay`: used (catalog rows checked).

## 4. Approach

### 4.1 Selected solution
- **Solution:** as the decision record's D-number for this task; not locked until the owner answers.
- **Rationale:** the record §3.1.
- **Authority:** Pending (the owner).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `HostWorld` | add `refresh_queue` with a default | existing call sites unchanged |
| 2 | the remote query | answer it from the bridge | a typed value |
| 3 | the panel | `HeadlineStrip`, two `SpecTable`s, `NoticeBar` | opens from the host line and View |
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
| 1 | `pytest tests/unit/modules/bots/ui -q` | unit | pass | Not done | Not done |
| 2 | the stale and missing cases | unit | words shown | Not done | Not done |
| 3 | the two no-Binance guards | unit | green | Not done | Not done |
| 4 | `test_workbench_conformance.py` | unit | pass | Not done | Not done |

- **Review:** a reviewer session for the code PR (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md`, `Docs/MODULES/bots/`.
