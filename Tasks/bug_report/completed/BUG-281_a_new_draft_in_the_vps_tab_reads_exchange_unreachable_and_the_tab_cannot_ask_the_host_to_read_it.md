# BUG-281 — A bot added to the VPS stays at "Spot Mainnet: Not connected · exchange unreachable" in the VPS tab, and the tab has no way to ask the host to read it

- **Reported:** 2026-12-19 (the owner, screenshots and a desktop log pasted in chat, on the first live use of Add to VPS against a real host)
- **Severity:** 🟡 P2 — a bot just added to the VPS cannot finish its Connect step from the tab, so the Plan stays locked and Start waits; the message blames the exchange although the host never tried to reach it. No order, position or money is touched; the workaround is one command on the host.
- **Status:** ✅ Fixed (2026-12-19)
- **Board:** Root cause: the Connect step's read of a bot the host never read was worded as a `NETWORK` failure ("exchange unreachable") and the tab never sent the host's `refresh-facts`; a host holding only DRAFTs also never published the symbol rules, which only the static read of a venue with an exposed bot writes. Fix: a distinct `HostNotRead` answer, worded with its remedy, the dispatcher asks the host to read and shows its sentence, and an asked bot brings its venue's static read forward.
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
Established by reading `master-warrior` `de8a74b4`, fixed on `claude/bug-281-vps-tab-refresh-facts`:
1. `remote_connection.py` → `connection_of` answers `HostNotRead` (`bots/contracts/host_not_read.py`) where it answered `NETWORK`. It is its own type, not a `ConnectionFailureKind` member: that vocabulary names what an exchange did, and a new member would have grown six trading tables (labels, exit codes, preflight causes) for a failure no exchange read produces.
2. `RemoteCommandDispatcher` answers a `GetVenueConnectionQuery` that is `HostNotRead`, on a connected link, by sending `refresh-facts` for the first bot of that venue and symbol (`remote_requests.py` → `refresh_request_of`) and puts the host's own sentence in `HostNotRead.host_said`. The Connect step's first read, Retry and 60 s timer all pass there; the tab opens no connection to the exchange.
3. `connect_failure_words.py` words it ("the host has not read this bot yet", with Retry); `ConnectStep` shows it as a failed Connect with the same Retry.
4. The open question "does the host accept a DRAFT" is answered by the code: `ExchangeBotReadRefresh.targets` lists every stored bot of an enabled venue, and `FactsRefresher.request` and `_candidate` serve it. What was missing was the symbol rules: `refresh_static` is their only writer and `_sync` schedules it only for a venue with an exposed bot, so a host holding only DRAFTs would stay "not read" after a refresh. `FactsRefresher._ask_for_the_rules` brings the venue's static read forward when a bot is asked for.

## Regression test
- `tests/unit/shell/vps_link/test_the_vps_tab_asks_the_host_to_read_a_bot_it_has_no_facts_for.py` over the real bridge session and dispatcher: the unread DRAFT sends one `refresh-facts`, the answer carries the host's sentence (queued, already fresh, off, unknown bot) and never says unreachable, a published bot sends nothing, a down link asks nothing. Red before the fix: nothing reached the host's door and the strip read "exchange unreachable".
- `tests/unit/shell/vps_link/test_the_vps_screen_is_the_bots_screen_on_the_host.py` → the same through the real Connect step and identity strip.
- `tests/unit/modules/operations/vps_feed/test_an_asked_for_refresh.py` → a host holding only a DRAFT reads the venue's static info once when the draft is asked for (red before: zero static reads).
- `test_the_vps_tab_opens_no_connection_to_the_exchange.py` stays green unchanged.

## Verification
Unit tests above and the architecture guards green locally; the full gate is GitHub Actions' run on the PR head. Not proved here: that the tab turns Connected on the owner's real VPS after the host reads the bot (needs the real host and its exchange read).

## Suggested next steps
Ask the owner to run `M bot refresh-facts q4ndgx` on the host and report the host's sentence and whether the tab turns Connected: it proves item 3 and gives the workaround. Then fix both parts together with [EPIC-047I](../../epics/EPIC-047_vps_bots_tab/incomplete/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md)'s design, since a bot created in the VPS tab hits the same wait.
