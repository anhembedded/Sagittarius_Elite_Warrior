# BOT-239 — The Connect line says when the account was read

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Low — one string on one line; the choice of a time over an age is settled below.
**Readiness:** Ready — the problem, the line, the test and the guard are known; the owner accepted the decision record that lists it.
**Board:** The Connect line ends with the date and time the account was read ("… · key can trade · read 2026-12-19 19:13:28"), so a figure the host read earlier no longer looks live (E1 of the 2026-12-19 venue-account decision).
**Source:** the owner, 2026-12-19, after the line "Spot Mainnet: Connected · 140.33 USDT available" stayed through a balance change; accepted with *"duyệt hết làm đi"* ([decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md), child E1).
**Risk:** 🟢 — text of one view; no read, no weight, no order.
**Complexity:** S — one function and its tests.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** None.

---

## 1. Context and problem

### 1.1 Context
`connection_of` carries the host's `read_at` into `VenueAccountSnapshot`, "so the screen shows the account's real age" (`remote_connection.py` module docstring), but `connected_view` never wrote it. The top bar's "facts updated 14 s ago" is the age of the host's file, not of the account read.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause |
| :--- | :--- | :--- |
| PRB-6 | A figure read earlier looks live | `connect_view.py` → `connected_view` writes the balance and the key words, not `read_at` (decision record §2, PRB-6) |

### 1.4 Scope
- **In scope:** `connected_view` and its tests; the SPEC example line.
- **Out of scope:** how often the account is read (E4), the command to read now (E6).
- **Invariants:** the sentence before the new part is unchanged; the time is written by the app's formatter (`test_no_ui_code_formats_a_number_or_a_time_itself`).

## 3. Acceptance criteria
- [x] 1. The connected line ends with " · read <time>", the time written as a table's time cell is.
- [x] 2. Two different `read_at` give two different lines.
- [x] 3. The Futures and Spot sentences keep their start, pinned.

## 4. Approach
A **time**, not an age ("read 2 min ago"): the line is drawn once, and an age would go stale on screen and so lie; a time never does. The view stays pure (no clock to inject).

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1, 2 | `test_the_line_says_when_the_account_was_read` | unit | red without the new words, green with | with ` · {_read_words(snapshot)}` removed the test failed; restored, it passes | Passed |
| 3 | `test_a_spot_account_is_available_as_it_always_said`, `test_a_futures_account_is_available_as_margin` | unit | green | `tests/unit/modules/bots/ui/bots_screen/` and `tests/unit/architecture`: 1 formatter-guard failure on the first draft (a raw `%H:%M:%S`), fixed by `write_value`; the rerun of the three touched files and the guard: 25 passed | Passed |

## 7. Docs touched
`Docs/SPEC/SPEC-014_run_a_grid_bot.md` (the example line). No design change in `Docs/MODULES/bots/`: no component, port, edge or timing moves.

## Implementation notes
The first draft wrote the time with `%H:%M:%S` in the view and the formatter guard refused it; `write_value(ColumnKind.TIMESTAMP, …)` writes it in the display zone, with the date, which is also right for a figure that is days old. Not verified on a real host or screen.
