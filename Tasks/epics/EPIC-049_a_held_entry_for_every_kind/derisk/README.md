# De-risk — EPIC-049 A held entry for every kind

| Field | Value |
| :--- | :--- |
| Document type | De-risk: throwaway experiments that confirm or overturn the provisional decisions |
| Epic | EPIC-049 — a bot whose trigger is a limit holds its entry as an order on the exchange |
| Version | 0.2 (Complete: all ten rows have a verdict; two parts stay unproven, named per row) |
| Status | **All ten rows ran on 2026-12-20** on the Spot testnet and the Futures testnet (plus public and read-only mainnet reads for R1 and R3); no order of any kind was sent to a mainnet venue. Parts not proven are named in each row's verdict |
| Inputs | [charter](../charter/README.md) v0.1 · code at `b87f2b3` |
| Next step | The owner answers O5b (may the Spot slice that places orders, 049D and 049E, be built) and confirms the two readings of D19 and D23; the decision record's §1a lists what the verdicts add |

**Revision history**

| Version | Date | Description |
| :--- | :--- | :--- |
| 0.1 | 2026-12-20 | the ten rows, their questions and what each needs |
| 0.2 | 2026-12-20 | task 049B ran the ten rows; a verdict, effect and file per row |

---

## What the owner must create (O4: the owner said on 2026-12-20 "tui sẽ tao key test net", "I will create testnet keys")
1. **A Spot-testnet key pair** and **a Futures-testnet key pair**, one per venue under test (`TradingVenue.SPOT_TESTNET`, `TradingVenue.FUTURES_TESTNET`), enrolled the way a mainnet key is, with no withdrawal permission, and funded with the testnets' play money (the testnets' own faucet process is ⚠️ not verified here).
2. Nothing on mainnet is needed for the rows marked *no order*; the rows marked *places an order* need either the testnet keys or, if the owner picks the alternative of O4, a few orders of the venue's **minimum notional** on mainnet at prices far from the market that cannot fill (the fill rows R4–R6 then stay unproven).
3. The first mainnet bot that holds an entry is the owner's decision after R1–R10 have verdicts; it uses a small capital.

