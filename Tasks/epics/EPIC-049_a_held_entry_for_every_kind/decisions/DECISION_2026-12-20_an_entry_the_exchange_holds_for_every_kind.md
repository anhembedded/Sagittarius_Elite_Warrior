# ADR — A bot whose trigger is a limit holds its entry as an order on the exchange, and checks it is still there

**Epic:** [EPIC-049](../README.md)
**Date:** 2026-12-20
**Status:** Proposed. Three direction points are the owner's own words (🟢, §2); everything else is 🔵 Proposed or ❓ Open and **nothing may be built** until the owner confirms the scope of this record in their own words (O5), as the record it supersedes demands.
**Decided by:** the owner, 2026-12-20, in chat with the coordinating session; the design is the author session's proposal. Quotes below are verbatim, then translated.
**Supersedes / superseded by (optional):** supersedes the owner's decline of 2026-10-28 of D1–D5 in [`DECISION_2026-10-27_a_triggered_entry_the_bot_cannot_miss.md`](../../EPIC-046_grid_trigger_price/DECISION_2026-10-27_a_triggered_entry_the_bot_cannot_miss.md) (its D6, the display of the best price heard, stays delivered). Refines [ADR 046](../../EPIC-046_grid_trigger_price/DECISION_2026-10-22_a_grid_trigger_price.md) D1–D3 for the kinds that opt in; ADR 046 stays the rule for a kind that does not, and for the fallback.

| Label | Meaning |
| :--- | :--- |
| ✅ Established | confirmed on the code tree at `b87f2b3` (`master-warrior`, 2026-12-20), cited by path and symbol |
| 🟢 User decision | decided by the owner; quoted verbatim, then translated |
| 🔵 Proposed | the author's proposal; not accepted |
| ❓ Open | blocks the named slice until the owner answers |
| ⚠️ Unverified | not provable from the tree; only the probe of [`derisk/`](../derisk/README.md) settles it |

## 1. Context

**The problem.** [BUG-276](../../../bug_report/completed/BUG-276_a_waiting_grid_with_a_trigger_price_never_sees_a_wick_that_touched_the_trigger.md): a waiting Grid with a trigger price judges the trigger on **one sampled price** every 5 s, so a wick between two samples never opens it. The owner declined an exchange-held entry on 2026-10-28 (*"không muốn làm lệnh trên sàn"*, "I do not want to put an order on the exchange"). On 2026-12-20 the owner reversed the direction and widened it from one Grid to every kind (§2, D1).

**Established facts** (`b87f2b3`):
- ✅ One definition of "may this price open the ladder": `bots/domain/grid/grid_entry_gate.py` → `entry_gate`, `trigger_met`, `entry_band`, `entry_price`; the range is judged first ("range wins", ADR 046).
- ✅ Only the Grid kind exists (`bots/application/kinds/` holds `grid`) and only it has a `trigger_price` (`GridParams`). The seam every kind plugs into is `bots/contracts/i_bot_kind.py` → `IBotKind`, whose optional capabilities are concrete methods with a closed default (`parameter_problem`, `exposure_left`, `recovery_layer`, `backtester`: a port that gains an `@abstractmethod` breaks every implementer, `BUG-026`).
- ✅ The wait is the lifecycle state `AWAITING_RANGE` (`bots/domain/bot_lifecycle_fsm_matrix.py` → `BOT_LIFECYCLE_TRANSITIONS`). It has **no `edit`, `pause`, `resume` or `delete` row** (`edit` exists only on `DRAFT` and `STOPPED`); `switch_off` halts it; `app_restart` answers it with `RECOVERING`. Every exposure watch (stop loss, take profit, range-exit close, stale-feed halt, protective-stop supervision) asks `may_hold_exposure`, which is **false** for the wait (ADR 044 D7).
- ✅ The entry is decided in `bots/application/kinds/grid/watch/grid_range_entry.py` → `GridRangeEntry` (`waits_for_the_range` at Start and flat Resume, `on_price`, `_attempt`); the opening trade is the plan's signed `opening_quantity` at market (`bots/domain/grid/grid_plan.py` → `GridPlan.opening_quantity`; `bots/application/services/positions/opening_futures.py`, `opening_spot.py`). A Resume that lays a ladder over a position already held is `bots/domain/grid/grid_resume_plan.py` → `resume_plan` (SELLs sized to the holding, BUYs to the capital left).
- ✅ The pieces a held entry needs already exist: an order sent under a **client id the caller saved first** (`trading/contracts/order_request.py` → `OrderRequest.client_order_id`, shape owned by `client_order_id.py`; resending the same id after a timeout is an idempotent retry, its module docstring); a **status read by client id** (`trading/contracts/i_account_activity.py` → `IAccountActivity.find_order`, "how did it end", no cache, `None` when the exchange holds no such order, raises `OrderOutcomeUnknownError` when it could not be asked); a **cancel by client id** that answers `already_gone` (`i_order_submission.py` → `IOrderSubmission.cancel`); the order statuses and their terminal rule (`order_status.py` → `OrderStatus`, `is_valid_transition`: `FILLED`, `CANCELED`, `REJECTED`, `EXPIRED` are terminal); a stream that routes a fill **by the tag of its client id** and an order end (`bots/contracts/bot_order_events.py` → `BotOrderFill`, `BotOrderEnd`); trade-history booking keyed by trade id, so a fill is counted once (`user_stream_watch.py` docstring, `BOT-173`).
- ✅ The `EPIC-039L` protective stop already does record-then-send, supervise, judge a missing order **by reading it by client id**, orphan cancel (`bots/application/kinds/grid/protection/protection_futures.py` → `ProtectiveStopService`). It is placed only when the account holds a position ("it would stand over nothing"), so a Futures stop **cannot be pre-placed with the entry**.
- ✅ Weight: Futures' gate closes to routine requests at 70 % of the minute and to guards at 90 % (`06-runtime.md`, `BOT-226`); at most five bots are active on a venue (`bots/domain/venue_bot_cap.py` → `MAX_ACTIVE_BOTS_PER_VENUE`).
- ✅ The owner's host holds mainnet keys only; the bot `q4ndgx` (Spot Mainnet ETHUSDT, trigger ≤ 1,346, range 1,284.14–1,677.80) waits on the sampled gate.
- ✅ An unknown id on Futures costs a **second request**: `trading/adapters/binance/futures_trading_client.py` → `FuturesTradingClient.find_order` falls through to `futures_get_algo_order` when the first read does not raise. The Spot weight limit the gate is configured with is 6,000 a minute and Futures' 2,400 (`exchange_call_policy.py` → `SPOT_WEIGHT_LIMIT`, `venue_sessions.py` → `FUTURES_WEIGHT_LIMIT`); both close to routine requests at 70 % (`SOFT_WEIGHT_RATIO`). The Spot start already judges a price band (`bots/domain/bot_kind_inputs.py` → `PriceBand`, `BUG-147`).
- ⚠️ Unverified from the tree: that the owner's account accepts a resting `LIMIT` `GTC` as an entry on each venue and position mode; **that the exchange's price filters accept a limit as far from the market as the owner's case** (`q4ndgx`'s trigger 1,346 against a market above it: a percent-price or price-band rule can refuse a distant limit; Futures' percent-price rule is not read by this tree); that resending a client id is idempotent on the exchange (the tree's `client_order_id.py` states the intent, not Binance's behaviour; Binance may let an id be reused once the earlier order is no longer open); the weight of the status read on each venue (what Binance answers to the second request stays unverified too); how long Binance keeps answering a status read for a cancelled order with nothing filled; whether the stream's cancel event says who cancelled; whether a resting Futures limit reserves margin and by how much; whether an `OTO` order list (entry plus a pending protective order) exists for the account on Spot. No Engine change is needed by any of this design: every piece above is in this repository.

