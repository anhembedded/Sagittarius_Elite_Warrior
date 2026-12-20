# BUG-284 — In the VPS Bots tab, the Start button is labeled `Save and start` and asks the user to type `real-money` before refusing unsaved edits locally

- **Reported:** 2026-12-20 (owner screenshot and desktop log from a live VPS session on `vps-1`)
- **Severity:** 🟡 P2 — misleading primary action label and wasted real-money confirmation prompt on every Start attempt with unsaved edits in the VPS tab. No order, position or money is placed or touched.
- **Status:** In progress
- **Board:** Clicking `Save and start` on a draft bot with unsaved edits in the VPS Bots tab prompts for the typed real-money confirmation (`real-money`), then immediately refuses locally without contacting the host (`NOT_CARRIED_START_EDITS`).
- **Context:** VPS Bots tab → `src/modules/bots/ui/bots_screen/` (`vps_command_ids.py`, `vps_backend.py`, `bots_view_model.py`, `detail_effects.py`, `bots_presenter.py`) and `src/modules/bots/adapters/remote_host/remote_requests.py`
- **Environment:** Desktop app on Windows (`1920x1080`), connected to `vps-1`, Futures Mainnet draft bot `MAIN_NET_ETH` (ETHUSDT, Grid).

## Reproduction
1. Open the **VPS Bots** tab connected to a host with a Futures Mainnet `DRAFT` bot (`MAIN_NET_ETH`).
2. Have unsaved parameter edits in the editor (`Save bot` is enabled).
3. Click **`Save and start`** in the toolbar.
4. Type `real-money` in the real-money confirmation dialog.
5. Observe the error message box:
   `Start MAIN_NET_ETH: refused. Save the changes first, then Start: a Start from the VPS tab does not carry unsaved edits to the host.`

## Symptom
Desktop log:
```text
2026-12-20 16:23:48,468 - App.RealMoney - INFO - Real money on Futures Mainnet for 'start this bot' through the VPS: typed [real-money]
2026-12-20 16:23:48,473 - App.Bots.Screen - INFO - Bots screen: Start MAIN_NET_ETH
2026-12-20 16:23:48,493 - App.Shell.Notifier - WARNING - Command failed, shown in a message box: bots.command [notice-command]
2026-12-20 16:23:48,527 - App.Bots.Screen - INFO - Bots screen: Start MAIN_NET_ETH refused
2026-12-20 16:24:30,948 - App.RealMoney - INFO - Real money on Futures Mainnet for 'start this bot' through the VPS: typed [real-money]
2026-12-20 16:24:30,949 - App.Bots.Screen - INFO - Bots screen: Start MAIN_NET_ETH
2026-12-20 16:24:30,967 - App.Shell.Notifier - WARNING - Command failed, shown in a message box: bots.command [notice-command]
2026-12-20 16:24:30,987 - App.Bots.Screen - INFO - Bots screen: Start MAIN_NET_ETH refused
```

Expected:
- The VPS Bots tab should not label the button **`Save and start`** when decision D2 explicitly keeps Start-with-edits refused on the VPS tab (`NOT_CARRIED_START_EDITS`).
- When there are unsaved edits in the VPS Bots tab, **Start** should be disabled with the reason in its tooltip (`Save the changes first, then Start…`), and if invoked before the debounce finishes, it should refuse **before** asking the user to type `real-money`.

## Root cause
1. `vps_command_ids.py:vps_commands()` copies every command contribution from `bots_commands()` verbatim, keeping the `BotAction.START` label `"Save and s&tart"` (`bots_commands.py:71`).
2. `DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md` (D2) keeps `StartBotCommand(config=...)` refused in `remote_requests.py:194-197` with `NOT_CARRIED_START_EDITS`, because `edit` and `start` are separate host requests.
3. Neither `detail_effects.py` nor `bots_presenter.py` disables or guards `BotAction.START` when unsaved edits exist in the VPS tab.
4. `bot_commands.py:command_for()` calls `dialogs.allow_real_money(...)` before returning `StartBotCommand(config=...)`, so the user is forced to type `real-money` every time before `remote_requests.py` immediately rejects the command locally.

## Fix
- **`vps_command_ids.py`**: Override the `BotAction.START` contribution text in `vps_commands()` from `"Save and s&tart"` to `"S&tart"` (keeps mnemonic `T`, avoiding collision with `"&Save bot"`'s `S`).
- **`bots_view_model.py`**: Add `start_with_edits_unavailable: str` and `set_start_with_edits_unavailable(reason: str)`, following `new_bot_unavailable` and `add_to_vps_unavailable`.
- **`vps_backend.py`**: Define `NO_SAVE_AND_START_HERE` (matching `remote_requests.NOT_CARRIED_START_EDITS`) and set it on `view.model` in `vps_arrangement()`.
- **`detail_effects.py`**: When `model.start_with_edits_unavailable` is set and `BotAction.START` is otherwise enabled, disable it with `start_with_edits_unavailable` while `selected.edited is not None` and show `"Start this bot with its saved parameters."` once saved.
- **`bots_presenter.py`**: In `_on_action()`, after `read_editor()` and before `command_for()` (which asks `allow_real_money`), refuse `BotAction.START` immediately with `start_with_edits_unavailable` when unsaved edits exist, logging with the existing template `"Bots screen: %s %s"`.

## Regression test
In `tests/unit/modules/bots/ui/bots_screen/test_the_vps_tab_line_and_commands.py`:
1. `test_the_vps_tab_labels_start_without_save_and_start` — verifies `vps_commands("vps_bots")` labels `BotAction.START` as `"S&tart"` while `bots_commands("bots")` keeps `"Save and s&tart"`.
2. `test_detail_effects_disables_start_on_unsaved_edits_in_the_vps_tab` — verifies `DetailEffects.refresh()` disables `BotAction.START` with `NO_SAVE_AND_START_HERE` while `edited` is set, updates the enabled tooltip once cleared, and preserves existing disabled reasons.
3. `test_start_with_unsaved_edits_refuses_before_asking_for_real_money` — verifies `BotsPresenter._on_action(BotAction.START)` refuses unsaved edits before calling `dialogs.allow_real_money`.

## Verification
- `py_compile` passed on all 5 edited source files and `test_the_vps_tab_line_and_commands.py`.
- All 3 regression test functions in `test_the_vps_tab_line_and_commands.py` executed directly and passed (verified without `tests/unit/network_block.py`).
- `pytest` could not run on Windows because the pre-existing `tests/unit/network_block.py:98` references `socket.socket.sendmsg` (Linux-only attribute). Run the test suite on Linux CI after committing.
