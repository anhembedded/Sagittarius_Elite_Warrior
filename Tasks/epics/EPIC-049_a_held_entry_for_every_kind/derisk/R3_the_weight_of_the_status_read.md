# R3 — What does a status read by client id weigh on each venue, a hit and a miss?

- **Question:** F9's budget (at most 7 reads a minute at the 5-bot cap, at an *assumed* 10 weight each) rests on a guess. What is the weight of `find_order` on Spot and Futures, and what does the second request of an unknown id cost on Futures?
- **What was run:** 2026-12-20, owner's PC. `GET /api/v3/order?origClientOrderId=<unknown>` on the Spot **testnet** and on **Spot mainnet** (the owner's separate read-only key; a read that creates nothing); `GET /fapi/v1/order?origClientOrderId=<unknown>` and `GET /fapi/v1/algoOrder?clientAlgoId=<unknown>` on the Futures testnet. Each read three times 0.4 s apart; the weight of a call is the difference of the response header `X-MBX-USED-WEIGHT-1M` between consecutive calls. Spike code outside the repository.
- **Result:**

  | Venue | Call | Answer | Used-weight after each of 3 calls | Weight of one call |
  | :--- | :--- | :--- | :--- | :--- |
  | Spot testnet | status by client id, unknown id | 400 `-2013` | 76, 80, 84 | **4** |
  | Spot mainnet | status by client id, unknown id | 400 `-2013` | 46, 4 (window rolled), 8 | **4** (the 4 -> 8 step; the first step crossed the minute) |
  | Futures testnet | status by client id, unknown id | 400 `-2013` | 28, 36, 31 | not measurable: the header moved by +8 and -5 |
  | Futures testnet | algo order by client algo id, unknown id | 400 `-2013` | 32, 57, 152 | not measurable: +25 and +95 |

  The Futures testnet's counter is shared with other traffic on the testnet (it also moved between my own quiet calls, and by +95 in one step), so its per-request weight cannot be read from it. **A miss on Futures does make two requests, and both answer `-2013`**: the first read, then the algo read, as `FuturesTradingClient.find_order` does; that the second request costs weight too is a fact of the code, its amount is **unmeasured**.
- **Verdict:** **Measured** for Spot (4 per read, hit-or-miss alike; a hit's weight was not read separately and the status read of an existing order is the same endpoint). **Inconclusive** for Futures (the testnet counter is noisy; the mainnet Futures key does not exist in the probe's setup and Futures mainnet was not touched).
- **What it does to the decision:** F9 on Spot: 7 reads a minute x 4 = **28 weight a minute** and a reconnect burst of 5 reads = 20 weight, against the 4,200 (70 %) line: far under, so the 45 s cadence is affordable on Spot; the "assumed 10" figure was too high for Spot. Futures' per-request weight stays an open, measurable-later fact for 049F (use `IVenueWeightMeter` on a quiet mainnet read, or the testnet at a quiet hour); until then F9's Futures figure stays the assumed one.
