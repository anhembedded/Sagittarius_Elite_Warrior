# BOT-245 — An asked refresh brings the venue's account read forward

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Low — one line in the scheduler, the way the static read is already brought forward.
**Readiness:** Ready — the decision record's E6, host half.
**Board:** Asking the host to read a bot (`bot refresh-facts`, the Connect step's ask) also reads the venue's account now, not at its cadence: the person who asks gets a balance read just then (E6, host half, of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19 (PRO-020: a way to ask the host to read now); [decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md), child E6.
**Risk:** 🟢 — one routine read, inside the ceiling like any other; the verb already exists and is limited to one ask per 30 s per bot.
**Complexity:** S — one line and one test.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `BOT-241` (merged).

## 3. Acceptance criteria
- [x] 1. A request for a bot makes the account read of its venue due now (`FactsRefresher._take_requests`), paced by the ceiling like any read.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `test_an_asked_refresh_brings_the_venues_account_read_forward` | unit | a second account read within 30 s of the first, at a 120 s cadence | with the line removed the test failed; restored, `tests/unit/modules/operations` 747 passed | Passed |

## Implementation notes
This is the host's half of E6. **Not done: the menu command** ("Refresh from host" in the VPS tab's Bots menu): it needs the view model to know it stands for a remote host, an enabled state and its words, a preview, and the conformance suite; until it exists the verb `bot refresh-facts <id>` on the host, and the Connect step's own ask for a bot not read yet, are the ways to ask.