## 2. Decisions

The owner's three points, verbatim then translated (chat with the coordinating session, 2026-12-20):

> *"ko. cân nhắc lại lại chổ đó cho tui, cái này là sepc chung cho tất cả loại bot. bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại."*
> "No. Reconsider that for me; this is a spec common to every kind of bot. A bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again."

> *"1/ vẫn khớp. 2. OK, 3. ok"* — answers to the coordinating session's three questions: (1) the entry fills at the trigger and the price keeps falling below the range's lower edge; (2) the host is stopped or updating while the order fills; (3) a partial fill.
> "1/ it still fills. 2. OK, 3. ok."

| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | **The capability is common to every kind.** A kind that has a trigger price and *can* hold its entry as an order places that order; the rule is not Grid code. | 🟢 | Owner, 2026-12-20 (quote 1) | One port on `IBotKind`, one kind-neutral service; the Grid is the first implementer (D4). |
| D2 | **The held entry still fills below the range's lower edge** (LONG; mirror for SHORT): it is not cancelled or blocked by the range rule. | 🟢 | Owner, 2026-12-20 ("1/ vẫn khớp") | "Range wins" (ADR 046, `Docs/LEARNING/005`) no longer holds for a kind that holds its entry; what the bot does with a position it now holds outside its range is **not** answered: O1. |
| D3 | **The order may fill while no host runs.** | 🟢 | Owner, 2026-12-20 ("2. OK") | The design must detect "entry filled while down", lay the ladder and protection, and state the unprotected window honestly (D11, §6). |
| D4 | **The port.** `IBotKind` gains a concrete method `held_entry(inputs: BotKindInputs) -> HeldEntryIntent \| None`, default `None` (closed by default, `BUG-026`). `HeldEntryIntent` is a frozen value in `bots/contracts/`: the side, the limit price, the base quantity, the time in force (`GTC`), `reduce_only = False`, and the capital the order locks. A kind opts in by returning one; a kind with no trigger, a NEUTRAL grid (it has no trigger, ADR 046 O1) or a venue whose entry cannot be a limit returns `None` and keeps the sampled gate unchanged. **Who opts in today: the Grid** (Spot LONG; Futures LONG and SHORT). | 🔵 | Pending O5 | The seam is built now, the second kind later (P7). Extension cases in the port's docstring: a DCA kind's first buy; a signal kind whose entry is "buy at or below X"; a conditional entry (a stop entry buys on the way *up*, a different order, `STOP_LIMIT`/`TAKE_PROFIT_MARKET`: a second `HeldEntryIntent` shape, not a second port). |
| D5 | **Order type per venue and side.** See the table below: a resting `LIMIT`, `GTC`, at the trigger (rounded to the tick, in the better direction), sized as the plan's opening trade **at the trigger price** (`plan(...)` at `entry_price`, the quantity ADR 046 D5 already draws the ladder at), net of the fee in the same way the market opening is. | 🔵 | Pending O5 | A limit rests on the better side of the market and fills at the trigger or better: exactly the owner's "like a limit order". No new `OrderType`; a post-only variant (`LIMIT_MAKER`) is a later variant. |
| D6 | **When it is placed.** A held entry is armed **only while the price is strictly on the worse side of the trigger** (above it for a LONG): then the limit rests. At or better than the trigger the gate is already open and the bot starts as today (market opening, ADR 046); a LONG below its range that would be *marketable* is not given an order either, because the order would fill instantly at a price the range rule has not yet judged. The arm also judges the order against the venue's price rules first: the trigger's distance from the market against `ExchangeTerms.price_band` (Spot, `BUG-147`) and any rule the probe finds (⚠️ R1, R2); a limit the exchange would refuse is **not sent**, the bot waits on the sampled gate and says why. One method arms it, called from the two places that enter the wait: the first Start and the flat Resume (`GridRangeEntry.waits_for_the_range`, `GridResumeSequence._gate_closed`). | 🔵 | Pending O5 | A start that today waits keeps waiting, now holding an order; a start that today enters, enters. |
| D7 | **Record, then send; a new id for every placement.** The `HeldEntryRecord` (client id, price, quantity, state, `attempts`, `placed_at`, `partial_since`) is saved before the order is sent, as the protective stop's is. A **replacement is a new client id**, so a late fill of the old order is told apart; the router attributes a fill to any id of the episode. A send whose answer was lost is resent **with the same id** (`OrderOutcomeUnknownError`): that is meant to be an idempotent retry, ⚠️ **until probe R2 shows the exchange refuses or ignores a duplicate id** (the guarantee today is this repository's intent, not Binance's behaviour); the resend is therefore allowed only while the record is `SENDING`, after a status read of that id, and is gated on R2 (049D). | 🔵 | Pending O5 | No order nobody can find; a double order from a retry is excluded only once R2 is recorded. |
| D8 | **One entry mechanism is armed at a time (H1).** While a record is `SENDING`, `RESTING`, `PARTIAL` or `ENDING` the sampled gate is **off** (`GridRangeEntry.on_price` returns before it can enter). It re-arms only when the record is terminal by a *status read* with nothing filled, or never sent. | 🔵 | Pending O5 | The first double-buy barrier: a market entry cannot race a resting order. |
| D9 | **The check: ask the order, never infer from absence.** The account's user stream is the primary source of a fill, a partial fill and an order end (`BotOrderFill`, `BotOrderEnd`). A **REST status read by client id** (`find_order`) is the backstop: every `HELD_ENTRY_CHECK_SECONDS` = **45 s** (proposed; the coordinating session suggested 30–60 s), on every host start (the reconcile of a `RECOVERING` bot), and on every `CONNECTED` after a stream gap (the stream service already asks executors to reconcile, `user_stream_watch.py`). Priority `ROUTINE`: a read the gate refuses is **"unread"**, never "missing". The decision is the table of §5; its rules: (a) absence from an open-orders list is not evidence; (b) a cancel's answer (`already_gone`) is not evidence that nothing filled: a status read follows every cancel; (c) *unread* changes nothing. | 🔵 | Pending O5 | Fixes the double-buy the coordinating session found: "missing, so place again" would buy twice if the order had filled. |
| D10 | **Place again only on proof, boundedly.** After a status read shows `CANCELED`, `EXPIRED` or `REJECTED` with **nothing executed**, the bot places a **new** order only if the price is still on the worse side (fresh book), trading is on, the budget registers, fewer than **2** replacements were made in this episode and at least **60 s** passed since the last placement; else it **falls back** (D12) and alerts. What an order cancelled **by someone else** means is O3. | 🔵 | Pending O3, O5 | Bounded: a loop of cancel and replace cannot run; every replacement and every fallback is alerted once. |
| D11 | **The fill is the transition.** A full fill raises a new lifecycle event `entry_filled`: (`AWAITING_RANGE`, `entry_filled`) → `STARTING`, and (`RECOVERING`, `entry_filled`) → `STARTING`, so no state is added. **Ordering in `RECOVERING`:** the cell is taken *inside* the boot reconcile, after it has claimed the lease, registered the budget and booked the missed fills (`GridReconciler.run`), and after the exposure check has been **explained** by the held entry's ids (`trading/application/session/position_explainer.py` → `PositionExplainer`: an unexplained position is the `BUG-250` case and still halts); the cell replaces `reconcile_ok` for this outcome, it is not sent beside it. The start sequence runs its **held-opening** variant: it books the fill from the exchange (trade history keyed by trade id, `BOT-173`), **places the protective stop first on Futures**, then lays the ladder over the holding with `resume_plan` at the fresh price (SELLs sized to what filled), skipping the market opening. The unprotected window is §6. | 🔵 | Pending O1, O2, O5 | The largest code change; it reuses the Resume's sizing and the protective stop's placement. |
| D12 | **The sampled gate is the fallback.** If the order cannot be placed (the exchange refuses it; the balance is short; the weight gate is closed), or is lost beyond the bound of D10, the bot waits on ADR 046's sampled gate and **says so in words** on the Bots screen and by one alert. It does not retry to hold an order until the owner Starts it again (slice 1). **The worst case is today's behaviour, plus an alert, only once the order is proven terminal.** While an order may still stand the sampled gate stays off (D8), because turning it on would re-open the double buy; if the reads stay *unread*, the bot has an order it cannot verify and no gate, and says so (O6). | 🔵 | Pending O5, O6 | The bot never has silently neither: it alerts, and the unverifiable case is the owner's decision. |
| D13 | **Restart, stop, switch-off, delete, edit, flat Resume.** See the table of §4: restart reads the record's order by client id before anything else; Stop cancels the order, reads its status, and is `STOPPED` only when the status read proves it terminal; `switch_off` halts the bot and the order is cancelled (a replacement after an Emergency Stop is refused by construction, `OrderRequest.opens_session = False`); **if the cancel cannot be confirmed** (the session a switch-off closed, an error) the bot stays `HALTED` with the record kept `ENDING`, the reason says "an entry order may still stand", and one alert is sent: a halted bot holds no watch, so a later fill is booked into its inventory by trade id **without a transition** and alerted (`ENTRY_FILLED_WHILE_HALTED`), and the owner's Resume re-plans over the holding or Stop closes it; `entry_filled` is heard only by `AWAITING_RANGE` and `RECOVERING` (`STOPPING` hands the holding to the ordinary stop; `ERROR` books and alerts) — ⚠️ whether the existing halted-bot booking path takes such a fill is read in 049E; Delete exists only from rest states, where no record is live (`exposure_left` says so otherwise); **Edit needs no cancel-and-replace**, because the wait has no edit row; a flat Resume arms the order exactly as a Start. | 🔵 | Pending O5 | No new state, one new event and two new cells. |
| D14 | **Capital.** The order locks money while it rests: Spot, the quote asset of `price × quantity`; Futures, margin (⚠️ amount unverified). The bot's owner budget is registered **at placement** (as `GridHousekeeping.register` does at entry today), so another bot of the venue's shared account cannot spend it. Start's checks gain one information row, `HELD_ENTRY_CAPITAL`: "while it waits the exchange holds N USDT for this bot". A free balance too short for the order at Start is **not a refusal**: the bot starts and waits on the sampled gate (D12). | 🔵 | Pending O5 | The owner sees what is locked; a bot that works today still starts. |
| D15 | **An old record never places an order.** A bot stored without a held-entry record is a sampled bot: a restart of it, a restore, a host update never arms an order. Only a **Start or a flat Resume** under the new build arms one. The live bot `q4ndgx` is therefore untouched by the release; to hold its entry the owner Stops and Starts it. | 🔵 | Pending O5 | An upgrade never changes real-money behaviour by itself. Downgrade: stop every held-entry bot first (07-deployment, as ADR 044 did for `AWAITING_RANGE`). |
| D16 | **Backtest parity.** A kind that holds its entry replays it as the fill it is: the replay enters on the first step whose price trades **one tick through** the trigger (the existing strict rule, `bots/domain/grid/grid_fill_rule.py` module docstring: "no fill on touch"), at the trigger or the step's open if it gapped through, **whatever the close and whatever the range**; a kind that does not, and the fallback, keep `WaitingReplay`'s `entry_band` rule. Partial fills and the queue are not modelled (a price knowingly paid, locked by a test). | 🔵 | Pending O5 | Live and replay enter on the same step for the same reason; ADR 044 D11's "first close inside" no longer applies to held entries. |
| D17 | **Venue order of the slices: Spot first, then Futures.** Spot's blast radius is the smallest (no leverage, no liquidation, no protective stop) and it is the owner's live bot's venue; Futures adds the stop-first sequence and the position-mode check. The first slice is verifiable on a testnet or, for the rows that create nothing, on mainnet (§7). | 🔵 | Pending O5 | The 2026-10-27 record advised Futures first; its reason (the loss cap) is met by D11's stop-first sequence on Futures, not by the order of the venues. |

