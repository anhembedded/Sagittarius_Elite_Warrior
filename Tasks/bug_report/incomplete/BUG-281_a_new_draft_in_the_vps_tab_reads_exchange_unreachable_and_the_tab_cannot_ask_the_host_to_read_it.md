# BUG-281 — A bot added to the VPS stays at "Spot Mainnet: Not connected · exchange unreachable" in the VPS tab, and the tab has no way to ask the host to read it

- **Reported:** 2026-12-19 (the owner, screenshots and a desktop log pasted in chat, on the first live use of Add to VPS against a real host)
- **Severity:** 🟡 P2 — a bot just added to the VPS cannot finish its Connect step from the tab, so the Plan stays locked and Start waits; the message blames the exchange although the host never tried to reach it. No order, position or money is touched; the workaround is one command on the host.
- **Status:** Open
- **Board:** The VPS tab shows a freshly added DRAFT as "Not connected: exchange unreachable" and Retry changes nothing, because the host has not published that bot's exchange facts and the tab sends no request to read them; the words name the wrong cause.
- **Context:** Use case [`SPEC-018`](../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) → `bots` (`adapters/remote_host/remote_connection.py` → `connection_of`, `adapters/remote_host/remote_requests.py` → `request_of`, `contracts/connect_failure_words.py`) → `operations` (the host's `refresh-facts` verb, `application/vps_facts_refresher.py`)
- **Environment:** the owner's Windows desktop at `5c92b964` and the real VPS host at `7488f3a5` (Ubuntu 24.04, `sew-run` serving, Spot and Futures mainnet keys saved, no bot ever started on it). Read against `master-warrior` at `de8a74b4`.

## Reproduction
Observed once. Steps: connect the VPS tab; in the Bots tab save a Grid bot on Spot Mainnet (lower, upper and capital left empty); Bots → Add to VPS host…; open the VPS tab and select the bot. Expected: the bot's Connect step completes, or the tab says the host has not read the bot yet and offers a way to ask. Actual: the strip and the chart say `Spot Mainnet: Not connected · exchange unreachable`, Readiness shows `Connect: 1 thing left`, `Design` and `Run` wait for Connect, and Bots → Retry venue account (and Refresh exchange check) change nothing. Frequency: not tried a second time. Not yet established: whether the same happens for a bot that was added with its parameters filled.

## Symptom
The desktop log when the tab was shown: `[add-to-vps] host created bot q4ndgx`, then `Background failure, shown in the 'bots' message bar: bots.connect.spot_mainnet`, again after a retry. The VPS side, `M bot show q4ndgx`: `State DRAFT … Ladder: The parameters make no ladder yet: lower is missing`. The host's journal for the same half hour holds no `ERROR`, no `[vps-refresh]` line and no refresh at all; the only `WARNING` is one `[clock-skew]` reading of +703 ms (the host's NTP offset was +0.7 ms, and eight later readings of the same measure were +33 ms, so it is a separate, unexplained single reading, not this bug). The desktop's own banner says "It stopped while reading the facts the host publishes."

## Root cause
Established by reading the code at `master-warrior` `de8a74b4`; not yet proved by a run:
1. `remote_connection.py` → `connection_of` answers the Connect step from three of the host's published reads (the bot's exchange facts, the planner's inputs, the symbol's rules). When one is missing it returns `ConnectFailure(source, ConnectionFailureKind.NETWORK, "the facts the host publishes")` (`_not_published`).
2. `connect_failure_words.py` words `ConnectionFailureKind.NETWORK` as "exchange unreachable". So "nothing published yet" reads as a network failure. The detail "the facts the host publishes" is behind Details… only.
3. The host reads a bot's facts at Start or Resume, on a schedule only for bots with exposure (`vps_facts_refresher.py` → `_sync` creates a schedule slot only for targets with `exposure`), and when asked (`asked` jobs, the verb `bot refresh-facts <id>`, `RefreshFactsVerb`). A fresh DRAFT has no exposure, so nothing reads it.
4. The tab never asks: nothing under `adapters/remote_host/` or `shell/vps_link/` mentions refresh, and `request_of` has no case that produces `HostControlAction.REFRESH_FACTS`. The verb's own docstring calls it "the Bots tab's Refresh exchange and Refresh fills", and the 2026-10-27 record D4 promises "one on-demand refresh from the tab"; that part is not wired. Retry venue account therefore re-reads the same unpublished files.
Not yet established: that `M bot refresh-facts q4ndgx` makes the tab turn Connected (the owner has not reported its result); whether a refresh of a never-started DRAFT is accepted by the host's weight and venue rules.

## Fix
Pending. Two parts, at the mechanism: (a) the tab's Refresh exchange check and Retry venue account (and the first read of a newly listed bot) send the host's `refresh-facts` and show the host's own answer; (b) a connect failure that means "the host has not published this yet" gets its own words and kind, not the network's.

## Regression test
Pending: over a fake host with a DRAFT that has no published facts, the VPS tab (1) says the host has not read the bot yet, never "exchange unreachable"; (2) its Retry sends one `refresh-facts` and the Connect step completes after the host publishes; (3) still opens no connection to the exchange (`test_the_vps_tab_opens_no_connection_to_the_exchange.py`).

## Verification
Not run.

## Suggested next steps
Ask the owner to run `M bot refresh-facts q4ndgx` on the host and report the host's sentence and whether the tab turns Connected: it proves item 3 and gives the workaround. Then fix both parts together with [EPIC-047I](../../epics/EPIC-047_vps_bots_tab/incomplete/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md)'s design, since a bot created in the VPS tab hits the same wait.
