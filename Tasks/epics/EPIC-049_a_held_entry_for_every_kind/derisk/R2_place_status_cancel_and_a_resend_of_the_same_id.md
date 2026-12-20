# R2 — What do place, status by client id, cancel and a resend of the same id do on the exchange?

- **Question:** Is the resend of a client id after a lost answer an idempotent retry (D7, F3)? What does `find_order` answer for an open and a cancelled order, and for how long?
- **What was run:** 2026-12-20, owner's PC, Spot testnet (`https://testnet.binance.vision`) and, for the duplicate and reuse rows, the Futures testnet. A `LIMIT` `GTC` `BUY` ETHUSDT 0.01 at 0.8 x the market (1,241.29 against 1,551.61), which rests and cannot fill. Same-id resends with a byte-identical body. Order of the steps: place; status by client id; resend the same id (open); cancel by client id; status; cancel again; resend the same id (ended); status; cancel. Spike code outside the repository.
- **Result:**

  | Step | Spot testnet | Futures testnet |
  | :--- | :--- | :--- |
  | place | 200, `NEW`, executed 0 | 200, `NEW` |
  | status by client id, open | `NEW`, executed 0 | `NEW` |
  | **resend the same id while the first is open** | **400 `-2010 Duplicate order sent.`** (no second order: the open-orders list holds one) | **400 `-4116 ClientOrderId is duplicated.`** |
  | cancel by client id | 200, `CANCELED`, executed 0 (the answer's `clientOrderId` is a new random id; `origClientOrderId` is ours) | 200, `CANCELED` |
  | status by client id, after cancel | 200, `CANCELED`, executed 0 | 200, `CANCELED` |
  | cancel again | 400 `-2011 Unknown order sent.` | not run |
  | **resend the same id after the first ended** | **200, `NEW`, a new `orderId` (4220262 against 4220257)**: the id is reusable once the earlier order is no longer open | 200, `NEW`, a new `orderId` |
  | status by client id after that reuse | the **new** order only (`NEW`); the earlier cancelled one is no longer reachable by that id | not run |

  - **Retention.** A cancelled order was still answered by the status read by client id when re-read 386 s after it was placed (the ETHUSDT order of this row, whose last cancel came seconds after the placement) and 228 s after the placement of a partly filled GNSUSDT order (R5, cancelled within seconds of its partial fill): both answered `CANCELED` with their executed quantity. A longer retention was not measured: **unverified beyond about six minutes.**
  - **Distant limit.** The filter that refuses a distant Spot buy is `PERCENT_PRICE_BY_SIDE` (0.5 x the 5-minute average); see R1. The Futures testnet did not refuse a buy at 0.9 x the market.
- **Verdict:** **Confirmed, with one change of rule** (it narrows when D7's resend is allowed; it overturns no decision row). A resend while the first order is open is **refused** by the exchange (`-2010` Spot, `-4116` Futures), so the guarantee D7 waited on exists for that case. The new fact: **once the first order has ended (cancelled; filled was not tested) the same id places a second, new order.** An unconditional resend is therefore not idempotent in general.
- **What it does to the decision:** D7 stands and its gate is met, with this addition (recorded in the decision's §1a): a resend of a saved id is safe **only** once the timed-out request can no longer reach the exchange: `sent_at` + recvWindow (5,000 ms) + a 5 s margin have passed and a second status read still answers `None` (`-2013`) (review round 1, blocker 1: a `None` read straight after the timeout does not exclude a late arrival); a duplicate answer (`-2010` / `-4116`) means **the first stands: adopt it, do not replace it**; a status that says the order ended (`CANCELED`, `EXPIRED`, `FILLED`) forbids a resend of that id (a replacement is a **new** id, as D7 already says). The verdict table's `SENDING` / `None` row keeps "resend the same id", and gains "a duplicate answer adopts the first order". The retention of a cancelled order beyond about six minutes stays unverified; D9(b)'s "a status read follows every cancel" does not depend on it.