### Order type per venue and side (D5)

| Venue | Direction | Entry | Order | Why |
| :--- | :--- | :--- | :--- | :--- |
| Spot | LONG (the only Spot direction) | buy at the trigger or lower | `LIMIT` `BUY` `GTC` at the trigger, base quantity = the plan's opening buy at the trigger | A buy limit under the market rests and fills at or under the trigger; it reserves the quote asset. |
| Futures | LONG | buy at the trigger or lower | `LIMIT` `BUY` `GTC`, `reduce_only` false | Same; the position opens on the fill. |
| Futures | SHORT | sell at the trigger or higher | `LIMIT` `SELL` `GTC`, `reduce_only` false | Mirror. |
| Futures | NEUTRAL | none | none: a NEUTRAL grid opens nothing and refuses a trigger | `held_entry` returns `None`. |
| Spot | SHORT | not offered by the venue | none | `manual_short_not_supported_on_market_error` exists for it. |
| any | a trigger met at Start, or a market already past it | the gate is open | none: the normal start | D6. |

The conditional alternative (`TAKE_PROFIT_MARKET`/`STOP_LIMIT`, mark-triggered) was rejected on 2026-10-27 and stays rejected: it fills at market after the touch and triggers on the mark, not on the trades the owner's chart shows.

## 2a. Constitution check

