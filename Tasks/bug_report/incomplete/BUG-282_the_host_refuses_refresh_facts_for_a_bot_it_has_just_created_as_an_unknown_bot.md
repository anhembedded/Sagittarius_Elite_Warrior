# BUG-282 — The host refuses `refresh-facts` for a bot it has just created ("no bot has that id") until its refresher's next step

- **Reported:** 2026-12-20 (the owner, desktop log pasted in chat, on creating `MAIN_NET_ETH` with New bot in the VPS tab)
- **Severity:** 🟢 P3 — the first one or two asks of the Connect step are refused with a sentence that says the bot does not exist, then the next ask is accepted. No order, position or money is touched; the cost is a misleading banner for seconds and a delayed start of the host's read.
- **Status:** Open
- **Board:** The host's `refresh-facts` judges a bot against the refresher's own copy of the bot list, which the worker updates only at its next step, so an ask made right after `add` is refused as an unknown bot.
- **Context:** [`SPEC-018`](../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) and [`EPIC-047J`](../../epics/EPIC-047_vps_bots_tab/incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) CR-6 (a new bot's Connect step completes) → `operations` (`application/vps_facts_refresher.py`, `application/facts_refreshing.py`) with `bots` (`adapters/remote_host/remote_command_dispatcher.py`)
- **Environment:** the owner's Windows desktop and the real VPS host (Futures Mainnet, bot `uc6bf3`). Code read at `master-warrior` `a7496d6f`. The host's journal was not read.

## Reproduction
Observed once, by the owner. Preconditions: the VPS tab connected to a running host. Steps: New bot (VPS tab) → MAIN_NET_ETH, Futures Mainnet → Create. Expected: the Connect step's first ask to read the bot is accepted. Actual: the first two are refused. Not yet reproduced a second time; the mechanism below makes it deterministic whenever the ask arrives before the worker's next step.

## Symptom
Desktop log, local time (`[vps-command]` lines, `RemoteCommandDispatcher`):

```
14:48:29 [vps-command] add on new-bot: host says done
14:48:30 [vps-command] refresh-facts on uc6bf3: host says refused
14:48:33 [vps-command] refresh-facts on uc6bf3: host says refused
14:48:55 [vps-command] refresh-facts on uc6bf3: host says done
```

The host's own sentence for the refusal is `no bot has that id on an enabled venue (see `bot list`)` (`refresh_facts_outcome.py` → `refresh_outcome`), shown in the banner beside "the host has not read this bot yet".

## Root cause
Established by reading the code at `master-warrior` `a7496d6f`; **not yet proved on the host** (its journal was not read):
1. `vps_facts_refresher.py:127` — `FactsRefresher.request` answers `UNKNOWN_BOT` when `bot_id not in self._state.known`.
2. `known` is written in one place only, `FactsRefresher._sync` (`:160-161`), which `step()` calls (`:153`) on the worker. `request` runs on the control poller's thread (class docstring, "Threads") and never reads the bot list itself.
3. `add` does not wake the worker: the only wake wired is `RefreshWake.set`, passed as `FactsRefresher`'s `wake` and called from `request` after a bot is queued (`vps_feed_bindings.py:172`, `vps_facts_refresher.py:139`); `AddBotForHostCommand` runs in `bot_host_command_executor.py` and touches no refresher.
4. So a bot stays unknown for as long as the worker takes to reach its next step: at most `IDLE_S` = 5 s of sleep (`vps_refresh_work.py:25`, `facts_refreshing.py:79-82`) **plus** whatever read is in flight (a candle sync of several timeframes, an account read; each is a network call). The log's two refusals 3 s apart and the third ask accepted 22 s after the add fit that; the exact duration is **inferred**.
5. The Connect step asks at once after creating the bot (`RemoteCommandDispatcher._asking_the_host_to_read`, `remote_command_dispatcher.py:129`), so the race is the normal path of New bot, not a rare one. `BUG-281` added the ask; `EPIC-047J` CR-6 promised a tab-created bot takes that path; nobody tested the ask *immediately after* `add`.

**Why this is a defect, not new behaviour:** `IFactsRefreshRequests`'s docstring says a request "is queued, never run on the caller's thread" and `UNKNOWN_BOT` means "No stored bot has that id, or its venue is not enabled" (`i_facts_refresh_requests.py`). The bot *is* stored; the verdict is wrong because it is judged against a copy that lags the store. The gate was green because every test of `request` seeds `known` through a step first.

## Fix
Not done: the owner has not answered (the incident's investigation is a design task, [`EPIC-047K`](../../epics/EPIC-047_vps_bots_tab/incomplete/EPIC-047K_design_the_vps_tab_shows_the_hosts_refresh_queue.md)). The mechanism-level repair proposed there (decision record D1): `request` must not judge against a copy the worker alone refreshes. It asks `IBotReadRefresh.targets()` (a store read, no exchange) when the id is not in `known`, or queues the id unjudged and lets the worker answer at its step. Not a retry in the tab, which would hide the same lag for every other caller of the verb (the CLI `bot refresh-facts` included).

## Regression test
Not written. It must be a unit test over the real `FactsRefresher` with a source whose `targets()` gains a bot *between* two steps and no step in between: `request(new_bot)` must be `QUEUED`, red today with `UNKNOWN_BOT`.

## Verification
Not run. To prove the cause on the host (the owner): `sudo journalctl -u sew-run --since "14:48" | grep -iE "uc6bf3|vps-refresh"` shows the audit lines `refresh-facts on uc6bf3 -> refused` at the same seconds as the desktop log.

## Suggested next steps
Owner's answer to the questions in [the decision record](../../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) §4, then fix under `fix-bug-rule.md` (this is a FIX). The ~2 minute wait for the Connect step to complete is **not** this defect: it is how the asked round is ordered and paced (a DEV, recorded in the same decision, D2).