## Summary
| ID | Question (short) | Needs | Verdict | Effect | File |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R1 | Does the account accept a resting `LIMIT` `GTC` entry, on each venue, side and position mode (one-way and hedge), **and at the distance of the owner's case (a limit far from the market: the percent-price, price-band and notional filters)?** Use the order test endpoint (`IOrderSubmission.validate`, `order-dry-run`): it creates nothing | no order; mainnet keys suffice | Confirmed (testnets); mainnet account unproven | D6: a Spot buy limit below 0.5 x the 5-minute average is refused (`PERCENT_PRICE_BY_SIDE`), the owner's trigger (0.868 x market) is inside; D5 stands | [R1](R1_the_account_accepts_a_distant_resting_limit.md) |
| R2 | Place → status by client id → cancel → status: what `find_order` answers (`NEW`, then `CANCELED` with executed 0)? Does a resend with the same id create a second order or fail as a duplicate — while the first is open, and after it ended, when the id may be reusable? Which price filter refuses a distant limit? How long does a cancelled order stay readable? | places an order | Confirmed, with a refinement | D7's gate is met: a resend while open is refused (`-2010` Spot, `-4116` Futures); an id is reusable once its order ended, so a resend waits for `sent_at` + recvWindow + margin and a second `None` read; a duplicate answer adopts the first order | [R2](R2_place_status_cancel_and_a_resend_of_the_same_id.md) |
| R3 | The weight of the status read on each venue, a hit and a miss (Futures' second request); read before and after with `IVenueWeightMeter` | no order (an unknown id); mainnet suffices | Measured (Spot); Inconclusive (Futures) | F9: a Spot status read weighs 4, so 7 reads a minute is 28 weight; Futures' per-request weight stays unmeasured | [R3](R3_the_weight_of_the_status_read.md) |
| R4 | Does the user stream carry the fill of a resting limit to the executor by tag (`BotOrderFill`), and how late? | places and fills an order | Confirmed (Spot testnet) | A4, D9: the stream carries `NEW` and the fill by our client id in about 0.2 s; the testnet's REST listen-key call answers 410, the stream client must be checked in 049D | [R4](R4_the_stream_carries_the_fill_of_a_resting_limit.md) |
| R5 | A partial fill: the stream's events and the status read's executed quantity (a size larger than the book's top) | places and part-fills an order | Confirmed (Spot testnet) | D19: the executed quantity survives a cancel and shows on the stream and the status read | [R5](R5_a_partial_fill.md) |
| R6 | The cancel race: a cancel sent as the order fills; what does the cancel answer, what does the status read say? | places an order, repeated | Confirmed | D9(b), F2: 4 of 12 simultaneous cancels lost to the fill and answered `-2011` for an order the status read called `FILLED` | [R6](R6_the_cancel_race.md) |
| R7 | What the stream and the status say for a cancel by hand in Binance's own screen, an expiry and a rejection, and whether the source of a cancel is visible | places an order; the owner cancels | Measured | D20: the stream shows the bot's tag in `c` only if a cancel carries one, and the bot does not need one (the record's `ENDING` state tells); a refused send leaves no order | [R7](R7_cancel_expiry_and_rejection_and_who_ended_the_order.md) |
| R8 | What a resting order locks: the quote asset on Spot; the margin on Futures | places an order | Confirmed | D14: the lock is `price x quantity` on Spot and `price x quantity / leverage` on Futures (isolated 5x), returned by the cancel | [R8](R8_what_a_resting_order_locks.md) |
| R9 | Futures: the `-4061` position-mode mismatch and the second request of an unknown id | no order | Confirmed | F3, D5: `-4061` appears on a real send only; the order test endpoint does not show a position-mode mismatch | [R9](R9_futures_position_mode_and_the_second_request.md) |
| R10 | The restart: stop the host with an order resting, fill it while the host is down, start it with `run --resume-recovering`; the position is found and given its ladder and stop | the fake exchange first, then a testnet | Measured (exchange side); Inconclusive (application recovery) | D9, D11: after a restart the filled order and its trade id are readable by REST and the stream replays nothing; the application-side recovery run moves to 049E | [R10](R10_the_restart_with_an_order_resting.md) |

## Amendments this evidence asks for
No verdict overturns a row of the decision record; the following refine it and are recorded in its §1a:
1. **D7 / §5 `SENDING` rows (R2, review round 1 blocker 1):** a resend of a saved client id waits until `sent_at` + recvWindow (5 s) + a 5 s margin has passed and a second status read still answers `None` (a late request can no longer land); a duplicate answer (`-2010` Spot, `-4116` Futures) means the first order stands (adopt it); once an order ended, its id places a new order, so an ended order's id is never resent.
2. **D20 (R7, review round 1 blocker 2):** no tag is needed on the bot's cancels: the record is `ENDING` before a cancel is sent, so a `CANCELED` read while it is not `ENDING` was not asked by the bot. The owner's own cancel in Binance's screen is untested.
3. **D6 (R1):** the arm judges `PERCENT_PRICE_BY_SIDE` (a Spot buy limit below 0.5 x the 5-minute average is refused); 049D confirms `ExchangeTerms` reads that filter.
4. **F9 (R3):** Spot's status read weighs 4 (28 weight a minute at the 5-bot cap); Futures' weight is still the assumed figure.
5. **049D check (R4):** the Spot testnet's REST listen-key call is gone (410); how the application's stream connects to the testnet is checked before the order-placing slice.
6. **F5 / D11 (R10):** the application-side restart run needs the held entry to exist: it is part of 049E's testnet check.

**Not proven by this probe:** a partial fill racing a cancel (R6 produced only whole fills; 049E tests it); the owner's mainnet account accepting the order (nothing was sent to mainnet); Futures' status-read weight; hedge mode; Futures partial fills and the cancel race on Futures; the owner's own cancel in Binance's screen; a cancelled order's retention beyond about six minutes; the cross-margin lock.

<!--
Each experiment is its own R{n}_{slug}.md beside this file, in the format of `.claude/templates/derisk.md`, written when it runs. Spike code stays outside the repository or in a fenced block of the experiment file.
-->
