# R8 — What does a resting entry order lock: the quote asset on Spot, the margin on Futures?

- **Question:** D14 registers the owner budget at placement and shows "the exchange holds N USDT for this bot". Is N the order's notional on Spot, and what is it on Futures?
- **What was run:** 2026-12-20, owner's PC, testnets. Spot: the balance of USDT (`free`, `locked`) read before the placement, after the placement and after the cancel of a `BUY LIMIT GTC` ETHUSDT 0.01 at 1,241.29. Futures: `GET /fapi/v2/account` (`availableBalance`, `totalOpenOrderInitialMargin`) read before, after the placement and after the cancel of a `BUY LIMIT GTC` ETHUSDT 0.050 at 1,395.26; the symbol's leverage and margin type read from `positionRisk` (5x, isolated). Spike code outside the repository.
- **Result:**

  | Venue | Before | After the placement | After the cancel |
  | :--- | :--- | :--- | :--- |
  | Spot, USDT free / locked | 10,000.00 / 0.00 | 9,987.5871 / **12.4129** (= 1,241.29 x 0.01, no fee reserved) | 10,000.00 / 0.00 |
  | Futures, available balance | 4,191.79885 | 4,177.84625 (-13.9526) | 4,191.79885 |
  | Futures, open-order initial margin | 0 | **13.9526** (= 0.050 x 1,395.26 / 5, the notional 69.763 over the leverage 5) | 0 |

  The lock appears at placement, is exactly the notional (Spot) or the notional over the leverage (Futures, isolated, 5x), and is fully returned by the cancel. A fee reserve on Spot was not visible (the testnet's fee for this order was not applied, it did not fill).
- **Verdict:** **Confirmed** on both testnets.
- **What it does to the decision:** D14 stands as written: the locked amount is `price x quantity` on Spot and `price x quantity / leverage` on Futures, so the `HELD_ENTRY_CAPITAL` information row and the owner-budget registration at placement can use those formulas; the Futures figure depends on the symbol's leverage and margin type at the time of the order (the cross-margin case was not run, **unverified**). A balance too short makes the placement itself fail (that refusal path was not run here), which D14's "start and wait on the sampled gate" already covers.
