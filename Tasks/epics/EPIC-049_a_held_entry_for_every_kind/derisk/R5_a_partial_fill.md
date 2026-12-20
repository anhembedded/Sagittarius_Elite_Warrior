# R5 — What do the stream and the status read say for a partly filled resting limit, and for the cancel of its rest?

- **Question:** D19 holds the position and keeps resting the rest; Stop cancels the rest and closes what filled. Do the stream and the status read show the executed quantity at each step, and does a cancel keep it?
- **What was run:** 2026-12-20, Spot testnet, GNSUSDT as in R4: a `BUY LIMIT GTC` of 186.33 at 0.161, then a `SELL MARKET` of 62.11 (a third) with `selfTradePreventionMode=NONE`; then a cancel of the rest **tagged with our own id** (`newClientOrderId`). The stream was the WebSocket API subscription of R4.
- **Result:**
  - Stream, ms after the placement: +727 `NEW`; +3,057 `x=TRADE`, `X=PARTIALLY_FILLED`, `z=62.11` (cumulative), `l=62.11` (last fill); after the cancel (+5,754) `x=CANCELED`, `X=CANCELED`, **`z=62.11`**, `l=0`.
  - Status read after the partial fill: `PARTIALLY_FILLED`, executed 62.11.
  - Cancel by client id: 200, `CANCELED`, **executed 62.11 kept**. Status read after the cancel: `CANCELED`, executed 62.11 (a terminal status with a non-zero fill, which row 8 of the verdict table in the decision's §5 already names).
- **Verdict:** **Confirmed** on the Spot testnet.
- **What it does to the decision:** D19 and the §5 rows `RESTING`/`PARTIAL` x `PARTIALLY_FILLED`, and `CANCELED` with executed q > 0, stand as written. The Stop path of D19 (cancel the rest, read the status, close what filled) works on the exchange: the executed quantity survives the cancel and is visible on both channels. Not tested: a partial fill on Futures; the position of the order's partial fill in the owner's *own* ladder; a second partial fill.
