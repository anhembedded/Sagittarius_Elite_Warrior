# BOT-246 — The VPS tab can ask the host to read now

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Medium — a command only one kind of tab has, whose answer arrives later through the host's files.
**Readiness:** Ready — the decision record's E6 (UI half) and [PRO-020](../proposal/PRO-020.md), whose option it is.
**Board:** Bots → Sync from host, the VPS tab's command, asks the host to read the selected bot's venue account now and reads what the host published again after 6 s and 20 s; grey with the reason in this computer's Bots tab and while the host is unreachable (E6, UI half, of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19: *"có nút update tức thời ko?"* and *"phải có cái nút kích hoạt lệnh update tất cả"* (is there a button to update at once; there must be a button that triggers the update), accepted with *"duyệt hết làm đi"* and *"ok"* ([decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md), E6).
**Risk:** 🟢 — a read-only verb the host already has (`refresh-facts`, one ask per 30 s per bot), inside the ceiling.
**Complexity:** M — a command, its availability, a query field, a step method, four test files.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** `BOT-245` (the host brings the account read forward when asked).

---

## 1. Context and problem
The line "Spot Mainnet: Connected · 140.33 USDT available" followed the exchange only when the host happened to read, and the person had no way to ask. `BOT-241` made the host read the account on a cadence and `BOT-239` shows when; this is the way to ask.

## 3. Acceptance criteria
- [x] 1. Bots → Sync from host exists as one command (`bots.bots.refresh_from_host`), grey with the reason in the Bots tab, grey with "Select a bot first" with no selection, on in the VPS tab for a selected bot while the host is reachable, grey with the host line's words otherwise.
- [x] 2. Pressing it sends the host's `refresh-facts` even for a bot the host has published (`GetVenueConnectionQuery.ask_host_to_read`), and the ordinary Connect read never does.
- [x] 3. The step reads what the host published again after `FOLLOW_UP_MS` (6 s, 20 s), so the line moves without waiting for the minute's tick.
- [x] 4. The command is classified in the parity table as the host's `refresh-facts`.

## 4. Approach
`CommandAvailability` (reason and a `changed` signal) is one more attribute of the view model, not another setter on it (it was at the public-method limit). The remote dispatcher asks the host when the query says so or the host has not read the bot, and carries the host's words only in an answer that can carry them (`HostNotRead`). **The name.** The command is "Sync from host", not "Refresh from host" (PRO-020's words): every letter of the latter was another Bots-menu command's access key, and the Engine refuses a menu command with no unique key. **Not done:** the host's reply ("queued", "already fresh") is not shown to the person; the line is the answer.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `test_bots_sync_from_host.py` (availability tests) | unit | grey in the Bots tab with the reason, with no selection, with the host down; on once selected and reachable | passed | Passed |
| 2 | `test_the_vps_tab_asks_the_host_to_read_when_the_person_asks.py`; `test_bots_sync_from_host.py` | unit over the bridge | `refresh-facts` sent for a published bot only when asked | with `ask_host_to_read` ignored the bridge test failed; with the flag not passed by the step the screen test failed | Passed |
| 3 | `test_pressing_it_asks_the_host_to_read_and_reads_what_it_published_again` | unit | three reads: asked, then two plain | passed (delays shortened by the test) | Passed |
| 4 | `test_the_bots_tab_and_the_host_stay_in_step.py` | architecture | the command is classified | passed after the row | Passed |

**Not verified:** a real host and screen (runbook §14 row 19). The 6 s and 20 s are estimates of the host's asked round; if the host takes longer the next tick (60 s) shows it.

## 7. Docs touched
`Docs/MODULES/bots/07-deployment.md`, `Docs/OPERATIONS/headless_runbook.md` §14 row 19; the decision record's E6 row.

## Implementation notes
The first draft of the remote dispatcher did `replace(answer, host_said=…)` on any answer; the bridge test caught it (`ConnectFailure` has no such field). The test file of the host refresh was at the 400-line ceiling, so its planner double moved to `planner_via_dispatcher.py`.
