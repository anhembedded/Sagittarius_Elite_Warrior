# BUG-282 — The host refuses `refresh-facts` for a bot it has just created ("no bot has that id") until its refresher's next step

- **Reported:** 2026-12-20 (the owner, desktop log pasted in chat, on creating `MAIN_NET_ETH` with New bot in the VPS tab)
- **Severity:** 🟢 P3 — the first one or two asks of the Connect step are refused with a sentence that says the bot does not exist, then the next ask is accepted. No order, position or money is touched; the cost is a misleading banner for seconds and a delayed start of the host's read.
- **Status:** Fixed (2026-12-20)
- **Board:** The host's `refresh-facts` judged a bot against the refresher's stale `State.known` copy, refusing newly created bots as unknown until the worker's next step. Fixed by asking `IBotReadRefresh.targets()` (store read, no exchange) outside `_state.lock` when the id is missing from `known`, then queueing and waking the worker.
- **Context:** [`SPEC-018`](../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) and [`EPIC-047J`](../../epics/EPIC-047_vps_bots_tab/incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) CR-6 (a new bot's Connect step completes) → `operations` (`application/vps_facts_refresher.py`, `application/facts_refreshing.py`) with `bots` (`adapters/remote_host/remote_command_dispatcher.py`)
- **Environment:** the owner's Windows desktop and the real VPS host (Futures Mainnet, bot `uc6bf3`). Code read at `master-warrior` `a7496d6f`.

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

The host's journal for the same seconds (host `nathan-vps`, local time UTC+7, pasted by the owner through the coordinator; the desktop's clock reads about 4 s ahead of the host's):

```
14:48:25.519 [Bots.Lifecycle] Created bot uc6bf3 (grid, ETHUSDT, futures_mainnet, DRAFT)
14:48:25.519 [Control] add on new-bot -> executed
14:48:26.515 refresh-facts uc6bf3 -> refused (no bot has that id on an enabled venue)
14:48:29.519 refresh-facts uc6bf3 -> refused (same words)
14:48:51.526 refresh-facts uc6bf3 -> executed (QUEUED)
```

The host's own sentence for the refusal is `no bot has that id on an enabled venue (see `bot list`)` (`refresh_facts_outcome.py` → `refresh_outcome`), shown in the banner beside "the host has not read this bot yet".

## Root cause
Established by reading the code at `master-warrior` `a7496d6f` and confirmed by the host's journal (above):
1. `vps_facts_refresher.py:127` — `FactsRefresher.request` answers `UNKNOWN_BOT` when `bot_id not in self._state.known`.
2. `known` is written in one place only, `FactsRefresher._sync` (`:160-161`), which `step()` calls (`:153`) on the worker. `request` runs on the control poller's thread (class docstring, "Threads") and never reads the bot list itself.
3. `add` does not wake the worker: the only wake wired is `RefreshWake.set`, passed as `FactsRefresher`'s `wake` and called from `request` after a bot is queued (`vps_feed_bindings.py:172`, `vps_facts_refresher.py:139`); `AddBotForHostCommand` runs in `bot_host_command_executor.py` and touches no refresher.
4. So a bot stays unknown for as long as the worker takes to reach its next step: at most `IDLE_S` = 5 s of sleep (`vps_refresh_work.py:25`, `facts_refreshing.py:79-82`) **plus** whatever read is in flight (a candle sync of several timeframes, an account read; each is a network call). **What the journal proves:** the refresher did not know the bot 1.0 s and 4.0 s after it was stored, so the lag is at least 4 s; the next ask came 26 s after the add (the tab did not ask between :29 and :51) and was accepted, so the lag is **between 4 s and 26 s**. How soon the worker's step ran is not in the journal: no line says when the refresher first listed `uc6bf3`.
5. The Connect step asks at once after creating the bot (`RemoteCommandDispatcher._asking_the_host_to_read`, `remote_command_dispatcher.py:129`), so the race is the normal path of New bot, not a rare one. `BUG-281` added the ask; `EPIC-047J` CR-6 promised a tab-created bot takes that path; nobody tested the ask *immediately after* `add`.

**Why this is a defect, not new behaviour:** `IFactsRefreshRequests`'s docstring says a request "is queued, never run on the caller's thread" and `UNKNOWN_BOT` means "No stored bot has that id, or its venue is not enabled" (`i_facts_refresh_requests.py`). The bot *is* stored; the verdict is wrong because it is judged against a copy that lags the store. The gate was green because every test of `request` seeds `known` through a step first.

## Fix
Fixed in `src/modules/operations/application/vps_facts_refresher.py` (`FactsRefresher.request`, per [decision record](../../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) D1). When `bot_id` is not in `self._state.known`, `request` releases `self._state.lock`, queries `self._source.targets()` (a store read, never the exchange), returns `UNKNOWN_BOT` only if the id is absent from the store too, and otherwise re-acquires the lock to queue the request and wake the worker. The worker's `_sync` remains the sole writer of `self._state.known`.

## Regression test
`tests/unit/modules/operations/vps_feed/test_a_new_bot_is_asked_for_before_the_worker_steps.py` — confirmed **red** before the fix (`UNKNOWN_BOT` instead of `QUEUED`) and **green** after. Covers both a newly stored bot queued and waking the worker without hitting the exchange on the caller's thread, and a truly unknown bot still refused without waking the worker.

## Verification
- Regression test: red before fix (`1 failed, 1 passed`), green after fix.
- `tests/unit/modules/operations/vps_feed`: 62 passed (1 unrelated Windows POSIX-mode assertion in `test_the_venue_symbols_file.py`: `0o666 != 0o600`). Run with `--noconftest` on Windows because `tests/unit/network_block.py:98` references POSIX-only `socket.socket.sendmsg`.
- `ruff check` and `ruff format --check`: passed.

## Suggested next steps
None for BUG-282 (fixed on `fix/bug-282-refresh-facts-unknown-bot`). The ~2 minute wait for the Connect step to complete is **not** this defect: it is how the asked round is ordered and paced (a DEV, recorded in [the decision record](../../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) D2).
