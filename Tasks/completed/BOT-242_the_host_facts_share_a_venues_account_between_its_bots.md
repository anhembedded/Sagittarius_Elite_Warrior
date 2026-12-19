# BOT-242 — The host's facts share a venue's account between its bots

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Medium — a shared reading must never reach Start, Resume or an exit guard; the rest reuses `BoundedAgeReading`.
**Readiness:** Ready — the decision record lists it as E7; the mechanism and its rules already exist (`BOT-184`).
**Board:** The facts the host reads for the VPS tab take a venue's connection check and positions from one reading shared by its bots (30 s), so five bots cost 40 instead of 100 on Futures and 430 instead of 560 on Spot (E7 of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19: *"merge 781 rồi làm E7 luôn"* ([decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md), child E7).
**Risk:** 🟡 — it changes what the host's routine reads send to the exchange; it never touches the readers of Start, Resume or an exit guard.
**Complexity:** M — one decorator over two ports, one composition, a pinned figure lowered.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `BOT-241` (merged).

---

## 1. Context and problem

### 1.1 Context
Each bot's facts read began with the venue's `check_connection` (ping, time, balances; on Spot a ticker for each holding) and, on Futures, the venue's open positions. They are the venue's, and `BOT-240` measured them repeated for every bot: Futures facts 100 and Spot facts 560 for five bots on one symbol.

### 1.2 Problems (PRB-n)
| ID | Problem | Cause |
| :--- | :--- | :--- |
| PRB-2 | N bots on one account read the same balances and positions N times | the facts readers call `account_snapshot.check_connection()` and `open_positions()` per bot (`ExchangeFactsReader.read`, `FuturesFactsReader.read`) |

### 1.4 Scope
- **In scope:** `SharedAccountSnapshot` and `SharedAccountPorts` (`host_reads/shared_account_snapshot.py`); the host refresh's facts readers built over them (`host_facts_bindings.py`); the pinned figures of `BOT-240`'s test lowered.
- **Out of scope:** the symbol's reads (E5), the history read (E5), the fee (E5), the command (E6); any change to the readers of Start, Resume or an exit guard.
- **Invariants:** a read that confirms something never comes from a shared reading (`bounded_age_reading.py`): the container's own facts readers stay unshared; an `EXIT_GUARD` positions read passes to the inner port untouched; a failed check is not kept; no figure on the tab is older than the bound (30 s) beyond what it was.

## 3. Acceptance criteria
- [x] 1. Five bots of one venue cause one connection check and one positions read within the bound.
- [x] 2. A reading older than the bound is read again; a failed check is read again for the next bot; an `EXIT_GUARD` read is never served from the reading.
- [x] 3. Start and Resume read through the container's own, unshared readers (pinned by a wiring test, review round 1, S2).
- [x] 4. `BOT-240`'s pinned figures fall to what is now measured: Futures facts 100 to 40, Spot facts 560 to 430; the test compares `==`.

## 4. Approach
`SharedAccountSnapshot` decorates `IAccountSnapshot` with two `BoundedAgeReading`s; `SharedAccountPorts` hands the host's facts readers the venue's ports with that snapshot in place of the real one. The 30 s bound is the host's rounds spread over its 120 s interval (five bots are 24 s apart), and the tab is no more than 30 s older than a read of its own would have been. **Alternative rejected:** wrapping the container's `IAccountSnapshot` for everyone, which would serve Start and Resume from a shared reading.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1, 2 | `test_a_venues_account_is_read_once_for_the_bots_of_the_host_refresh.py` (5 tests) | unit | one check and one positions read for five bots; again after the bound; a failure not kept; guards unshared; each venue its own reading | with `check_connection` reading the inner port directly 3 of them failed; restored, 5 passed | Passed |
| 4 | `test_five_bots_on_one_symbol_cost_exactly_the_pinned_weight` (6 cases) | integration | Futures facts 40, planner 125; Spot facts 430, planner 140; fills 0 | measured by the fake exchange; `==` | Passed |
| 3 | `test_start_and_resume_read_the_account_each_time_while_the_host_refresh_shares_it` (Futures, Spot) | integration | three bots read through the container's `IVenueFacts` cost three account requests; through the host refresh at most one | with the container's facts readers built over the shared ports the test failed on both venues; restored, passed | Passed |
| 2 | `test_an_empty_positions_read_the_check_contradicts_is_not_kept` and its sibling | unit | an empty positions read the check contradicts is read again; one it does not contradict is kept | review round 1, S1 | Passed |

## 7. Docs touched
`Docs/MODULES/bots/05-building-blocks.md` and `07-deployment.md` (the shared account of the host's facts).

## Implementation notes
- The remaining cost of a Futures bot's facts is its symbol's (`symbolConfig`, `leverageBracket`, `openOrders`, `openAlgoOrders`, 8 a bot); of a Spot bot's, `openOrders` 6 and the earlier-runs history 80 (`allOrders` and `myTrades` twice each): the symbol's and the history are E5's.
- **Not in `capabilities.md`.** The catalogue scans `src/support`, `src/core` and `src/shell` only (`CAPABILITY_ROOTS` in `scripts/render_capability_index.py`), and `BoundedAgeReading` lives in `bots`; a `Capability:` block there would not render. Listing it means giving it a shared home or widening the scan: a follow-up, not done here.
- **What the tab shows.** A bot's account part is up to 30 s older than its `read_at`, and an order or a fill does not drop the reading; an empty positions read that the check contradicts is not kept (round 1, S1). The class assumes one reading worker, as the refresher has (N1).
- The account job of `BOT-241` still reads `check_connection` directly, so a cadence read does not warm this reading; the two reads are 60 or 120 s apart and each is cheap.
