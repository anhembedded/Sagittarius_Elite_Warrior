# ADR — The VPS Bots tab creates and edits a bot itself, from the facts the host publishes

**Epic:** [EPIC-047](README.md)
**Date:** 2026-12-19
**Status:** Accepted — D1 and D3 are the owner's; D2 restates a rule that does not change. Nothing here sets a threshold on orders, positions or money.
**Decided by:** the owner, in chat on 2026-12-19, after the first live connection of the tab to a real host (quoted in §1).
**Supersedes / superseded by (optional):** Partly supersedes D6 of [the 2026-10-27 record](DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md): the sentence "a plan is designed in the Bots tab and sent with Add to VPS". The rest of that D6 (the Backtest workbench is not offered in the VPS tab) is not touched.

| Label | Meaning |
| :--- | :--- |
| ✅ Established | confirmed on the real host or tree named beside it |
| 🟢 User decision | decided by the user; quoted verbatim, then translated |
| ❓ Open | the owner decides, or a first step answers; blocks the named phase |

## 1. Context

**What the owner met (✅, 2026-12-19).** The tab connected to the real host (`connected · facts updated 1 s ago`). The owner then tried to make a bot in the VPS tab and found `New bot…`, `Save bot` and `Save and start` greyed out, and `Add to VPS host…` greyed out as well. This is by design, not a fault: [`SPEC-018`](../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) §5 says "Add to VPS is done from the Bots tab: this tab already shows the host's bots", and D6 of the 2026-10-27 record decided that a plan is designed in the Bots tab and sent with Add to VPS, because the VPS tab reads no symbol list from the exchange. D6 was a default the owner could veto; its question O2 of that record ("Is D6 acceptable: no symbol change and no backtest in the VPS tab in v1?") is the one this record answers for the first half.

**The owner's words, once:** *"tui muốn VSP là serve á, còn UI là client, vậy khi kết nối được rùi thì UI phải làm được mấy việc đó chứ nhỉ?"* ("I want the VPS to be the server and the UI the client, so once connected the UI should be able to do those things, no?") and, asked to record it: *"ghi lại quyết định đi, chưa viết code, sau đó thêm task cho epic"* ("record the decision, no code yet, then add a task to the epic").

**What the host publishes today (✅, observed).** The `hello` line the real host sent on 2026-12-19 (build `7488f3a5`, protocol `sew.link/1`) lists these wire roots, among others: `sew.exchange-facts/1`, `sew.venue-choices/1`, `sew.candle-window/1`, `sew.planner-market/1`, `sew.plan-risk-read/1`, `sew.market-data-document/1`. So data for a symbol list, filters, candles and planner inputs already crosses the bridge. **What is not established:** whether the Bots tab's `New bot` editor and its helpers (`Suggest from ATR`, `Suggest from Bollinger`, `Fit levels`) can be fed from those roots without a connection to Binance. Nobody has read that code for this purpose; it is the first step of the delivery task.

## 2. Decisions
| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | **The VPS Bots tab creates and edits a bot itself:** `New bot…`, `Save bot` and `Save and start` work in the VPS tab, and the bot is created on the host through the host's own gate. The sentence of D6 that sends designing to the Bots tab no longer holds. | Accepted | 🟢 User decision (quoted in §1) | Two children: [EPIC-047I](incomplete/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md) (design) and [EPIC-047J](incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) (execution). Add to VPS host… from the Bots tab is not removed by this record. |
| D2 | **The rule of 2026-10-27 D1 is unchanged:** the VPS tab opens no connection to Binance, signed or public. A bot designed in the VPS tab reads only what the host publishes; offline it is read-only and never falls back to Binance (D5 of that record). The import guard (baseline 0) and the zero-call test keep holding. | Accepted | ✅ the owner's earlier rule, restated; no change | The delivery task must add what the host does not yet publish for the editor, on the host side, under the weight ceiling of D4 of that record. |
| D3 | **The work is recorded and queued, not started.** No code is written now. The owner starts EPIC-047I when they choose. | Accepted | 🟢 User decision (quoted in §1) | EPIC-047I and EPIC-047J are created as 🔵 Planned, not started. |

## 3. Alternatives considered
| Option | Idea | Verdict |
| :--- | :--- | :--- |
| A. Keep D6 as it is | Design in the Bots tab, send with Add to VPS | Works today and stays available; the owner chose to go further, so it is the status quo, not the target. |
| B. The VPS tab designs from host-published facts | The editor reads the roots the host already sends (and any the delivery task adds), the bot is created through the host's gate | Chosen (D1). Keeps the server/client split the owner wants: the host holds the data and decides, the desktop shows and asks. Pattern: thin client over a server that owns the state; the existing `add` verb of the host's door is the write path. |
| C. The VPS tab fetches the symbol list from Binance for design only | Smallest build | Rejected: it breaks the owner's own rule D1 of 2026-10-27. |

## 4. Open questions
| # | Question | Blocks | Asked on |
| :-- | :--- | :--- | :--- |
| O1 | Should EPIC-047I wait until the owner has run row 11 of `headless_runbook.md` §14.6 (Add to VPS on a real host), so the new work is not built on an unproven path? The coordinator recommends yes; the owner has not answered. | the start of 047I | 2026-12-19 |
| O2 | Which actions does version one cover: create, edit a DRAFT, edit a PAUSED bot, delete, `Suggest from ATR/Bollinger`, `Fit levels`? The first step of 047I reads what the editor needs and proposes the cut. | 047I's design | 2026-12-19 |
| O3 | Does the Backtest workbench stay desktop-only? The owner has not spoken about it; D6's other half stands until they do. | nothing now | 2026-12-19 |

## 5. Implementation evidence
| Decision | Delivery task | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1 | [EPIC-047I](incomplete/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md), then [EPIC-047J](incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) | Not started | Not yet verified |
| D2 | EPIC-047J (the guard and the zero-call test must still pass) | Not started | Not yet verified |
| D3 | this record | In place | the task file and the epic's README row |
