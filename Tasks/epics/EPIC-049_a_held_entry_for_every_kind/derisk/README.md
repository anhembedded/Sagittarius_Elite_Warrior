# De-risk — EPIC-049 A held entry for every kind

| Field | Value |
| :--- | :--- |
| Document type | De-risk: throwaway experiments that confirm or overturn the provisional decisions |
| Epic | EPIC-049 — a bot whose trigger is a limit holds its entry as an order on the exchange |
| Version | 0.1 (Draft) |
| Status | **No experiment has run.** The owner's host has mainnet keys only; the owner will create the testnet keys and tell the author session when they are enrolled |
| Inputs | [charter](../charter/README.md) v0.1 · code at `b87f2b3` |
| Next step | The owner answers O4 (testnet keys or the mainnet minimum-size alternative); task 049B runs the rows |

**Revision history**

| Version | Date | Description |
| :--- | :--- | :--- |
| 0.1 | 2026-12-20 | the ten rows, their questions and what each needs |

---

## What the owner must create (O4: the owner said on 2026-12-20 "tui sẽ tao key test net", "I will create testnet keys")
1. **A Spot-testnet key pair** and **a Futures-testnet key pair**, one per venue under test (`TradingVenue.SPOT_TESTNET`, `TradingVenue.FUTURES_TESTNET`), enrolled the way a mainnet key is, with no withdrawal permission, and funded with the testnets' play money (the testnets' own faucet process is ⚠️ not verified here).
2. Nothing on mainnet is needed for the rows marked *no order*; the rows marked *places an order* need either the testnet keys or, if the owner picks the alternative of O4, a few orders of the venue's **minimum notional** on mainnet at prices far from the market that cannot fill (the fill rows R4–R6 then stay unproven).
3. The first mainnet bot that holds an entry is the owner's decision after R1–R10 have verdicts; it uses a small capital.

## Summary
| ID | Question (short) | Needs | Verdict | Effect | File |
| :--- | :--- | :--- | :--- | :--- | :--- |
| R1 | Does the account accept a resting `LIMIT` `GTC` entry, on each venue, side and position mode (one-way and hedge), **and at the distance of the owner's case (a limit far from the market: the percent-price, price-band and notional filters)?** Use the order test endpoint (`IOrderSubmission.validate`, `order-dry-run`): it creates nothing | no order; mainnet keys suffice | Not run | A1; D5 | R1 (written when run) |
| R2 | Place → status by client id → cancel → status: what `find_order` answers (`NEW`, then `CANCELED` with executed 0)? Does a resend with the same id create a second order or fail as a duplicate — while the first is open, and after it ended, when the id may be reusable? Which price filter refuses a distant limit? How long does a cancelled order stay readable? | places an order | Not run | A2, A3; D7, D9 | R2 |
| R3 | The weight of the status read on each venue, a hit and a miss (Futures' second request); read before and after with `IVenueWeightMeter` | no order (an unknown id); mainnet suffices | Not run | AC2; F9 | R3 |
| R4 | Does the user stream carry the fill of a resting limit to the executor by tag (`BotOrderFill`), and how late? | places and fills an order | Not run | A4; D9 | R4 |
| R5 | A partial fill: the stream's events and the status read's executed quantity (a size larger than the book's top) | places and part-fills an order | Not run | O2 | R5 |
| R6 | The cancel race: a cancel sent as the order fills; what does the cancel answer, what does the status read say? | places an order, repeated | Not run | F2; D9(b) | R6 |
| R7 | What the stream and the status say for a cancel by hand in Binance's own screen, an expiry and a rejection, and whether the source of a cancel is visible | places an order; the owner cancels | Not run | O3; D10 | R7 |
| R8 | What a resting order locks: the quote asset on Spot; the margin on Futures | places an order | Not run | A5; D14 | R8 |
| R9 | Futures: the `-4061` position-mode mismatch and the second request of an unknown id | no order | Not run | F3; D5 | R9 |
| R10 | The restart: stop the host with an order resting, fill it while the host is down, start it with `run --resume-recovering`; the position is found and given its ladder and stop | the fake exchange first, then a testnet | Not run | F5; D13 | R10 |

## Amendments this evidence asks for
None yet. A verdict that overturns a row of the decision record bumps that record's status and revision before the build starts.

<!--
Each experiment is its own R{n}_{slug}.md beside this file, in the format of `.claude/templates/derisk.md`, written when it runs. Spike code stays outside the repository or in a fenced block of the experiment file.
-->
