# BOT-243 — The host reads a symbol's planner inputs once for the bots that trade it

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Low — the query already depends on a venue and a symbol only; the mechanism is the bots' own shared reading.
**Readiness:** Ready — the decision record lists it as E5 (first half); PRB-3 is measured.
**Board:** The host's planner read for the VPS tab asks the exchange once per (venue, symbol) for 30 s, whatever the number of bots on it: five bots on one symbol weigh 27 instead of 125 on Futures and 50 instead of 140 on Spot (E5a of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19, accepting the [decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md) ("duyệt hết làm đi"); child E5, first half.
**Risk:** 🟢 — host refresh only; the planner of the Bots tab, Start and Resume is the dispatcher's own and unchanged.
**Complexity:** S — one class, one constructor argument, one pinned figure lowered.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `BOT-242` (merged).

---

## 1. Context and problem
`GetPlannerMarketQuery` takes a venue and a symbol and nothing of a bot (`BOT-238` PRB-3), yet the host asked the exchange for the fee, the price and the open orders for every bot: +25 a bot on Futures (20 of it the fee), +28 on Spot. Five bots on one symbol cost 125 and 140.

## 3. Acceptance criteria
- [x] 1. Bots of one (venue, symbol) share one reading of the planner's inputs while it is younger than 30 s; another symbol or venue has its own.
- [x] 2. An answer that says why it could not be read, and an exception, are not kept for the next bot.
- [x] 3. The pinned figures of `BOT-240`'s test fall with it: Futures planner 125 to 27, Spot planner 140 to 50; the planner and the fills are counted from their first read.

## 4. Approach
`SharedPlannerReads` holds one `BoundedAgeReading` per (venue, symbol) over the dispatcher's `GetPlannerMarketQuery`; `ExchangeBotReadRefresh._read_planner` asks it. Built in `host_facts_bindings.py` for the refresh only. **Not done here (E5b):** the fee held 24 h across symbols (a fee read is 20 per symbol), the symbol part of the facts (8 a bot on Futures), and the Spot earlier-runs history (80 of 86 a Spot bot).

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1, 2 | `test_a_symbols_planner_inputs_are_read_once_for_the_bots_that_trade_it.py` (5 tests) | unit | one question for five bots; each symbol and venue its own; again after the bound; a problem answer and an exception not kept | 5 passed; with the dispatcher asked directly the pinned test and the unit tests failed | Passed |
| 3 | `test_five_bots_on_one_symbol_cost_exactly_the_pinned_weight` (6 cases) | integration | Futures planner 27, Spot planner 50, fills 11 and 42 counted from the first read | the fake exchange | Passed |

## 7. Docs touched
`Docs/MODULES/bots/05-building-blocks.md`, `07-deployment.md`; the decision record's E5 row.

## Implementation notes
The pinned figures of the planner and the fills now include their first read, which makes the reading they share (the facts stay counted after the warm-up, which pays the venue's one-off modes). The first planner read of a venue also pays the one-off reads under it: Futures 27 = 25 (fee 20, `bookTicker` 2, `openOrders` 1, `openAlgoOrders` 1, `premiumIndex` 1) + `exchangeInfo` 1 + `time` 1; Spot 50 = 28 (account 20 for the fee, `bookTicker` 2, `openOrders` 6) + `exchangeInfo` 20 + `ping` 1 + `time` 1. The fills' 11 and 42 are one cold read (Futures `allOrders` 5 + `allAlgoOrders` 5 + `time` 1; Spot `allOrders` 20 twice + `ping` + `time`), a steady state of 0 for the next bots: the figure now pins a cold round, not a steady state, and still fails if each bot read its own history.
- **Review round 1.** `read_at` of a planner figure is the moment the reading was asked of the exchange (`PlannerReading.read_at`), not the moment a bot took it (finding 1); a problem answer is not kept by raising a private exception from the read, so no bot is handed it (finding 2); the task now states the remainders (finding 3).
