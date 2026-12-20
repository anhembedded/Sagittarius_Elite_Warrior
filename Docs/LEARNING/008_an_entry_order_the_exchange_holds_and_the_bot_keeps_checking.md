Status: Current

# 008 — An entry order the exchange holds, and a bot that keeps checking it is still there

Teaches the design proposed in [`DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md`](../../Tasks/epics/EPIC-049_a_held_entry_for_every_kind/decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) (`EPIC-049`, **proposed, not built**). It builds on [005](005_a_trigger_price_is_a_limit_order_on_the_entry.md), which made the trigger a software gate, and [004](004_waiting_is_a_state_a_bot_that_starts_but_does_not_trade_yet.md).

## 1. The problem

A Grid with a trigger price asked the exchange for the price every 5 s and entered when a sample was at or better than the trigger. The owner's chart showed a wick through the trigger, the price back above it by the next sample, and a bot that never entered ([BUG-276](../../Tasks/bug_report/completed/BUG-276_a_waiting_grid_with_a_trigger_price_never_sees_a_wick_that_touched_the_trigger.md)). A bot that samples sees the market at instants; a limit order is judged by the exchange on every trade. On 2026-12-20 the owner asked for the second behaviour for **every** kind of bot with a trigger, and for a check that the order is still on Binance.

## 2. Constraints

- It is real money: the design must fail towards "do nothing", and its worst case should be today's behaviour; where that cannot be had (an order that cannot be verified) it must say so.
- An order standing on an exchange outlives the process that placed it: the host can stop, update or crash while it fills.
- The check must not cost more request weight than the venue's budget gives (a reserve exists for exits).
- The same rule must serve kinds that do not exist yet, so it cannot be Grid code.
- A backtest must enter where the live bot does.

## 3. Solutions considered

| Option | For | Against |
| :--- | :--- | :--- |
| Sample faster | No order on the exchange | Narrows the gap, never closes it; more weight |
| Latch on a touch, then buy at market | Never misses | Buys above the limit |
| Conditional (stop) entry | Exchange-held | Fills at market after the touch; triggers on the mark, not the trades |
| **Resting limit entry + user stream + status read by id** | Exchange sees every trade; fills at the limit or better | Orders can double, orphan, or outlive the host: needs the machinery below |
| Same, with an attached protective order | Closes the unprotected window | Availability on the account unverified; later variant |

## 4. The choice and why

A resting `LIMIT` at the trigger, sized as the plan's opening trade, declared by the kind through one optional port; the account's user stream is the primary source of fills, a REST **status read by client id** every 45 s and at every host start is the backstop. The limit is the plain version of the owner's promise ("a better price than the trigger"), and the exchange, not the bot, watches every trade.

## 5. How it is implemented

```
kind.held_entry(inputs) ──► HeldEntryIntent | None     (None = keep the sampled gate)
Start / flat Resume ──► save record(id) ──► send LIMIT(id)      [record-then-send]
stream event or status read(id) ──► held_entry_verdict(record, evidence)
    FILLED   ──► entry_filled ──► book fill ► (Futures: protective stop) ► ladder over holding
    ENDED, nothing filled ──► replace (new id, bounded) | fall back to the sampled gate + alert
    unread   ──► do nothing
```

The verdict is one pure function with a table-driven test. While an order is armed the sampled gate is **off** (one entry mechanism at a time).

## 6. Risks and failure modes

- **"Missing, so place again" buys twice**: an order missing from the open-orders list may have filled. Only a status read by id is evidence, and a cancel's "already gone" never means "not filled": a status read follows every cancel.
- **A lost answer to the send**: resend with the **same** client id; never a new order.
- **A cancel racing a fill**, **the owner cancelling by hand**, **a loop of cancel and replace**: each has a row in the verdict table and a bound (2 replacements, 60 s apart).
- **The unprotected window**: from the fill to the ladder and protection; with the host down it lasts until the host runs and the bot is reconciled. The owner accepted it; the design states it rather than hides it.
- **Weight**: ≈ 1.3 reads a minute a bot, at most 5 bots a venue; refused reads are "unread", never "missing". The per-request weight is unverified until measured.

## 7. Limits

A single resting order per bot. A stop entry (buy on the way up), a post-only entry, an entry with an attached protective order (OTO) and a periodic orphan sweep are different variants; the port's `HeldEntryIntent` and the verdict table are where they would land. The backtest does not model the queue or partial fills.

## 8. Names to know

Limit versus stop entry; resting (maker) versus marketable order; **idempotent order placement** and the **idempotency key** (the client order id); **record-then-send** (a write-ahead intent, the outbox idea); **at-least-once versus exactly-once effect** (a retry is safe because the key makes the effect once); **reconciliation loop** (desired versus observed state, level-triggered); event stream plus periodic poll as a backstop; **fail closed**; fencing and lease (one writing host); **orphan order**; saga with compensation (cancel, replace, fall back).

## 9. Interview questions

1. *The open-orders list no longer shows your order. Do you place it again?* — No: absence is not evidence; it may have filled or the read may have failed. Ask the order itself by its id; place again only on a proven cancelled, expired or rejected order with nothing filled.
2. *How do you make a retried order placement safe?* — Save the client order id before sending and resend with the same id; the exchange treats a duplicate id as the same order, so at-least-once delivery has an exactly-once effect.
3. *Why a stream and a poll, not one?* — The stream is fast but can silently lose an event or drop; the poll is slow but authoritative. The poll is the backstop and runs after every reconnect and restart.
4. *What happens if the process dies while the order fills?* — The order is the exchange's; on restart the record's id is read first, a fill-while-down is detected and the position gets its ladder and stop; the gap before that is stated, not denied.
5. *How do you keep the worst case equal to the old behaviour?* — Every error path whose order is proven terminal ends in "fall back to the sampled gate and alert", and an old record never arms an order by itself. The one case it cannot (reads that stay unreadable while the order may stand) keeps the gate off, because turning it on would risk a double buy, alerts, and is put to the owner.

## 10. Read more

- Binance's Spot and USD-M Futures API documentation: order status by `origClientOrderId`, order statuses and the user-data stream's execution events.
- Martin Kleppmann, *Designing Data-Intensive Applications*, chapter 11 (idempotence, exactly-once effect) and Pat Helland's "Life beyond Distributed Transactions" (idempotent receivers).
