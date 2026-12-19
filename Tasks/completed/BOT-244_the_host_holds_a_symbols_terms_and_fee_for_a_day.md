# BOT-244 — The host holds a symbol's terms and fee for a day

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Medium — a held fee must never reach a read that confirms a symbol's filters; the rest reuses `BoundedAgeReading`.
**Readiness:** Ready — the decision record lists it as E5b (D4: the fee held 24 h); the bots are usually on different symbols, where `BOT-243` shares nothing.
**Board:** The host's planner read holds a symbol's filters and fee for 24 h (the daily static read's cadence), on ports of its own, so a round over N symbols no longer asks the exchange for the fee N times (E5b-1 of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19: *"merge 783 rồi làm E5b luôn"* ([decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md), D4, child E5b).
**Risk:** 🟢 — host refresh only; `fresh_terms_for`, Start, Resume and the Bots tab read the venue's own terms.
**Complexity:** S — one decorator, one ports wrapper, one composition.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `BOT-243` (the planner reads' shared reading).

---

## 1. Context and problem
`BOT-243` shares the planner's inputs between bots of one symbol; bots usually sit on different symbols, where each symbol's planner read still asks for the fee: 20 of its 27 weight on Futures, the whole account on Spot. The fee moves with a tier or a discount and the symbol's filters with the exchange's daily info, which the host reads once a day (`STATIC_EVERY_S`).

## 3. Acceptance criteria
- [x] 1. `terms_for` is held per symbol for a day on the host's planner ports; a day later it is read again; a failed read is not kept.
- [x] 2. `fresh_terms_for` and every other read (price, funding, mark, brackets, setting, notional limit) are passed on unheld.
- [x] 3. The host's planner handler is built over those ports; the container's own planner and terms are unchanged.

## 4. Approach
`HeldOrderEntryTerms` decorates `IOrderEntryTerms` with one `BoundedAgeReading` per symbol (a day); `HeldTermsPorts` puts it into a venue's ports; `_build_bot_read_refresh` builds `GetPlannerMarketQueryHandler` over `HeldTermsPorts(SharedAccountPorts(...))` and hands it to `SharedPlannerReads`, which now takes the handler rather than the dispatcher. **Rejected:** holding the fee in the container's terms for every consumer, which would serve a start a day-old fee. **Not done (E5b-2):** the Spot earlier-runs history (`ReadEarlierRunsCommandHandler` discards the remembered history on purpose, for Start) and the symbol part of the facts.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1, 2 | `test_a_symbols_terms_are_held_for_a_day_for_the_host_planner.py` (5 tests) | unit | one read per symbol; again after a day; a failure not kept; `fresh_terms_for` and the price never held; the ports hold each venue's terms and pass the rest | 5 passed | Passed |
| 3 | `tests/unit/modules/bots/application/host_reads/`, `test_five_bots_on_one_symbol_cost_exactly_the_pinned_weight` | unit, integration | the refresh still reads the planner at ROUTINE; the pinned figures do not move (same symbol) | green; the figures 27 and 50 stand | Passed |

**Not measured:** the saving over N symbols across rounds, since the integration world has no clock to move a day (the unit tests move one). It is the fee: 20 of 27 on Futures.

## 7. Docs touched
`Docs/MODULES/bots/05-building-blocks.md`, `07-deployment.md`; the decision record's E5 row.

## Implementation notes
The planner handler of the refresh is a second instance of `GetPlannerMarketQueryHandler` over the host's ports; the dispatcher's own is untouched.
