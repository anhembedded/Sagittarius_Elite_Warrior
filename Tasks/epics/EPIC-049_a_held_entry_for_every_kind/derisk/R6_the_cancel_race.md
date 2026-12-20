# R6 — When a cancel is sent as the order fills, what does the cancel answer and what does the status read say?

- **Question:** D9(b) and F2 claim that a cancel's `already_gone` answer is not evidence that nothing filled. Is that so on Binance?
- **What was run:** 2026-12-20, Spot testnet, GNSUSDT as in R4. Per trial: a `BUY LIMIT GTC` of 74.53 at 0.161, one second of rest, then **two threads at once**: `DELETE /api/v3/order` by client id and a `SELL MARKET` of 74.53 (`selfTradePreventionMode=NONE`); after 1.2 s, the status read by client id. Twelve trials. (An earlier ETHUSDT attempt, whose sells reached other participants' orders and never the resting order, is not counted, except that its trial 0 also produced one cancel answered `-2011` for an order the status read called `FILLED`.)
- **Result:**

  | Outcome | Trials | The cancel's answer | The status read afterwards |
  | :--- | :-: | :--- | :--- |
  | the cancel won | 8 | 200, `CANCELED`, executed 0 | `CANCELED`, executed 0 |
  | **the fill won** | 4 | **400 `-2011 Unknown order sent.`** | **`FILLED`, executed 74.53** (the whole order) |

  No trial produced a partial fill. The cancel's answer in the losing trials is the same code and text a cancel of an order that never existed gets (R2: `-2011` for a second cancel), so the cancel alone cannot tell "gone and filled" from "gone and cancelled" from "never existed".
- **Verdict:** **Confirmed.** The race exists and is not rare when both are sent together (4 of 12), and `-2011` is not evidence that nothing filled.
- **What it does to the decision:** D9(b), F2 and the `ENDING` rows of §5 stand and are now evidence-backed: **a status read by client id must follow every cancel**, and `already_gone` must route to that read, never to "the sampled gate may enter". Futures was not raced (the same mechanism is expected, `-2011` is the code its `cancel_order` already treats as unknown; **unverified** on Futures).