Everything marked 🔵 is **real-money behaviour**: the last row fails by design and every 🔵 waits for the owner (O5). No decision here is a "default, owner may veto" (`ONBOARDING.md` §7).

| Invariant | Passes? | Evidence |
| :--- | :--- | :--- |
| P1 Mechanism over memory | ✅ | The evidence table (§5) is one pure function with a table-driven test; the held-entry record has its own `*_fsm_matrix.py` (lifecycle cohesion); `entry_filled` is a matrix row, so the bot's lifecycle guard covers it. |
| P2 Verify, don't restate | ✅ | §1 cites symbols at `b87f2b3`; every endpoint, weight and margin fact is ⚠️ and assigned a probe row. |
| P3 A copy drifts | ✅ | One trigger rule: the order's price comes from `entry_price`/the trigger, never a second copy; the replay and the live check share the fill rule; the order shape is one per venue in one table. |
| P4 Green proves only what was tested | ✅ | A probe (R1–R10) must be recorded before any mainnet bot holds an entry; the fake exchange proves the state machine, not the exchange (§7). |
| P5 Apply before you invent | ✅ | Reuses `EPIC-039L` record-then-send/supervise, `find_order`, the idempotent client id, `resume_plan`, the user-stream reconcile, `grid_fill_rule`. Patterns named in `Docs/LEARNING/008`. |
| P6 Fix the mechanism | ✅ | Replaces "sample and hope" with an order the exchange holds; D6's display alone repeated the miss. |
| P7 Seam now, variant later | ✅ | `IBotKind.held_entry` now; a second kind, a post-only entry, an OTO bundle and a conditional entry are later variants with their docstring recipes. |
| P8 Ratchets only fall | ✅ | No test is weakened; the sampled-parity test stays for kinds and fallbacks that use the gate; guards are not touched by this design. |
| P9 Decide alone | ✅ | Not decided alone: real money, put to the owner (O1–O6); the owner's three points are recorded as theirs. |
| P10 Pyramid and units | ✅ | The conclusion leads; every number carries its unit (seconds, USDT, requests a minute) and is marked proposed or unverified. |
| P11 Prompt-grade artifacts | ✅ | Imperative decision rows, tables, one record, linked from the epic. |
| Reversible; no real money, dependency, setting, Engine, user data or secret | ❌ real money | Orders that can open a position; no dependency, setting, Engine file or secret is touched. Reversible: D15 and D12 make "off" the old behaviour. |

## 3. Options compared

Scores 1 (poor) to 5 (strong) are the author's judgement against the criteria; the sum is a tie-break, not a decision.

| Criterion | CR | A. Sampled gate + display (today) | B. Faster sampling / mark stream | **C. Held limit entry, stream + status check (recommended)** | D. Held conditional entry | E. C with an attached protective order (OTO/bracket) | F. Latch on a touch, enter at market |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| Catches every wick | CR-1 | 1 | 2 | 5 | 4 | 5 | 4 |
| Never worse than the trigger | CR-2 | 5 | 5 | 5 | 2 | 5 | 1 |
| No double buy, no orphan order | CR-3 | 5 | 5 | 3 | 2 | 2 | 3 |
| Worst case equals today's behaviour | CR-4 | 5 | 5 | 4 | 2 | 2 | 3 |
| Weight inside the existing ceiling | CR-5 | 5 | 2 | 4 | 4 | 4 | 5 |
| Reuses mechanisms, one port for every kind | CR-6 | 5 | 3 | 4 | 3 | 2 | 4 |
| Backtest enters where live enters | CR-7 | 4 | 4 | 4 | 2 | 3 | 3 |
| **Sum (of 35)** | | **30** | **26** | **29** | **19** | **23** | **23** |

