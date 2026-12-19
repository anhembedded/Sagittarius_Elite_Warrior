# EPIC-047J — New bot in the VPS Bots tab creates the bot on the host, over the host's own facts

**Status:** 🔵 Planned — not started
**Task type:** Execution
**Reasoning demand:** Medium — once [EPIC-047I](EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md) locks the option, the work is wiring existing pieces (the dialog, the picker, the remote dispatcher) to one new source
**Readiness:** Draft — waits on EPIC-047I and the owner's choice of option; DoR-1, DoR-3, DoR-4 and DoR-5 cannot be filled before that
**Source:** the owner, 2026-12-19 ([decision of 2026-12-19](../DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md) D1): the VPS is the server, the desktop the client, so the tab creates bots itself
**Risk:** 🟡 — a write path to a real-money host; the bot is created as DRAFT through the host's gate and a mainnet start still asks for the venue's name, so no new way to place an order is added; the risk is a regression of the tab's no-Binance rule
**Complexity:** M — expected; 047I counts the files
**Epic:** [EPIC-047](../README.md)
**Depends on:** EPIC-047I (`Ready` only after it is done and the owner has answered)

---

## 1. Context and problem

### 1.1 Context
See EPIC-047I §1.1. In short: `CreateBotCommand` already reaches the host as `add`; `New bot…` is turned off in the tab (`vps_backend.py` → `vps_arrangement`, `NO_NEW_BOT_HERE`) because the dialog's symbol list is the desktop's `ISymbolCatalog`.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 to PRB-4 | As EPIC-047I §1.2 | As EPIC-047I §1.2 |

### 1.3 Required inputs
Filled by EPIC-047I after the owner's answer (DoR-1). Known now, at `ec5a74a8`: `vps_backend.py` → `vps_arrangement`, `vps_dependencies`; `new_bot_dialog.py` → `NewBotDialog`; `new_bot_symbols.py` → `new_bot_symbols`; `remote_requests.py` → `_add`; the decision record 047I writes.

### 1.4 Scope
- **In scope:** filled by EPIC-047I.
- **Out of scope:** the Backtest workbench in the tab; editing keys, alert channels or the loss cap remotely; any threshold on orders, positions or money.
- **Invariants to preserve:** as EPIC-047I §1.4, written out again here when 047I fills this contract.

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 to CR-5 | Locked upstream in EPIC-047I §2 | As there | PRB-1 to PRB-4 |

## 3. Acceptance criteria
- [ ] 1. In the VPS tab, `New bot…` opens the Bots tab's own `NewBotDialog`; its symbol picker lists the chosen venue's symbols from the source EPIC-047I chose; the bot appears on the host as DRAFT with the host's own Checks and the host's words are shown.
- [ ] 2. Offline, `New bot…` is off with the reason and the age of the data; it never falls back to Binance.
- [ ] 3. The two no-Binance tests (`test_the_vps_tab_opens_no_connection_to_the_exchange.py`, `test_the_vps_tab_reaches_no_binance_client.py`) pass unchanged, and a new test creates a bot in the VPS tab over a fake host with a recording fake exchange and records zero exchange calls.
- [ ] 4. A mainnet start of the new bot still asks for the venue's name and the host judges it (charter AC4).
- [ ] 5. The Bots tab is unchanged (AC8); the two tabs share the same classes (AC7); `Add to VPS host…` in the Bots tab still works.
- [ ] 6. `Docs/MODULES/bots/` and `SPEC-018` (§5's New bot row, §6) say what changed; the runbook's §14.6 gains the owner's check.
- [ ] 7. **Owner step:** on a real host, create a bot in the VPS tab, see it as DRAFT, start it on a testnet venue. Not run.

## 3a. Reuse
Filled by EPIC-047I. Expected: `NewBotDialog`, `SymbolPickerOverlay` and `ISymbolPickerSource` (`.claude/rules/capabilities.md`), `RemoteCommandDispatcher`; no second dialog, no free-text symbol field (`BUG-155`).

## 4. Approach

### 4.1 Selected solution
Not locked: EPIC-047I compares OPT-A (the host publishes the symbol list), OPT-B (the desktop's cached list) and OPT-C (keep Add to VPS); the owner chooses.

### 4.2 Plan
Filled by EPIC-047I (DoR-5).

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** filled by EPIC-047I.
- **Stop conditions:** a change would make the VPS tab reach Binance; the host's weight ceiling would be exceeded; a step needs a setting, a dependency or an Engine change; a no-Binance test would have to change.

## 5. Changes, per file
Filled by EPIC-047I.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 3 | `PYTHONPATH=.. QT_QPA_PLATFORM=offscreen python -m pytest tests/unit/shell/vps_link/test_the_vps_tab_opens_no_connection_to_the_exchange.py tests/unit/architecture/test_the_vps_tab_reaches_no_binance_client.py -q` | unit | pass, unchanged | Not done | Not done |
| 1, 2, 4, 5 | Filled by EPIC-047I with exact test paths | unit, integration | pass | Not done | Not done |
| 7 | The owner's run on a real host | manual | the bot is DRAFT on the host, starts on testnet | Not done | Not done |

- **Review:** a code PR, so a reviewer session (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/MODULES/bots/` (the VPS tab and Add to VPS sections), `Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md` (§5, §6), `Docs/OPERATIONS/headless_runbook.md` §14.6.

## Resume
Created 2026-12-19 as a Draft contract. Next action: EPIC-047I.