A leads on the sum because it risks nothing, and it is the option that **fails the owner's goal** (CR-1 = 1, BUG-276 stays open as a miss). C is the only option that meets CR-1 and CR-2 at once; its CR-3 and CR-4 scores are what §4–§6 and D8–D15 are built to raise. B narrows the gap, never closes it, and costs weight on a venue with a reserve (`BOT-221`). E is the right later variant for Spot and Futures if the probe shows an attached protective order exists on the owner's account, and is not available to build now (⚠️). F buys above the limit: it breaks ADR 046 D1.

**Recommendation: C**, Spot first (D17), behind the owner's confirmation of scope (O5, recommended form B: probe and seam first), and the answers to O1–O3 and O6 before the slices that depend on them.

## 4. The design

### 4.1 The parts

| Part | Where (proposed) | Role |
| :--- | :--- | :--- |
| `IBotKind.held_entry` | `bots/contracts/i_bot_kind.py` | The kind's declaration: an intent or `None`. |
| `HeldEntryIntent`, `HeldEntryRecord` | `bots/contracts/held_entry_intent.py`, `held_entry_record.py` | The two values; the record is stored in the kind's runtime through one shared codec helper (⚠️ how `grid_runtime_codec.py` treats an unknown key is read in 049C before the codec is chosen). |
| `held_entry_fsm_matrix.py` | `bots/domain/` | The record's states and events: `SENDING`, `RESTING`, `PARTIAL`, `ENDING`, and the terminal `FILLED` and `ENDED(cause)`. |
| `held_entry_verdict` | `bots/domain/held_entry_verdict.py` | The pure function of §5: (record, evidence) → action. |
| `HeldEntryKeeper` | `bots/application/services/entry/` | Kind-neutral service on the bot's worker: `arm`, `on_stream_event`, `on_beat` (the 45 s check), `cancel`, `recover`. Takes the order gateway, `find_order`, the clock, the record store; knows no Grid word. |
| The Grid's two adapters | `kinds/grid/` | `GridKind.held_entry` (the intent from `plan(...)` at `entry_price`); the held-opening start (`resume_plan` over the fill). |

All of it runs on the bot's worker; the stream callbacks only enqueue (as `GridRangeEntry` does: "touched only on the bot's worker"). The 45 s check is a counter on the existing 5 s beat of `BotPriceWatch` (`CHECK_EVERY_SECONDS`), so there is no new thread or timer.

### 4.2 Sequence

```
Start/flat Resume ─► worker: price on the worse side? ─► arm: save record(SENDING, id1) ─► send LIMIT id1
        │                                                  │ answer lost → resend id1 (idempotent)
        ▼                                                  ▼
 AWAITING_RANGE (sampled gate OFF, H1)              RESTING ◄── stream: NEW
        │ stream: PARTIAL ► PARTIAL ► (partial rule, O2)
        │ stream/status: FILLED ──► entry_filled ──► STARTING: book fill ► [Futures: protective stop] ► ladder over holding ──► RUNNING
        │ stream/status: CANCELED|EXPIRED, executed 0 ──► verdict: replace (id2) | fall back ──► sampled gate ON + alert
        │ every 45 s, at host start, at stream CONNECTED: find_order(id) ──► same verdict
        │ Stop ─► cancel(id) ─► find_order(id) must be terminal ─► (executed>0 → the normal stop closes it) ─► STOPPED
```

### 4.3 Lifecycle interactions

| Event | Today | With a held entry |
| :--- | :--- | :--- |
| Start / flat Resume away from the trigger | `price_outside_range` → `AWAITING_RANGE`, nothing placed | the same transition, then `arm` (D6); at or past the trigger it starts as today |
| Price leaves the range while the order rests | nothing | **nothing**: the order stays (D2) |
| Fill | — | `entry_filled` → `STARTING` → held-opening → `RUNNING` (D11) |
| Host restart (`app_restart`) | `RECOVERING` (from the wait), reconcile proves the exchange holds nothing tagged | `RECOVERING`; the reconcile **first** reads the record's order by id and applies §5; the `entry_filled` cell is taken inside the reconcile after the lease, the budget and the explained exposure (D11); a tagged order **with no record** keeps today's `UNKNOWN_TAGGED_ORDER` → `HALTED` (it is not cancelled by the bot) |
| Stop | `STOPPING`, nothing to cancel, `STOPPED` | cancel by id, status read; `STOPPED` only when terminal; executed > 0 hands the holding to the ordinary stop, which closes it; a cancel that cannot be confirmed stays `STOPPING` ("an entry order may still stand, press Stop again", the existing retry row) |
| Emergency stop / `switch_off` / `halt` | `HALTED`, nothing to cancel | `HALTED`, the order is cancelled and its status read; if the cancel is not confirmed the record stays `ENDING`, the reason and one alert say an order may still stand, and a later fill is booked without a transition and alerted (D13); a later automated placement is refused (`opens_session = False`) |
| Delete | refused outside rest | unchanged; `exposure_left` names a live record |
| Edit | only at rest | unchanged: no record is live at rest, so no cancel-and-replace is needed |
| Resume of a flat bot | gate, then wait | the same, then `arm` |
| Pause | no row | no row |
| Host change (EPIC-045/047) | one writing host; a waiting bot holds nothing | ⚠️ a bot that moves host without being stopped would strand its order on the account: the move must be a Stop and a Start (to confirm in 049D by reading the host-move path; not read for this record) |
| Loss cap trips / trading off | the wait halts at `switch_off` | the same; the order is cancelled by the halt |

### 4.4 Balance, capital and preflight

The Start path's readiness already judges the plan at the trigger (`entry_price`; ADR 046 D5) and the budget caps at entry. A held entry moves that judgement from "the moment of entry" to "now": the owner budget registers at placement (D14), the capital is visible in a Start-check information row, and a short free balance degrades to the sampled gate instead of refusing. The open-order counts (the owner's 150-open-order cap, the venue's per-symbol cap) count the entry order; a ladder laid after the fill starts from zero open orders because the entry order is terminal by then.

## 5. The check: the verdict table

Evidence is one of: a stream event (`NEW`, `PARTIALLY_FILLED`, `FILLED`, `CANCELED`, `EXPIRED`, `REJECTED`), a **status read** by client id (the same set, plus `None` = the exchange holds no such id), or **unread** (error, rate limit, gate closed, outcome unknown). The pure function `held_entry_verdict(record, evidence)`:

| Record | Evidence | Action | Why |
| :--- | :--- | :--- | :--- |
| `SENDING` | status `NEW`/`PARTIALLY_FILLED` | adopt as `RESTING`/`PARTIAL`; **never resend** | the send went through, the answer was lost |
| `SENDING` | status `None` | resend the **same id**, at most 2 times, then fall back | meant to be an idempotent retry; ⚠️ valid only once R2 shows the exchange refuses or ignores a duplicate id (D7) |
| `SENDING` | `FILLED` | fill path | filled before it was acknowledged |
| any | **unread** | nothing; after 6 reads in a row unread (≈ 4.5 min) alert once "the entry order cannot be verified", then every hour, and the Bots screen says so | fail closed: unknown never places or cancels. The sampled gate stays **off** meanwhile (it would re-open the double buy), so a bot whose order the owner cancelled by hand may have neither until a read succeeds: O6 |
| `RESTING` | `NEW` | keep | — |
| `RESTING`/`PARTIAL` | `PARTIALLY_FILLED` (executed q) | partial path (O2) | — |
| `RESTING`/`PARTIAL` | `FILLED` | `entry_filled` | — |
| `RESTING` | `CANCELED`, executed 0, **not asked by the bot** | O3's rule (recommended: do not replace; fall back + alert) | an order the bot did not cancel was ended by someone, Binance or the owner |
| `RESTING` | `EXPIRED`, executed 0 | replace under D10, else fall back | an exchange act, not the owner's |
| `RESTING` | `REJECTED` | fall back + alert (no blind retry) | a refusal means the order cannot stand as designed |
| `RESTING`/`PARTIAL` | `CANCELED`/`EXPIRED`, executed q > 0 | partial path with q as the holding | what filled is held |
| `RESTING` | `None` | cancel by id, read status again; still `None` → **`HALTED` `ENTRY_UNKNOWN`** | an acknowledged order that vanished is an anomaly; replacing it could buy twice |
| `ENDING` (the bot cancelled) | `CANCELED`, executed 0 | terminal; sampled gate ON (stop/fallback) or replace (a planned replace) | the bot's own cancel |
| `ENDING` | `FILLED`/partial | fill/partial path | **a cancel racing a fill**: `already_gone` never meant "not filled" |
| `ENDING` | `None`/`already_gone` then status `None` | terminal, nothing filled | proven by the read, not by the cancel |

A replacement is placed only when every precondition of D10 holds, with a **new** id; the record keeps the list of ids of the episode.

## 6. Failure modes the design is attacked on

| # | Scenario | What would go wrong | Mitigation | Residual |
| :-- | :--- | :--- | :--- | :--- |
| F1 | Order filled, then "missing from the open list" | place again → bought twice | D9(a): absence is not evidence; only a status read counts; `FILLED` routes to the fill path | none by design; probe R6 |
| F2 | Cancel races a fill | `already_gone` read as "not filled" → sampled gate enters at market on top of the fill | D9(b): a status read follows every cancel; H1 keeps the gate off until terminal | probe R6 |
| F3 | Send times out | second order | the record's id is saved first; resend with the **same** id | needs R2: duplicate-id behaviour on each venue ⚠️ |
| F4 | Stream down, REST backstop slow | a fill unseen up to 45 s plus placement time | state it (below); stream-down halt rules unchanged; the 45 s constant is a proposal | window ≤ ≈ 45 s + the ladder's paced placement |
| F5 | Host down while the order fills (the owner's D3) | a position with no ladder, no stop | accepted by the owner; recovery detects it (§4.3); expiry backstop impossible (a `GTC`; a `GTD` is ⚠️) | **unprotected from the fill until the host runs *and* the `RECOVERING` bot is reconciled**: on a headless host `run --resume-recovering` returns a waiting bot (07-deployment); with the flag absent, until the owner presses Resume |
| F6 | Order fills below the range, bot's exits are off in the wait | `may_hold_exposure` is false for the wait, so a stop loss does not watch until `entry_filled` is processed | the fill transition is the first thing the worker does; the Futures stop is placed before the ladder (D11) | the same window as F4 |
| F7 | Orphan: the record is lost, the order stands | an entry with no bot | the boot reconcile keeps `UNKNOWN_TAGGED_ORDER` → `HALTED` and says the order stands; the bot does not cancel it | an owner act; a periodic orphan sweep is a later variant |
| F8 | Owner cancels by hand, bot replaces, owner cancels… | a loop | D10 bound (2, 60 s) and O3 (recommended: a cancel the bot did not ask for is the owner's will: no replace) | O3 |
| F9 | Weight: N bots × status reads, plus bursts | the gate closes to routine requests at 70 % | each read is `ROUTINE` and, when refused, *unread* (no action). Reads per minute per bot = 60 ÷ 45 ≈ **1.3**, ≤ 5 bots a venue ⇒ **≤ 7 reads/min** (≤ 14 requests/min if every id misses and Futures makes its second request). Weight per request ⚠️ unverified; at an assumed 10 weight a request the worst case is 140 weight/min against the 70 % line of Futures' 2,400-weight minute (1,680) | **Bursts the steady figure leaves out** (all `ROUTINE`, one venue at once after a stream gap): a read at host start, one at each stream `CONNECTED`, one after every cancel (D9b) and one in Stop. At the 5-bot cap a reconnect is ≤ 5 reads (≤ 10 requests) in one second, then the steady 7/min; Stop and a cancel add one read each. **Spot:** the same counts against the configured 6,000-weight minute (`SPOT_WEIGHT_LIMIT`, 70 % = 4,200); Spot's per-request weight is ⚠️ unverified, so at the same assumed 10 the worst steady case is ≈ 70 weight/min and a reconnect burst ≈ 100. Every refused read is *unread*, never an action. Measure in R3 before 049D builds the cadence |
| F10 | Two processes | the read-only copy places an order | only the writing host places or cancels; `boot()` of the read-only copy returns before any restore (🔵 stated in the 2026-10-27 record's §5, not read from code for this record: confirm in 049D) | — |
| F11 | The price gaps past the trigger and the order fills far better | surprising fill price | a limit's semantics: fills at the better price; the owner accepted below-range fills (D2) | O1 |
| F12 | Upgrade of the host with `q4ndgx` waiting | an order placed on a bot the owner did not re-Start | D15 | none |
| F13 | The user stream's fill event for an id the bot does not hold (late duplicate) | double booking | the router attributes by episode ids; trade-id keyed booking counts once | — |
| F14 | Reads stay *unread* for a long time (key revoked, a persistent `OrderOutcomeUnknownError`, the weight gate shut at ≥ 70 %) while the owner cancelled the order by hand | the bot has neither the order nor the sampled gate, and cannot tell | alert once after 6 unread reads (≈ 4.5 min), then every hour, and the Bots screen says "cannot verify the entry order"; the gate stays off because the order may still stand; what to do after N hours is O6 | **today's behaviour is not restored** until the order is proven terminal: stated, not hidden |

**The unprotected window, stated.** From the exchange's fill to the bot holding its ladder and (Futures) its protective stop: with the host up and the stream connected, the stream event plus the worker's queue plus the placing of the stop and then the paced ladder (the owner's caps are 250 ms between orders, so a 30-level ladder takes about 7–8 s; ✅ cap, ⚠️ end-to-end figure unmeasured); with the stream down, up to the 45 s check; with the host down, until the host runs and the bot is reconciled (F5). A Spot bot has no exchange-side stop at all in this window or after it (its stop loss is a software exit, `EPIC-039L` is Futures only): the same as any running Spot bot.

## 7. The testnet requirement

The 2026-10-27 record requires proof on a testnet before a mainnet bot holds an entry. **The owner's host has no testnet keys.** What must exist, and what each row needs, is in [`derisk/README.md`](../derisk/README.md): R1, R3 and R9 create no order and may run on mainnet with the keys already there; R2, R4–R8 and R10 place orders and need either **testnet keys (Spot testnet and Futures testnet, one key pair each, enrolled the way a mainnet key is, funded with the testnets' play money)** or, as the owner decides (O4), a few orders of the venue's minimum notional on mainnet at prices far from the market that cannot fill (placement, status, cancel, lock, weight) with the fill rows (R4–R6) left to a testnet. The fake exchange proves the state machine of §5; it is never evidence about Binance.

## 8. What changes outside the code (slice 8 writes it, this record does not)

- **`Docs/SPEC/SPEC-014_run_a_grid_bot.md`**: the Start-check wording and the waiting sentences name the held order; the entry rule says a held entry fills below the range lower edge ("range wins" holds only for the sampled gate); the order's states and alerts; the rows of the test table.
- **`Docs/MODULES/bots/`**: `state-machines.md` (the event `entry_filled` and its two cells, the held-entry record's matrix), `05-building-blocks.md` (the port, the keeper, the Grid's adapters), `06-runtime.md` (the sequences of §4.2, the worker, the 45 s check and its weight), `07-deployment.md` (downgrade: stop held-entry bots; `--resume-recovering` and the unprotected window), `08-concepts.md` (the record), `09-decisions.md` (the ADR row), `10-quality.md` (the probe rows).
- **Backtest**: `WaitingReplay` gains the held-entry rule of D16; `test_the_replay_and_the_live_bot_enter_on_the_same_step.py` keeps its sampled case and gains the held case; the result says which entry rule it used.
- **Vocabulary**: *Held entry* ([`Docs/VOCABULARY/README.md`](../../../../Docs/VOCABULARY/README.md)), added by this change.

## 9. Open questions (put to the owner in Vietnamese in the author session)

Each is in `report-rule.md` §2 form: current state, why it needs the owner, the options, the recommendation.

### O1 ❓ — A position held below the range after the fill (blocks 049E)
- **State.** The entry fills at the trigger (D2) and the price keeps falling below the range's lower edge. The bot now holds a position outside the range its ladder was designed for.
- **Why you decide.** It is real money and it is the case where "range wins" no longer protects you.
- **Options.** **A. Hold and lay a sell-only ladder** over the holding (the Resume's sizing: every level is above the price), stop loss and take profit as configured, and `on_range_exit` as you set it (`hold` idles, `close` closes at market). Cheapest, uses today's machinery; with `close` the bot would close at once at a loss (Start would warn about the combination). **B. Halt for you**: the bot holds the position (Futures: with its stop), stops everything else and alerts; you Resume (re-plans over the holding) or Stop. Safest, the position waits for you. **C. Close at once** at market: a certain loss equal to the distance, contradicts "still fills".
- **Recommendation: A**, with the Start warning for `close`; B for a Futures bot whose fill is already beyond its stop-loss price. Decision pending.

### O2 ❓ — The exact rule for a partial fill (blocks 049E)
- **State.** You said "ok" to the coordinating session raising it; that is consent to a rule, not the rule. The 2026-10-27 record's O4 (a bounded wait, then a rule) is the starting point.
- **Why you decide.** A partial fill is a position of a size the plan did not draw, and the choices differ in cost.
- **Proposed default.** **W = 60 s** after the first partial the rest keeps resting; at W the bot **cancels the rest**, reads the final executed quantity, then: if **≥ 50 %** of the intended quantity filled, it lays the ladder over what filled (`resume_plan`, as A of O1); if **< 50 %** it halts with `ENTRY_PARTIAL`, holding the partial, and alerts for your Resume or Stop. It never buys the rest at market (that would be above the limit). If the whole order fills inside W it is a full fill.
- **Alternatives.** Different W (30 s / 120 s); a different fraction (0 % always lay, 100 % never lay); "cancel the rest at once".
- **Question.** Confirm W = 60 s and the 50 % line, or give your numbers.

### O3 ❓ — What your manual cancel means (blocks 049D)
- **State.** The coordinating session's correction: place again on a cancelled, expired or rejected order, bounded, and never repeatedly after you cancelled it by hand. Binance reports a cancel without saying who cancelled ⚠️, so the bot can tell only "a cancel the bot did not ask for".
- **Options.** **A (recommended)**: a `CANCELED` the bot did not ask for is your will: the bot **never** replaces it, falls back to the sampled gate and alerts ("your entry order was cancelled; the bot watches by sampling; Stop and Start it to hold an order again"); an `EXPIRED` or `REJECTED` is replaced within the bound (2, 60 s) then falls back. **B**: replace a foreign cancel too, within the bound, then fall back: a Binance-side cancel (maintenance) heals itself, your own cancel returns once or twice. **C**: any foreign cancel halts the bot.
- **Recommendation: A**: an order you deleted must never come back; the cost is that a Binance-side cancel is not healed, and the bot is then no worse than today.

### O4 ❓ — The testnet requirement (blocks 049B, so every later slice)
- **State.** No testnet keys; the record demands proof before a mainnet bot holds an entry.
- **Options.** **A (recommended)**: create Spot-testnet and Futures-testnet keys and run the rows; the fill rows need it. **B**: run the order-creating rows on mainnet at the venue's minimum notional, far from the market so nothing fills, and run only the no-order rows (R1, R3, R9) otherwise: the fill, partial-fill and cancel-race rows (R4–R6) stay unproven, so the first mainnet bot would be the first real test of them.
- **Recommendation: A** for Spot first (D17); the owner's step is creating the keys and telling the author session when the keys are enrolled.

### O6 ❓ — A bot that cannot verify its order for a long time (blocks 049D)
- **State.** While an order may still stand the sampled gate is off (D8). If every read stays *unread* (a revoked key, a persistent outcome-unknown error, a closed weight gate), the bot has the order it cannot verify and no gate. The earlier wording "the worst case is today's behaviour" holds only once the order is proven terminal.
- **Why you decide.** Either choice risks money: turning the gate on may double-buy if the order still stands; leaving it off may miss an entry you cancelled by hand and expected the bot to catch.
- **Options.** **A (recommended)**: keep the gate off, alert every hour and show "cannot verify the entry order"; you decide (Stop, or fix the key). **B**: after 30 min of unread, try a cancel by id; if the cancel confirms or the exchange says gone and a status read then shows terminal with nothing filled, turn the gate on; if the cancel cannot be confirmed, stay as A. **C**: halt the bot after 30 min of unread, holding the order's record.
- **Recommendation: A for slice 1** (never acts on an unknown), **B** as a later variant once the probe shows how cancels behave.

### O5 ❓ — Scope confirmation (blocks 049C onward)
- **State.** The 2026-10-27 record says the owner confirms the final scope of the exchange-held entry in their own words before D1–D5 are built. This record proposes D4–D17.
- **Why you decide.** It places real orders on your account; nothing in 049C–049H is `Ready` until you do.
- **Options.** **A**: confirm all of D4–D17 as proposed, slice by slice, with O1–O4 and O6 settled before the slices they block. **B (recommended)**: confirm only the probe (049B) and the seam (049C) now, then the Spot slice (049D–049E) after the probe's verdicts, and Futures (049F) later: nothing places an order until the exchange facts are in. **C**: decline; the sampled gate and the display of the best price heard (BOT-236) stay as they are.
- **Recommendation: B**: the cost is one more owner confirmation; it keeps every order-placing slice behind real evidence.

## 10. Alternatives considered

| Alternative | Why it lost |
| :--- | :--- |
| Latch on a touch, enter at market | buys above the limit; ADR 046 D1 |
| "Touch plus fresh price still inside the band" | safe, but the recovered wick of BUG-276 still enters nothing |
| Poll the mark faster / mark kline stream | narrows, never closes; weight on a venue with a reserve (`BOT-221`) |
| Conditional market entry | market fill after the touch, mark trigger, endpoint ⚠️ |
| Open-orders list as the check ("not there, place again") | double-buys when the order filled; the coordinating session's correction |
| A new lifecycle state `HOLDING_ENTRY` | the same rows, watches and restart as `AWAITING_RANGE` (the reason ADR 046 gave); the record carries the sub-state |
| One status read per bot every 5 s | 9× the weight for no gain once the stream is primary |

## 11. Implementation evidence

| Decision | Delivery task | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1–D3 | none: the owner's direction | Recorded | the quotes of §2 |
| D4, D7, D9 | [EPIC-049C](../incomplete/EPIC-049C_the_seam_the_record_and_the_verdict.md) | Not started (Draft) | Not yet verified |
| D5, D6, D8, D10, D12, D14, D15 | [EPIC-049D](../incomplete/EPIC-049D_a_spot_grid_holds_its_entry.md) | Not started (Draft) | Not yet verified |
| D11, D13, O1–O3 | [EPIC-049E](../incomplete/EPIC-049E_the_fill_the_restart_and_the_stop.md) | Not started (Draft) | Not yet verified |
| D5 (Futures), D11 stop-first | [EPIC-049F](../incomplete/EPIC-049F_a_futures_grid_holds_its_entry.md) | Not started (Draft) | Not yet verified |
| D16 | [EPIC-049G](../incomplete/EPIC-049G_the_replay_enters_where_the_live_bot_enters.md) | Not started (Draft) | Not yet verified |
| §8 | [EPIC-049H](../incomplete/EPIC-049H_the_surfaces_and_the_docs.md) | Not started (Draft) | Not yet verified |
| §7 | [EPIC-049B](../incomplete/EPIC-049B_the_probe_on_the_exchange.md) | Not started (Draft) | Not yet verified |
