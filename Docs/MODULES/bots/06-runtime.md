Status: Current

# `bots` — 6. Runtime

*What happens, step by step, on the journeys that matter?* Each journey has its own picture, drawn by
hand; the steps below cite the code that runs them. The states named are the lifecycle's
([`state-machines.md`](state-machines.md)). Design: ADR 029 §3.3 and §3.4, design 038 §5, design 039
§9 ([`09-decisions.md`](09-decisions.md)).

## Built: Start

[`diagrams/06-start.puml`](diagrams/06-start.puml) — *what happens, in order, when the owner starts a
Grid bot, and on which thread?*

The use case (`bots/application/use_cases/start_bot/handler.py` → `StartBotCommandHandler.execute`)
refuses a closed venue, an unconfirmed Mainnet start and an unready bot (among the readiness items: another
active bot on the **same venue and symbol**, a venue already running its cap of bots, and a bot of the venue
still `RECOVERING`, all three from `.../lifecycle/other_active_bot.py` → `other_active_bot`, `venue_is_full`,
`venue_recovering`, `occupancy_of`; ADR 029 D20 as `EPIC-029J1a` made it per venue and `EPIC-029J1b` per symbol
with the cap `.../domain/venue_bot_cap.py` → `MAX_ACTIVE_BOTS_PER_VENUE`; a bot on another venue does not
count, and a file the store refused counts on every venue and symbol), then asks the runner to start (`.../bot_runner.py` → `BotRunner.start`). The runner works **on the caller's thread**: it
retires the earlier run's worker, so no task of that run can save over the new one, applies `start`
(`STARTING`, not yet saved), and asks the Grid's preconditions (`.../grid_start_preconditions.py` →
`GridStartPreconditions.check`) to re-read the parameters, claim the symbol, open the order session
(`.../order_session_opening.py` → `order_session_refusal`) and register the owner budget. Before the lease, `GridStartPreconditions` reads the symbol's open orders and refuses when one carries a bot tag no bot of the store holds (`.../grid_start_preconditions.py` → `GridStartPreconditions.check`; `.../other_owner_orders.py` → `other_owner_tags`; `BUG-259`): another copy of the app trades the account. A refusal
goes back to the caller with nothing saved and nothing queued. Only once they pass does the runner
save the bot `STARTING` and queue `start` on a fresh worker. On the worker the executor plans and
places the ladder (`.../grid_executor.py` → `GridExecutor._run_start`; `.../grid_start_sequence.py` →
`GridStartSequence.run`): once the opening is counted from the exchange, its fills are booked into the runtime from the order history before the stop and the ladder (`.../opening_fills_booking.py` → `OpeningFillsBooking.book`; `BUG-258`; the stream's report of the same trade is then counted once), and `ladder_ready` moves the bot to `RUNNING`. The order-session opening and
the budget registration are calls to `trading` the caller waits on.

## Built: a Grid started away from its range waits (EPIC-044B)

*What does a Grid do when it is started with the price outside its range, and what lays its
ladder?* The owner's rule of 2026-10-21: it starts, places nothing and holds nothing, and lays its
ladder as a normal start would once the price is inside; for every direction, on Spot and Futures.

```mermaid
sequenceDiagram
    participant Runner as BotRunner
    participant Exec as GridExecutor (worker)
    participant Entry as GridRangeEntry
    participant Price as GridPriceReaction
    participant Venue as Exchange
    Runner->>Exec: start (lease, session, budget held; STARTING saved)
    Exec->>Entry: waits_for_the_range(price)
    Note over Entry: price outside: price_outside_range, nothing sent
    Entry-->>Exec: AWAITING_RANGE
    loop each price the exits are judged on (Spot last trade, Futures mark)
        Price->>Entry: on_price(price)
        Note over Entry: outside: nothing. Inside: at most one book read per 5 s
    end
    Entry->>Venue: read the book price fresh
    Entry->>Entry: symbol trades, budget registers, sizing clears the minimum and the cap, readiness
    Entry->>Exec: range_entered (STARTING), then GridStartSequence.run at that price
    Exec->>Venue: opening trade and ladder, exactly as a normal start
```

The wait is `AWAITING_RANGE` (`bots/domain/bot_lifecycle_fsm_matrix.py` → `BotLifecycleState`). The
first Start decides in `bots/application/kinds/grid/grid_executor.py` → `GridExecutor._run_start`,
which asks `bots/application/kinds/grid/watch/grid_range_entry.py` → `GridRangeEntry.waits_for_the_range`. While it waits, every price the exits are judged on reaches
`GridRangeEntry.on_price` through `GridPriceReaction` (the streamed last price on Spot, the mark on a
position venue); a price inside the range (`range_position`, bounds included) starts one attempt, at
most one per `ENTRY_READ_EVERY_SECONDS` (30 s after a deferral). The attempt confirms the trigger with
the book price read fresh, then runs the entry pre-checks **before** any transition: the symbol's
status (`SymbolStatusGate.read`), the owner budget registered again, the ladder's sizing against the
exchange minimum and trading's cap, and the readiness the Bots screen shows (`IEntryReadiness`,
`BotEntryReadiness`: the balance and the plan's verdicts at this price). A refusal of the plan halts the
bot with `ENTRY_REFUSED`; a cause that passes (trading off, the symbol not in TRADING, a rate limit, a
price that cannot be read, the venue not readable) keeps it waiting and is told once. Only then
`range_entered` takes the bot to `STARTING` and `GridStartSequence.run` lays the ladder; whatever that
sequence meets follows `STARTING`'s rows and its own reasons. A price that flickers across a bound
writes no journal row and no log line per beat. When the ladder is laid and the bot is `RUNNING`,
`GridRangeEntry._tell_the_ladder_is_laid` publishes one `BotRangeEnteredEvent` (price, range, orders
laid), which the owner receives as one alert; an entry that ends in a halt publishes none. While it
waits the bot keeps the price it hears as its last, so the Plan, `bot show` and the heartbeat say
"last price Z, N s ago".

Stop loss, take profit, the range-exit close, the stale-feed halt, the rate-limit halt and the
protective-stop supervision do nothing while the bot waits (`BotRunState.may_hold_exposure`); after an
entry the range-exit close skips exactly one mark beat so a mark on a bound cannot open and close the
position in two beats (`GridPriceReaction`). A Resume of a bot that holds nothing, with the price
outside the range, waits instead of laying a ladder (`GridResumeSequence.propose`).

## Built: a waiting Grid holds its entry as an order (EPIC-049D; no kind opts in yet)

When a Grid starts to wait (`PRICE_OUTSIDE_RANGE`, from a Start or a flat Resume) its kind may declare an
entry order (`IHeldEntrySource.intent_at`); with the default source, which every bot has until `EPIC-049E`,
nothing below happens. `GridHeldEntry.arm` judges the arm first (`held_entry_arming.py` → `judge_arm`: the
price strictly on the worse side of the trigger, the exchange's price band, the free balance, trading on, the
owner budget registered), then `HeldEntryKeeper.arm` saves the record `SENDING` and sends the limit under that
saved id. While the record owns the entry `GridRangeEntry.on_price` returns before the sampled gate (H1).

The check is the verdict table (`held_entry_verdict.py` → `held_entry_verdict`) driven by one read of the order
by client id (`BotAccountReads.read_order`, keeping "no such order" apart from "could not ask"): every 45 s
(9 beats of the price watch), every beat while a send's answer is lost or a cancel is pending, and every 30 minutes
whenever six reads in a row were unread (in any state) or the order could not be found after the search; a notice
that would repeat is said once. A record is saved before the order or a cancel is sent, and nothing is sent when
the store did not take it. The read carries no priority, so it is routine in `exchange_call_policy` and a closed
weight gate refuses it. The user stream only prompts a read (`GridHeldEntry.on_order_mentioned`);
the read decides. A read costs one status request (4 weight on Spot, probe R3): five waiting bots cost at most
seven reads a minute. A resend of a lost answer waits for `sent_at` + `recvWindow` (5 s) + 5 s and two reads of
"none"; a replacement is a new client id, at most twice and 60 s apart; a cancel the bot did not ask for is never
replaced. Everything ends in the sampled gate with one `BotHeldEntryEvent`, except an order that may still
stand, which keeps the gate off and says so.

## Built: a held entry that fills (EPIC-049E; no kind opts in yet)

The held entry's client ids are registered with the run as opening orders (`OffLadderOrders.add_opening`, from
`GridHeldEntryHost.save_record`), so a fill reported by the stream, or read from the order history by
`OpeningFillsBooking`, is booked into the run **once by trade id** like an opening slice's. The status read decides
the record: `FILLED`, or an end with a quantity executed, is a *settled* fill (`GridHeldEntry.holds_a_settled_fill`);
a `PARTIAL` order may still fill, so no ladder is laid (decision D19). The bot holds exposure from the first fill:
`may_hold_exposure(…, holds_fill=True)` (`BotRunState` reads it from the record), so the stop loss watches a bot that
is still in `AWAITING_RANGE` (`_WATCHES_EXITS` names that state; `may_hold_exposure` decides), and the range-exit close
never acts on it (O1b = A). The same rule subjects a waiting bot that holds a fill to the watches of a bot that holds
one (`exposure_watched`): the stale-feed halt, the terms refresh, the key probe and the liquidation watch.

`GridHeldEntry.settle(price)`, called with every price the waiting bot hears and after the keeper acted: outside the
range the bot is left alone (D18); inside it, with the symbol trading, it books what the history holds and waits until the run has counted the fill (a holding of zero, or under 99 % of
the executed quantity, never passes: a ladder over an unbooked fill would be sized to the whole capital again), then
releases the record through the keeper, takes `entry_filled` to `STARTING` and `GridStartSequence.run_held_opening` lays the Resume's ladder over what
it holds (`resume_plan`: SELLs sized to the holding, BUYs to the capital left), with **no market order**. A Stop in the
wait already cancels every tagged order, the entry's included, and sells the holding (`GridStopSequence`).

## Built: the stop-to-liquidation floor (`BOT-227`)

*How far before its estimated liquidation must a Futures exit sit?* At least the larger of the owner's 1 % of the exit and half a daily ATR (`bots/domain/grid/futures_liq_gap_floor.py` → `liq_gap_floor`; the thresholds `FuturesGridThresholds.min_liq_gap_ratio`, `min_liq_gap_atr`): the ATR can only raise the floor. The Plan (`bots/domain/grid/futures_grid_checks.py` → `judge_futures_plan`) and the Start (`bots/application/services/venue/futures_start_checks.py` → `FuturesStartChecks.refusal`) call the same function, with the ATR one reader gives both (`bots/application/kinds/grid/daily_atr_reader.py` → `DailyAtrReader.read`: the stored daily candles of the venue's own market, never fetched). Candles missing, fewer than 15, or with the newest over two days old give no ATR, and the floor is the 1 % alone: the refusal's words and a `[plan-risk]` line say so (`FuturesStartReads.daily_atr_reading`). Decision: `Tasks/epics/EPIC-039_futures_venue_profile/DECISION_2026-10-22_the_liquidation_floor_follows_the_daily_atr.md`. **Limit:** the multiple is proposed, not yet confirmed by the owner.

## Built: several bots on one venue

*Which resources do the bots of one venue share, and what stops them using them all?* (`EPIC-029J1b`;
the measurements are in the task file's §5a.)

- **Per bot:** its executor and worker thread, its price stream, its owner budget and books, its
  lease on its symbol. A tick reaches the executors of its own symbol only: `BotEventRouter.on_tick`
  filters by symbol and venue before anything is queued (about 50 µs a tick, the same at 1, 5 and 20
  bots). A fill is routed by the client order id's tag, a funding charge by symbol.
- **Per venue:** the request-weight gate (`ExchangeCallPolicy` / `RateLimitGate`, one per
  `VenueSessions`), the order session (and so the Emergency Stop, which halts every bot of the venue
  through `BotExecutors.on_venue`), the user-data stream, and since `EPIC-029J1b` the order pacer:
  `VenueOrderPacers` hands every bot of a venue the same `MonotonicOrderPacer`, which reserves a turn
  under a lock, so the venue's orders keep the budget's spacing and stay inside its rate (`OrderPacing`,
  read off the budget by `grid_pacing`; `BUG-238`) whichever bot sends them. A turn is the later of the
  spacing after the previous turn and the window after the turn `max_orders` places back, so a ladder
  longer than the 60 orders a minute is laid at that rate instead of being refused `owner_budget_rate`
  at its 61st order. The pacer keeps its window `STAMP_JITTER` (2 s) longer than trading's, because
  trading stamps an order a moment after the turn. Only the orders that build a ladder or open a position take a turn (`BotOrderGateway._submit_paced`); protective stops and exits do not, so none waits behind a neighbour's ladder.
  **Limits:** (1) The figures are one owner's (a budget's rate and spacing) applied to the whole venue,
  so two bots of a venue share 60 orders a minute where trading allows each 60, and a second bot's
  opening can wait behind its neighbour's ladder; this is the conservative side, accepted for now.
  (2) A wait for the window blocks the bot's worker for at most one window: a Stop asked meanwhile is
  heard only after the wait, and the order that waited is still sent (`GridStartSequence._place` asks
  `stop_asked` before the wait, not after), then the stop cancels it with the rest of the ladder.
  (3) Exits (`market_sell`, `market_reduce_only`) take no turn: they are sent as a close, which trading
  judges by the inventory or the exposure and not by the spacing or the rate that pace placements
  (`BUG-241`; a Spot exit answers to the inventory check only), and it still counts in the window.
  (4) The pacer is a forecast, not the judge (`BUG-254`): it spaces the bot's turns, and trading stamps an
  order when it judges it, a moment after the turn that differs from order to order (a sleep that
  overshoots, the handler's lock, a terms read), so two stamps can be closer than the two turns however
  exactly the turns are spaced. Trading's verdict is the one that counts, and the owner budget's own
  pacing is "not yet" to a bot, not a refusal (bar one case below): `classify_submit` reads `owner_budget_spacing` as `PACED`
  (`pacing_outcome`), and `send_paced` takes another turn, a spacing later, and sends again, up to
  `PACING_RETRIES` (3) times; a spacing that kept missing and an `owner_budget_rate` refusal (the window
  moved on short of the pacer's `STAMP_JITTER` margin) are answered `RATE_LIMITED`, the pause a bot waits
  out in AWAITING_RECOVERY and resumes from like the exchange's (`EPIC-042F`), and neither is a
  `start_refused` that closes the position. **Price paid:** a rate pause lasts the budget's window (the facts name no oldest send). A pause after the opening's first slice filled stays a refusal (`opening_outcome`), the app's own and the exchange's (`BUG-256`) alike: a resume re-derives the ladder from the position held and does not finish the opening, so it would run a smaller grid than the plan (the journey ends RUNNING with 0.006 of 0.012 and one upper level short); the start closes as before (during the exchange's pause nothing can be sent, so the close waits for the pause's end like any stop, and no stop stands over the half position meanwhile). A pause anywhere else resumes by itself to the full position, ladder and stop (locked by a journey).
- **The account's positions, read once a beat for the venue** (`BOT-184`). `positionRisk` without a symbol
  is one request for the whole account (weight 5), and an idle Futures bot read it twice a beat (its
  risk watch and its protective-stop check): 120 weight a minute for one bot, 2,405 for twenty.
  `SharedPositionReads.of(venue)` hands every bot of a venue the same `VenuePositionReads`
  (`bots/application/services/risk/`), one lock around one read: the first bot of a beat reads, the rest
  of that sweep take its reading, which is served for at most half a beat (`SHARED_READING_MAX_AGE_SECONDS`)
  and dropped by every order or cancel this app sends on the venue (`BotOrderGateway`, before the call and after it; a read in flight is not kept, by a generation each read carries) and by every fill a bot hears (`GridFacts.on_fill`); `invalidate()` never waits for a read (two locks). Only the
  idle watches ask it (`PositionRiskSnapshots`, and `BotAccountReads.watched_position` for
  `ProtectiveStopService.supervise`); a confirmation (a close, a divergence recheck, a start, a coverage
  read) calls `BotAccountReads.position` and reads the account itself. A failed read is raised and not
  kept. Measured on the fake exchange (`test_many_bots_on_one_venue_cost_on_the_fake_exchange.py`): an
  idle minute reads the positions 60 weight whether there are 1, 5 or 20 bots (it was 120, 600, 2,405),
  and the idle bot costs 115, 67 and 58 weight a minute at 1, 5 and 20 (it was 175 at each). A stop that left the open list is judged on the account's own read (`ProtectiveStopService._explain_absence`), never on the beat's, so a stop that ran just after a beat's read is told as triggered.
- **The symbol's mark price, read once a beat for the bot's two watches** (`BOT-221`). The exit watch
  (`GridMarkExit`) and the risk watch (`PositionRiskSnapshots`) of one bot each read the symbol's
  `premiumIndex` every beat: two requests (weight 1 each). `SharedMarkReads.of(venue, symbol)` hands
  both the same `BoundedAgeReading` (`bots/application/services/risk/`, the mechanism `VenuePositionReads`
  also stands on), reached through `BotAccountReads.shared_mark` by `WatchedMarkSource`. It is
  served for at most half a beat, dropped by every order or cancel the bot sends and every fill it
  hears (`BotAccountReads.account_changed`, the same call that drops the positions), and a failed
  read is raised and not kept. Two bots never hold one symbol of a venue (`other_active_bot`), so
  today the sharers are the two watches of one bot, not several bots: an idle bot costs 103, 55 and 46
  weight at 1, 5 and 20 (it was 115, 67, 58). **Not shared on purpose:** the mark a protective stop is placed on (`ExchangeMarkSource` reads it now: a placement is a confirmation); the open orders and open algo
  orders (`BotAccountReads.protective_orders`, one read a beat, no second reader on the symbol, so
  sharing saves nothing and would sit between the bot and the question whether its stop still stands);
  and every confirmation. **Limit:** what an idle bot still costs is symbol-scoped and linear in the
  bots; the next lever is `premiumIndex` without a symbol (weight 10 for every symbol, worth it only
  above about ten bots on a venue, past today's cap).
- **A reserve of weight for the reads that guard exits** (`BOT-226`, `BUG-247` option C). The venue's gate
  closes at 70 % of the minute's weight (`SOFT_WEIGHT_RATIO`); two wide ladders placed in one minute
  reached it and left every bot's position, mark and open-stop reads refused until the minute turned,
  so no stop loss or take profit was judged. The gate now has two lines. At 70 % it closes to *routine*
  requests (`RequestPriority.ROUTINE`: ladder placement, reconciliation, housekeeping, a screen's
  refresh, a start's checks), as before. A read that guards an exit (`EXIT_GUARD`) still passes up to
  90 % (`HARD_WEIGHT_RATIO`, 480 of Futures' 2,400), where the gate closes to everything, as a 429
  does; a 429 or a 418 closes it to the guards at once. What is a guard is classed at the three ports
  that serve the facts, never by call site: `BotAccountReads.position`, `protective_orders`,
  `read_mark_price` and the venue's shared position reading (`SharedPositionReads`) name `EXIT_GUARD`;
  `ladder_orders` and every other read keep the default. The query handler carries the priority to the
  session (`prioritised`, a `ContextVar` scope, because `ITradingClient` stays unchanged) and
  `ExchangeCallPolicy` reads it; only the three handlers open the scope (an architecture guard).
  Orders and cancels are never guards, and the owner's caps (150 open orders, 60 orders a minute,
  250 ms spacing) are the pacer's and the budget's, untouched. **Limits:** (1) the reserve is spent
  by the guards of all the venue's bots. An idle minute of them weighs 96, 240 and about 780 at 1, 5
  and 20 bots (positions 60 for the venue, then 36 a bot: mark 12, open orders 12, open algo orders
  12; `test_many_bots_on_one_venue_cost_on_the_fake_exchange.py -k "measured and idle"`), against the
  reserve's 480: the cap is five active bots a venue (`MAX_ACTIVE_BOTS_PER_VENUE`), so the reserve serves every
  bot the cap allows through a pause that begins at the top of the minute; were the cap lifted to
  20, the reserve would last about 37 s of it and the hard line would then hold the guards too. (2) The weight is
  known only from the answer's header, so requests already in flight when the header crosses a line
  still land: the 10 % above the hard line is for them. (3) A guard refused at the hard line is
  unchanged from before: the bot's exits wait for the minute's end. (4) 90 % is later than `BUG-216`
  found right for the soft line, and is safe because above 70 % no routine chain starts: each of its
  requests meets the gate on its own and a chain stops at its next one, so what is in flight at 90 %
  is the guard reads of at most five bots (1 to 5 weight each) and single routine requests, inside
  the 240 weight above the line; the owner confirms the figure. (5) The coverage read of the run host
  (`StopCoverageReader`, which decides between leaving and closing a flat bot) is a ladder read and
  stays routine: in the reserve it answers "unread", while the position and the stops are read.
- **A rate limit one bot meets** closes the venue's gate for every caller. A neighbour that needs an
  order halts `RATE_LIMITED` at that order and waits for the pause in `AWAITING_RECOVERY`; a neighbour
  that only reads says so and keeps its ladder (`GridRateLimitPause`, `GridRiskWatch`). Every waiting
  bot of the venue attempts on the same beat of the price watch once the pause is over and the
  `AUTO_RESUME_MARGIN` has passed (see "The exchange's pause" below).
- **What caps it:** `other_active_bot` (one bot per venue and symbol), `venue_is_full` (at most
  `MAX_ACTIVE_BOTS_PER_VENUE`), `venue_recovering` (no Start while a bot of the venue waits to
  recover: its orders and budget are reconciled only by its own Resume, so nothing new starts beside that
  unverified exposure; a Start's session opening resumes no other bot, `BOT-183`, `BOT-197`, `BOT-201`).

## Built: a fill

[`diagrams/06-fill.puml`](diagrams/06-fill.puml) — *what happens when one of a bot's orders fills?*

The router (`.../bot_event_router.py` → `BotEventRouter.on_fill`) gives the fill to `GridFacts`,
which ignores one already counted and books the rest on the bot's worker (`.../grid_facts.py` →
`GridFacts.on_fill`, `GridFacts._apply_fill`). A filled level lays its counter order one level away
and returns to `EMPTY` (`settled`, the level machine in [`state-machines.md`](state-machines.md)), and
the bot's run state saves the new runtime. **The counter is on record before it is sent (`BUG-266`).**
The runtime saved with the fact also lists each order about to be sent as owed, in `held` (`bots/domain/grid/grid_owed_orders.py` → `owing`;
`bots/application/kinds/grid/grid_ladder_placer.py` → `GridLadderPlacer.save_owing`), and the placer settles the entry in the one save
that records the placement (`GridLadderPlacer._place`, `settled_intent`). The pairing of a counter SELL (the BUY it completes) lives only in
the bot's record, so a death or a request that raised while the order was live would otherwise leave an order the restart's reconcile
adopts with no pairing, its fill closing no cycle. A death between the send and that save is what it covers: the restart is RECOVERING, the reconcile's `adopted` moves the entry's pairing onto the live order it finds, and `release_held` places the order if it never reached the exchange. A request that raised (`FAULT`) settles the entry like any answer: the bot goes to ERROR, whose only exit is a Stop that cancels the order. **Limit:**
an order that filled while the app was down is not in the open list the reconcile reads, so it is not found; the inventory check halts
the bot on the difference, as before. Once the runtime is saved, one `BotOrderFilledEvent` is published for
each order the fact filled whole (`bots/domain/grid/grid_reactions.py` → `Reaction.filled`;
`bots/application/kinds/grid/grid_fill_announcer.py` → `GridFillAnnouncer.announce`; BOT-189): a partial fill and a trade already counted publish nothing, and
the `alerting` module words the rest.

**The exit's result (`BOT-190`).** An exit's market slices are sent inside the stop, which then confirms
STOPPED; each slice fills later, as a fact on the bot's queue, and is booked by `_apply_fill` with
`book_exit_fill`. So the run's result is final only after the last of them. Right after it books an exit
slice's fill, `GridFacts` asks (`bots/application/kinds/grid/grid_exit_report.py` → `GridExitReport.after_exit_fill`)
whether what the run still holds is dust, as the stop treats it (`bots/domain/grid/exit_dust.py` →
`is_exit_dust`: under one market step; on Spot also worth less than the minimum notional). If it is, it
publishes one `BotExitClosedEvent` with the run id, the stop's reason and the books' figures, fee
included; the slices sent are counted (`OffLadderOrders.exits_sent`), so the last slice's further trades
publish nothing. It is a notification after the booking: it orders, cancels, sizes and confirms nothing,
and `GridStopSequence` is unchanged. Spot's base sale and the Futures reduce-only close are both exit
slices, so one path covers both. Nothing is published before a stop has begun (`runtime.reason` is unset): the exchange-side protective stop is registered as an exit slice, and its fill is booked while the bot is still RUNNING, so the call comes after `_supervise_protection` and waits for the stop to give the exit its reason. An exit that sold nothing (a base kept as dust) books no fill and
publishes nothing, and a restart in the middle of an exit forgets the slices it sent, so that exit is not
told.

The stream hands over fills in the order it chooses, not always the order the exchange made them
(`BUG-225`). A counter order whose level the ledger still shows occupied is therefore not yet a
duplicate: `GridBlockedCounter` (`.../grid_blocked_counter.py` → `GridBlockedCounter.on_fill`) reads
the order in the way once from the exchange (`BotAccountReads.order_status`, uncached). If it is
filled, the fill that owes the counter is parked and replayed right after that order's own fill is
applied; if it is cancelled or expired with nothing executed, the level is freed and the counter
retried; if it is still open, or the read fails, the `DUPLICATE_LEVEL_ORDER` halt stands. A parked
fill is in memory only: a restart or a stream gap reconciles from history in the exchange's order
(`BUG-214`).

## Built: Stop

[`diagrams/06-stop.puml`](diagrams/06-stop.puml) — *what does the owner's Stop do, and when is a bot
really STOPPED?*

The use case (`.../stop_bot/handler.py` → `StopBotCommandHandler.execute`) goes through
`GridStopper` (`.../grid_stopper.py` → `GridStopper.run`), which moves the bot to `STOPPING`, to
`GridStopSequence` (`.../grid_stop_sequence.py` → `GridStopSequence.run`): it registers the budget
again, cancels every order carrying the bot's tag, keeps or closes the exposure (the owner's choice;
a stop loss or take profit forces *close*), and reads the open orders again. Only zero tagged orders
raise `stop_confirmed`; anything else leaves the bot `STOPPING`, saying why, never reported stopped
early. The close is sent as a close purpose (`.../bot_order_gateway.py` →
`BotOrderGateway.market_reduce_only`), so `trading`'s owner budget does not count it among the bot's
open orders: the stop's own cancelled orders, which the exchange's open-orders list may still show
when the budget is registered again, never refuse it. A cancel that finds no such order (`-2011`) is
`OrderOutcomeKind.GONE` (`.../order_outcome.py` → `OrderOutcomeKind`, `is_order_gone`, `classify_cancel`; `trading` answers the refusal as a value, `src/modules/trading/contracts/cancel_order_result.py` → `CancelOrderResult`, so the command dispatcher does not log it as a failed command, `BUG-226`), which the
ladder's housekeeping counts as cancelled (`.../grid_housekeeping.py` →
`GridHousekeeping._ended_meanwhile`), not a fault. The automatic retries wait on `STOP_RETRY_DELAYS` ([`10-quality.md`](10-quality.md)); when
they are used up the bot publishes `BotStopGaveUpEvent` (`.../grid_stop_retry.py` →
`GridStopRetry._exhausted`), which `alerting` carries to the owner.

## Built: Emergency Stop

[`diagrams/06-emergency-stop.puml`](diagrams/06-emergency-stop.puml) — *what does an Emergency Stop on
the trading desk do to a running bot?*

The stop is `trading`'s (`src/modules/trading/application/session/emergency_stop/handler.py` →
`EmergencyStopCommandHandler`): it disables trading on the venue, publishes
`TradingSwitchChangedEvent` with the cause `EMERGENCY_STOP` before any order is read (ADR 029 D7, so a
bot learns of it before its cancels reach it), cancels every open order and closes every position (on
Spot, sells what was bought above the session's baseline). On Futures the order is the safety
(`.../emergency_stop/futures_stop_steps.py` → `cancel_regular_orders`, `close_all_futures_positions`,
`cancel_conditional_orders_of_flat_symbols`): the regular orders first, so the ladder cannot refill; then
the close; then the conditional orders of each symbol a fresh read shows flat. A close that fails leaves
the protective stop standing over the position and the result names the symbol (decision D11, the owner's
O1). The router hands the switch to every bot on
the venue (`.../bot_event_router.py` → `BotEventRouter.on_switch`), and a bot that is `STARTING`,
`RUNNING` or `PAUSED` goes `switch_off` → `HALTED`, its reason naming the Emergency Stop
(`.../grid_facts.py` → `GridFacts._apply_switch`). A `STOPPING` bot waits in `STOPPING` and runs its
stop again when trading is enabled (`GridStopper.after_switch_on`). An order a bot sends while the
session is closed is refused, and the bot halts rather than faults (`.../bot_order_gateway.py` →
`BotOrderGateway`).

## Built: the account-level loss cap

*What happens when the day's loss across the host's bots reaches the owner's figure?* (`EPIC-026L`,
decision N3.) The parts are in [`05-building-blocks.md`](05-building-blocks.md).

1. **Sample.** Every `SAMPLE_EVERY_SECONDS` the bots ticker calls `AccountLossCap.sample`
   (`bots/application/services/loss_cap/account_loss_cap.py` → `AccountLossCap.sample`). The sampler
   reads the status report and turns each bot into a `BotObservation`: its run's result
   (`RunEarnings.total_pnl`, realised plus unrealised at the price the bot last saved, at most
   `MARK_PRICE_SAVE_SECONDS` old) or *unknown*.
2. **Add up.** `LossCapLedger.observe` keeps, per bot, the result when the ledger first saw the run
   (its baseline) and the latest; a new run banks the old run's day; a deleted bot keeps what it
   lost. The day is the sum, from 00:00 UTC; at midnight the ledger starts again.
3. **Decide.** `loss_reached` (the loss is at or beyond the figure) or `unjudged_too_long` (a bot that
   may hold risk has had no result for `UNJUDGED_TRIP_AFTER`, the bots could not be read, or a bot
   file is refused). No figure set: nothing is judged.
4. **Trip, in this order.** The trip is written to `loss_cap.json` first; then
   `LossCapStopper.stop_all` dispatches `StopBotCommand` for every bot not at rest (the Bots tab's own
   Stop; a position venue closes at market, the only form it accepts, any other keeps its base);
   then `AccountLossCapTrippedEvent` is published and `alerting` sends the CRITICAL alert. A record that
   cannot be written is logged at ERROR and the trip holds in memory: the stops and the alert still go.
5. **Stay down.** `BotRunner.start` and `resume` refuse with `BotRefusal.LOSS_CAP_TRIPPED` while the
   record holds a trip; every later sample stops a bot that got going by a path that does not ask the
   runner (a halt recovery, for one) and asks again for a stop that was refused. A restart reads the
   record and stays tripped; so does a day roll-over; so does an unset figure.
6. **Acknowledge.** The owner runs `main.py bot loss-cap-ack`; the running host's command directory
   carries it to `AcknowledgeLossCapForHostCommandHandler`, which asks `AccountLossCap.acknowledge`. It is
   refused while today's loss is still at or above the figure (clearing the trip would only trip it again:
   the owner raises `bots.account_loss_cap` and restarts, or waits for 00:00 UTC), and when the cap is not
   tripped. Otherwise the trip clears and **the day's count goes on** from 00:00 UTC, so a further loss to
   the figure trips it again; no bot is started: the owner starts each one.

**What the figure is not.** It is the sum of the bots' own accounts at the prices they last saved,
not the exchange's equity: it sees what a bot has recorded, within about
`SAMPLE_EVERY_SECONDS + MARK_PRICE_SAVE_SECONDS` of the market, and between the trip and the last bot
reaching `STOPPED` the market goes on. A Spot bot keeps its base, so its loss can still move after
the trip; the alert says so. These limits are the price of a cap that depends on no bot's own logic
and adds no close path.

## Built: restart

[`diagrams/06-restart.puml`](diagrams/06-restart.puml) — *what happens to a running bot when the app
restarts?*

`BotRestoreService` (`.../bot_restore_service.py` → `BotRestoreService.restore_all`) applies
`app_restart` to every saved bot: `RUNNING` and `PAUSED` become `RECOVERING`, `STARTING` becomes
`HALTED`, and nothing is placed. A waiting `AWAITING_RANGE` bot becomes `RECOVERING` as well, and its
reconcile (which, for a bot that placed nothing, finds nothing, claims the lease and registers the budget
again) returns it to waiting; until then no watch that protects exposure runs for it, and on Futures the
reconcile does not judge the venue's leverage and margin type, which entry makes the bot's. A tripped account-level loss cap is read back from its record and still holds every start and resume
(`bots/composition/loss_cap_bindings.py` → `bind_loss_cap`); a record this build cannot read starts the
cap tripped (`LossCapTripReason.RECORD_UNREADABLE`). `BotBootRecovery` (`.../bot_boot_recovery.py` →
`BotBootRecovery.run`) has every `RECOVERING` bot report what the exchange holds, read only, and pays
the cancels a cut-short start left owing. The full reconcile (`.../grid_reconciler.py` →
`GridReconciler.run`) runs only once the venue's order session is open: until then nothing listens to
the exchange and the Orders panel shows the ladder as saved, with a note saying so.

The reconcile brings each saved order's quantity level with the exchange's **before** it applies any
missed fill (`recovery/grid_order_quantities.py` → `adopt_exchange_quantities`; `BUG-205`): from the
open-order list, or from history for an order that is gone. A smaller quantity is adopted and logged
`[order-quantity]`; a larger one halts the bot (`order_quantity_mismatch`). A new order is saved at the
quantity the exchange accepted, never the one asked for.

## Built: Resume from `RECOVERING`

[`diagrams/06-resume-recovering.puml`](diagrams/06-resume-recovering.puml) — *how does the owner's
Resume bring a `RECOVERING` bot back, or halt it?*

`BUG-259`: a Resume from `HALTED` or `AWAITING_RECOVERY`, which lays a ladder as a Start does, first reads the symbol's open orders and refuses when they carry a bot tag no bot of this data root holds (`.../grid_start_preconditions.py` → `GridStartPreconditions.open_session_for_resume`, `GridStartPreconditions._other_owners_refusal`); a `RECOVERING` bot only reconciles its own orders and is not asked.

`BUG-204`, the desktop's way out: the use case (`.../resume_bot/handler.py` →
`ResumeBotCommandHandler`) asks for the real-money
answer on a mainnet venue, `BotRunner.resume` (`.../bot_runner.py` → `BotRunner.resume`) opens the
session (`.../grid_start_preconditions.py` → `GridStartPreconditions.open_session_for_resume`) or
refuses in the session's words, and the executor reconciles (`.../grid_executor.py` →
`GridExecutor._run_resume`; `.../grid_facts.py` → `GridFacts.reconcile_recovering`): a fill the bot
missed is booked once from the order history, its counter order laid, an order missing from the book
ended, and the bot returns to its prior state, or halts on a mismatch. The prior state is data on the
screen's side: `Bot.lifecycle.recovering_from` travels on `BotSnapshot.recovering_from`, so the state
line of a `RECOVERING` bot says where the reconcile returns it (`bot_facts.py`, `BUG-206`). A bot the
owner had paused returns to `PAUSED` with the reason `restored_paused` (`GridReconciler.run`), which
the state line shows until the next Resume clears it, so the second press is explained on screen and
not only in the `[recovering-resume]` log line.

The opening is announced as opened *for* the bot that asked (`BOT-183`, ADR 038 O2: a host never resumes a bot by itself). `order_session_refusal` passes the bot id to `ITradingSession.ensure_ready` (`src/modules/trading/contracts/i_trading_session.py` → `ITradingSession.ensure_ready`), which carries it on `TradingSwitchChangedEvent.opened_for` (`src/modules/trading/application/session/session_readiness.py` → `SessionReadiness.ensure_ready`). `BotEventRouter.on_switch` hands it to every bot of the venue, and `GridFacts._apply_switch` reconciles a `RECOVERING` bot only when `opened_for` names that bot or is `None` (no opener known); any other `RECOVERING` bot logs `[recovering-waits]` and stays as it was. A person's action that belongs to no bot, a manual order (`ExecuteOrderCommandHandler`) or arming a strategy (`ArmStrategyCommandHandler`), passes the typed `OpenedByPerson.PERSON` (`src/modules/trading/contracts/session_opener.py` → `OpenedByPerson`, `SessionOpener`), which wakes no `RECOVERING` bot either (`BOT-197`, the owner's decision of 2026-10-20). The headless `run --resume-recovering` no longer relies on the event: it sends each `RECOVERING` bot its own `ResumeBotCommand` (`.../resume_recovering_for_host/handler.py` → `ResumeRecoveringForHostCommandHandler`), so it resumes them also when an earlier Resume already opened the session, which publishes no event. A `STOPPING` bot and the cancel a cut-short start owes act on any opening, as before: each finishes what its owner already asked for.

**A position a host stop left under the bot's stop** (`BUG-250`). A closed session refuses every position of the account (`src/modules/trading/application/session/session_readiness.py` → `SessionReadiness`), and the default host stop leaves a Futures bot's position under its protective stop (`EPIC-038M`), so a restart's `RECOVERING` bot could not be resumed or stopped: the Resume's opening refused the bot's own position. A Resume and the operator's Stop therefore pass the venue's **position claims** to `ITradingSession.ensure_ready` (`src/modules/bots/application/kinds/grid/grid_position_claims.py` → `venue_position_claims`: one `OwnerPositionClaim`, `src/modules/trading/contracts/owner_position_claim.py`, per bot of the venue that is mid-run, naming its owner id, tag, symbol and run start, and **no quantity**: the file only says whose tagged orders count and from when, so it can never excuse an untagged position or add to what the history shows). Trading excuses a position only when a claim on its symbol is backed by the exchange's own history of that run's tagged orders, exactly (to the last quantity step: no tolerance, because both sides are exact decimals and a step of slack would admit a stray minimum-size order) (`src/modules/trading/application/session/position_explainer.py` → `PositionExplainer.unexplained`, the derivation a budget registration uses, which also counts fills that landed while the host was down). A symbol no claim names, a quantity the tagged history does not explain, and a history that cannot be read all still refuse, in words that name the symbol and both figures (`src/modules/trading/contracts/session_block_words.py` → `refusal_words`). The opening is venue-wide, so every waiting bot of the venue claims, not only the one asked; excusing a position resumes nobody, which still takes that bot's own Resume (ADR 038 O2). Start, Arm strategy and a manual order pass no claim and refuse every position as before; Spot, whose account holds no position, is never read.

A deliberate action that trades opens the order session in one place (`.../order_session_opening.py` →
`order_session_refusal`, `order_session_refusal_words`), with exactly four callers: Start, a Resume
from `HALTED` or `RECOVERING`, the operator's `bot stop` on a running host (`EPIC-038J`, below) and the Bots screen's Stop (`BUG-274`)
(`.../grid_start_preconditions.py` → `GridStartPreconditions.check`,
`GridStartPreconditions.open_session_for_resume`; `src/modules/bots/application/use_cases/stop_bot_for_operator/handler.py` → `StopBotForOperatorCommandHandler.execute`; `src/modules/bots/application/use_cases/stop_bot/handler.py` → `StopBotCommandHandler._session_refusal`). The screen's Stop opens the session only when its `StopBotCommand` carries the person's answer to the real-money question (`real_money_confirmed`, asked by `bot_commands.py` → `command_for`, once per mainnet venue and session; a testnet is never asked): a declined question still stops, opening nothing, and the bot waits in `STOPPING` saying to press Stop. The loss cap's and the shutdown policy's Stop carry no answer and open nothing. A Stop's opening is announced as opened for the person (`order_session_opening.py` → `order_session_refusal_for_stop`), not for the bot: a `RECOVERING` bot opened for itself reconciles and lays what it holds before the queued Stop runs, so it waits (`[recovering-waits]`) and the Stop runs over the open session; the operator's `bot stop` does the same. The Stop itself, on the worker, first reconciles a `RECOVERING` bot (`src/modules/bots/application/kinds/grid/grid_facts.py` → `GridFacts.book_missed_fills`, run by `GridExecutor._run_stop`): `GridReconciler.run` claims the lease, registers the budget, books the fills that landed while the app was closed, adopts the exchange's orders, checks the exposure and moves the bot to its prior state (`RUNNING`, `PAUSED` or `AWAITING_RANGE`), or to `HALTED` on a mismatch, and only then does the stop run. It places nothing (`release_held`, the step that lays orders, is not run), so the close is measured against the cost it was bought at; without it the fill's whole proceeds were booked as profit. A `RECOVERING` bot that reaches `STOPPING` without this booking (an automated Stop on a closed session) is `BUG-275`. The headless `run --resume-recovering` is the Resume caller's own too: it sends each `RECOVERING` bot the screen's `ResumeBotCommand` (`.../resume_recovering_for_host/handler.py` → `ResumeRecoveringForHostCommandHandler._resume`). The headless `run --resume-halted` (`EPIC-042E`) is the
Resume caller's own: it dispatches the screen's `ResumeBotCommand`, so it opens the session through the
same Resume path, and its `ConfirmBotResumeCommand` once the bot holds the proposal
(`.../resume_halted_for_host/handler.py` → `ResumeHaltedForHostCommandHandler`); it dispatches every Resume first, then asks
again every `PROPOSAL_POLL_S` against one shared `PROPOSAL_WAIT_S` deadline, never confirms blind, and
withdraws (`IBotRunner.withdraw_resume_proposal`) a proposal that did not come in time, so none is left
held to block the automatic recovery. Nothing automatic opens it: a
late order must not undo an Emergency Stop.

A running `run` host takes eleven more requests from a person's second shell (`EPIC-038J`, `EPIC-038K`, `EPIC-038L`, `EPIC-045`): `bot stop`,
`bot pause`, `bot resume`, `bot start`, `bot edit`, `bot add`, `bot delete`, `bot move`, `bot confirm-resume`, `bot arm-strategy` and `bot disarm-strategy` arrive as `StopBotForOperatorCommand`, `PauseBotForHostCommand`,
`ResumeBotForHostCommand`, `StartBotForHostCommand`, `EditBotForHostCommand`, `AddBotForHostCommand`, `DeleteBotForHostCommand`, `MoveBotForHostCommand`, `ConfirmBotResumeForHostCommand`, `ArmStrategyForHostCommand` and `DisarmStrategyForHostCommand` (`src/modules/bots/application/use_cases/pause_bot_for_host/handler.py` → `PauseBotForHostCommandHandler`;
`src/modules/bots/application/use_cases/resume_bot_for_host/handler.py` → `ResumeBotForHostCommandHandler`), each dispatching the screen's own
command, so the lifecycle table, the read-only rule and the real-money question apply unchanged. `bot stop` arrives as `StopBotForOperatorCommand` (`src/modules/bots/application/use_cases/stop_bot_for_operator/handler.py` → `StopBotForOperatorCommandHandler`): after the lifecycle table allows the stop, a position venue is refused (`EXPOSURE_MUST_CLOSE`, in words that name `--close-position`) unless the operator typed the flag (`StopBotForOperatorCommand.close_position`, carried by the command file's optional `close_position` key, `BUG-224`); then it opens the venue's order session when it is closed (`order_session_refusal`, a mainnet venue only with the typed venue), then dispatches `StopBotForHostCommand` with `ExposureHandling.CLOSE_AT_MARKET` for the flag and `KEEP` without it, which the host handler passes unchanged to the screen's `StopBotCommand`. So a Futures bot can only be stopped from the command line with the explicit close, and a Spot bot keeps its base unless the flag sells it. The shutdown policy's `StopBotForHostCommand` still opens nothing; `--on-stop stop-bots` keeps (so it leaves a Futures bot, which refuses KEEP), while the default policy closes a Futures bot whose stop does not cover it (next section), and the screen's Stop opens it itself when it carries the person's answer (`BUG-274`, above). The resume covers PAUSED, RECOVERING, HALTED and AWAITING_RECOVERY; for the last two the screen's resume only proposes a ladder and places nothing (decision D13), so the host replies that a proposal was asked for and names the second step (`EPIC-045G`, owner decision O1).
`run --start-planned` (`src/modules/operations/application/host_steps.py` → `StartPlannedBots.run`) skips a planned bot on a mainnet venue the run did not confirm instead of refusing the whole run (`EPIC-045F`, the owner's rule of 2026-10-21): it dispatches no start for it, logs a WARNING and publishes one `PlannedBotNotStartedEvent` (`src/modules/bots/contracts/events/planned_bot_not_started_event.py` → `PlannedBotNotStartedEvent`), which the alerting module turns into the `PLANNED_BOT_NOT_STARTED` alert. The bots module owns the event type, `operations` publishes it.
`bot start` is the very `StartBotForHostCommand` that `run --start-planned` dispatches (`src/modules/bots/application/use_cases/start_bot_for_host/handler.py` → `StartBotForHostCommandHandler.execute`), which dispatches the screen's `StartBotCommand`: so the readiness check refuses in words for the symbol's holder, a full venue and a venue with a RECOVERING bot (`other_active_bot.py` → `occupancy_of`). The handler adds two answers for both callers: a HALTED or AWAITING_RECOVERY bot is refused with the way back (`run --resume-halted`, the Bots tab) before the lifecycle table is asked, and the refusal that asks for the typed mainnet venue names the venue's RECOVERING bots, so the person sees that they wait and that the Start is refused while any does (a Start's session opening resumes none of them, `BOT-183`; the reason is above, `BOT-201`). Deleting a bot is not a request the host takes (the owner dropped `bot delete` from the command directory on 2026-10-17): it stays `bot apply --prune` on a stopped host. The command file's `action` word is the only new key value: an older host reads `start` as a malformed document.
`bot edit` is `EditBotForHostCommand` (`src/modules/bots/application/use_cases/edit_bot_for_host/handler.py` → `EditBotForHostCommandHandler.execute`), the Bots tab's Save for one bot at rest reached through the command directory (`EPIC-038L`). Under `BotCommandLock`, the lock `StartBotCommandHandler` holds while it reads every bot and moves one to STARTING, it (1) asks the lifecycle table (`bot_lifecycle_fsm_matrix.py` → `permits_edit`: DRAFT and STOPPED only; every other state is refused in words that say to stop it first, or to wait when it is STOPPING), (2) refuses an empty set, a repeated key or more than `MAX_SETTINGS_PER_EDIT` settings (`src/core/contracts/parameter_setting.py` → `ParameterSetting`, `MAX_SETTINGS_PER_EDIT`), (3) merges the settings into the bot's parameters and asks the bot's kind whether the changed ones can be stored, without the exchange (`i_bot_kind.py` → `IBotKind.parameter_problem`, closed by default so a kind that declares nothing is edited by no command line; the Grid answers through `grid_parameter_check.py` → `grid_parameter_problem`, which builds a probe and asks `GridParams.from_config`, so `validate` and the edit share one set of rules and only the changed keys, with the other end of the range and the `direction`/`leverage` pair they are judged against, are blamed on the edit), (4) refuses a set that changes nothing, then (5) dispatches the screen's own `EditBotCommand` (`edit_bot/handler.py` → `EditBotCommandHandler.execute`: the bot lands on DRAFT; kind, venue and symbol are not editable) and answers each `key old -> new`. An edit places no order and asks no venue, so a mainnet bot needs no `--confirm-venue`; the money question stays at `bot start`, whose guard is untouched. A bot at rest has no executor and no worker, so there is no queue to run on: the write is the one the Save makes, serialized with a Start by the lock. The values to edit are read with `bot show <id> --params` (`GetBotStatusReportQueryHandler` fills `BotStatusEntry.parameters` for the one-bot read only; a plain read of the file, no host round trip). The command file gains the optional key `set` (`host_command_codec.py` → `parse_command`, `encode_command`) next to the action word `edit`; an older host reads the unknown key as a malformed document and does nothing. `state/bot_plan.json` (`AppliedPlan`) records a desired state per bot and no parameters, so an edit leaves it alone; the plan file is the owner's and must be edited to match, or the next `bot apply` of the old plan edits the bot back.
`bot move` is `MoveBotForHostCommand` (`src/modules/bots/application/use_cases/move_bot_for_host/handler.py` → `MoveBotForHostCommandHandler.execute`; `EPIC-045G`): the Bots tab's Venue field reached through the command directory. It runs under the `BotCommandLock`, refuses a venue this build does not have and a bot of the same name already on the target venue, then dispatches the screen's own `ChangeBotVenueCommand`, so `Bot.moved_to` decides (a Spot DRAFT that never ran) and the bot keeps its id. The command document carries the target in its own `to_venue` key (`src/modules/operations/application/host_command_codec.py`), because the edit path carries parameters of the bot's kind and a venue is not one.
`bot confirm-resume` is `ConfirmBotResumeForHostCommand` (`src/modules/bots/application/use_cases/confirm_resume_for_host/handler.py` → `ConfirmResumeForHostCommandHandler.execute`; `EPIC-045G`): the second of two steps, the Bots tab's Confirm resume reached through the command directory. `bot resume` on a HALTED or AWAITING_RECOVERY bot asks the bot's worker for a proposal (the mainnet venue typed, as a resume that reopens the order session needs it) and its reply carries the proposal itself: the host's handler (`src/modules/bots/application/use_cases/resume_bot_for_host/handler.py` → `ResumeBotForHostCommandHandler.execute`) waits for the worker once, up to ten seconds, reads `IBotRunner.resume_proposal` (`ResumeProposalSummary`: orders, price, base held, a fingerprint and a sequence, `src/modules/bots/contracts/resume_proposal_summary.py` → `ResumeProposalSummary`) and withdraws the request when none appears. It waits for a proposal **newer** than the one held before the resume (`ResumeProposalSummary.sequence`, taken when each `ResumeProposal` is made and not part of the fingerprint), because the worker replaces a held proposal only when it runs the queued resume, so a read straight after the dispatch would name the older one. While it waits, normally well under a second, the host takes no other command file: a `bot stop` written meanwhile waits for it, never more than ten seconds and inside the operator's default `--wait` of 15. The fingerprint is a short digest of the proposal's price, inventory and every order (`src/modules/bots/application/kinds/grid/recovery/grid_resume_sequence.py` → `ResumeProposal.summary`). `bot confirm-resume --proposal <fingerprint>` (owner decision O3, from the review of #708) dispatches the screen's own `ConfirmBotResumeCommand` carrying it, so the held-proposal check, the re-read price and its tolerance are the screen's, and the confirmation lays the proposal that was read and no other: the handler refuses a held proposal with another fingerprint in words, and the bot's worker compares again when the confirmation runs (`src/modules/bots/application/kinds/grid/recovery/grid_resume_sequence.py` → `GridResumeSequence.drops_stale`), so a resume that re-proposed in between cannot slip through. The tab's own Confirm resume names no proposal: one person sees and confirms there. The host's handler adds the real-money answer (a mainnet bot needs its venue typed here too, because the confirmation places orders), refuses a command with no fingerprint, and gives the words for a bot that holds no proposal (resume first; a host restart drops a proposal). It never confirms without a person's second command: `run --resume-halted` stays the one way a judgment is made in advance.
`bot arm-strategy` and `bot disarm-strategy` are `ArmStrategyForHostCommand` (`src/modules/bots/application/use_cases/arm_strategy_for_host/handler.py` → `ArmStrategyForHostCommandHandler.execute`) and `DisarmStrategyForHostCommand` (`src/modules/bots/application/use_cases/disarm_strategy_for_host/handler.py` → `DisarmStrategyForHostCommandHandler.execute`; `EPIC-045G`, owner decision O2): the Bots tab's Arm strategy and Disarm strategy reached through the command directory. They are not about a bot, so the command document's `bot_id` is the fixed word `strategy` and the venue travels in the new `strategy_venue` key (`src/modules/operations/application/host_command_codec.py`). Both ask trading's `IVenueStrategyControls` for the venue's ports, the very `IStrategyArmingControl` the tab's `StrategyArmingCoordinator` asks, so the strategy module's own checks run. The arm takes the venue's **saved arming** (`saved_selection()`: the last arm the desktop persisted) and no parameter is typed on a command line; it refuses a venue that already has a strategy armed and a venue with no saved arming, and on a mainnet venue it asks the typed venue before it asks the port anything, because an armed strategy places orders by itself. The disarm asks none (nothing is sold or cancelled) and a position open on the symbol refuses it in the tab's words, one table both read (`src/modules/bots/application/services/strategy/strategy_arm_words.py` → `ARM_BLOCK_WORDS`).
`bot add` is `AddBotForHostCommand` (`src/modules/bots/application/use_cases/add_bot_for_host/handler.py` → `AddBotForHostCommandHandler.execute`) and `bot delete` is `DeleteBotForHostCommand` (`src/modules/bots/application/use_cases/delete_bot_for_host/handler.py` → `DeleteBotForHostCommandHandler.execute`) (`EPIC-045`, the owner's rule that the host does what the Bots tab does). Both run under the `BotCommandLock` a Start and an Edit hold and dispatch the screen's own `CreateBotCommand` and `DeleteBotCommand`, so the bot always lands DRAFT, only a DRAFT or STOPPED bot is deleted, and neither places or cancels an order. An add carries a plan entry (`src/core/contracts/new_bot_entry.py` → `NewBotEntry`, a closed shape because the command file is a trust boundary) in the command document's `entry` key, judges the venue, the kind (`IBotKind.parameter_problem`), credential-like parameter names and a duplicate name on the venue before it creates anything, and records no desired state. A delete adds one refusal the tab does not make: `IBotKind.exposure_left` (the Grid's is `src/modules/bots/domain/grid/grid_exposure_left.py` → `grid_exposure_left`) keeps a bot whose record still shows a held base worth `DUST_QUOTE_VALUE` or more, a live order, an owed order or an open protective stop (`BotRefusal.EXPOSURE_LEFT`).
`bot apply` beside a running host (`EPIC-045C`, [`DECISION_2026-10-22`](../../../Tasks/epics/EPIC-045_bots_added_and_deleted_at_runtime/DECISION_2026-10-22_bot_apply_beside_a_running_host.md)) is not a second way to change a bot: the CLI (`src/modules/bots/cli/bot_plan_host_apply.py` → `HostPlanApplier`) reads the plan and compares it with the files exactly as the offline apply does, then sends the host one command per entry. `ApplyPlanEntryForHostCommand` (`src/modules/bots/application/use_cases/apply_plan_entry_for_host/handler.py` → `ApplyPlanEntryForHostCommandHandler.execute`) re-reads that one entry as a one-bot plan (`parse_plan`, the trust boundary) and runs the very `PlanApplier` (`src/modules/bots/application/plan/plan_applier.py` → `PlanApplier.apply_entry`) the offline apply runs, under `BotCommandLock`, so a create is a DRAFT, an edit is the lifecycle table's, and nothing starts or orders. The applied record is changed a row at a time (`src/modules/bots/application/plan/wish_ledger.py` → `set_wish`, `forget_wish`): a row is set when an entry is applied, dropped by `UnplanBotForHostCommand` (`src/modules/bots/application/use_cases/unplan_bot_for_host/handler.py` → `UnplanBotForHostCommandHandler.execute`) when the plan no longer names the bot and by `DeleteBotForHostCommandHandler` when the bot is deleted, so after a complete run the record equals the offline apply's: the CLI sends an `unplan` for every recorded wish that gets no fresh row (a bot the plan does not name, pruned or not, and a named entry the lifecycle table blocks), before the deletes. A run is not all-or-nothing: each entry has its own answer, and a host that goes quiet leaves the rest `not sent`.

The transport is the `operations` module's (`Docs/MODULES/README.md` has no `operations` folder yet): the host's `HostedControlPoller` (`src/modules/operations/adapters/hosted_control_poller.py` → `HostedControlPoller`) runs on the Engine scheduler's thread, so these five commands are dispatched from that thread, as the stop policy's worker dispatches Stop; each is queued on the bot's own executor, which is the bot's one writer. At shutdown the Engine stops the scheduler first and the hosted services after, and the poller's `stop()` waits for a poll already running and then refuses further ones, so no command is dispatched into a closing application.

## Built: what the headless host does to a Futures bot when it stops

[`diagrams/06-host-stop.puml`](diagrams/06-host-stop.puml) — *what does the headless host do to a Futures
bot when it stops (`systemctl stop`, `sew-update`, a restart)?* Built by `EPIC-038M` for owner question O12
([`DECISION_2026-10-20`](../../../Tasks/epics/EPIC-038_headless_operation/DECISION_2026-10-20_a_futures_bot_at_host_stop.md)).
Under the default `--on-stop leave-orders` the policy (`src/modules/operations/adapters/leave_orders_resting.py` →
`LeaveOrdersResting`) asks `GetBotStopCoverageQuery` (`src/modules/bots/contracts/bot_stop_coverage.py` →
`GetBotStopCoverageQuery`, `StopCoverage`) of each active bot. The handler (`src/modules/bots/application/queries/get_bot_stop_coverage/handler.py` →
`GetBotStopCoverageQueryHandler`) answers `NOT_APPLICABLE` for an inventory venue without touching the exchange (the
venue profile's `ExposureKind`, `src/modules/bots/contracts/venue_profile.py` → `ExposureKind`) and, for a position venue, asks the bot's
executor (`IBotRunner.stop_coverage` → `GridExecutor.stop_coverage` → `IExposureProtection.read_coverage`), which reads **now** the
bot's open protective orders, its position and its open ladder orders
(`src/modules/bots/application/kinds/grid/protection/stop_coverage_reader.py` → `StopCoverageReader.read`, judged by
`stop_words.py` → `judge_stop`, the judgement the halt's words use). The read is not queued behind the bot's worker: one racing a
placement finds the stop missing and errs toward closing.

A Spot bot (`BotStatusEntry.may_hold_position` false, set from the venue profile by `GetBotStatusReportQueryHandler`) is decided first and is always left: it is never read and never closed, whatever the budget says. A bot is **left** when its position stands under a recorded stop that stands on the exchange on the side that closes it
(`COVERED`), or when it holds no position and rests no ladder (`NOTHING_EXPOSED`): its position, orders and stop stay and it
returns RECOVERING. It is **closed** otherwise (`UNCOVERED`: no stop, a recorded stop the exchange does not list, a stop on the
wrong side, or a flat account whose ladder still rests, because a fill would open a position no stop covers, or a NEUTRAL grid whose ladder rests, because it stands the stop of one side only and a fill through zero would open the other (`StopCoverageReader._covered_unless_it_can_flip`); `UNREAD`: the
exchange could not be read, which is not covered): the policy dispatches `StopBotForHostCommand` with `ExposureHandling.CLOSE_AT_MARKET`
(`src/modules/operations/adapters/host_bot_stopper.py` → `HostBotStopper.begin`), the Stop the Bots tab's "Close the position at market"
reaches through `StopBotCommand`, names the bot at WARNING and keeps it in the `StopLedger` until it reads STOPPED. Reading takes
`READ_SHARE` of `--stop-timeout` (`leave_orders_resting.py` → `READ_SHARE`); a bot not read by then is closed unread and the log says the
deadline made closing the safe side. The close never opens the venue's order session, so a RECOVERING bot on a closed session stays
STOPPING and the host names it as left. A Spot bot is left as before. `--on-stop stop-bots` is unchanged: it still asks `KEEP`,
which a position venue refuses.

## Built: the exchange-side protective stop (Futures)

[`diagrams/06-protective-stop.puml`](diagrams/06-protective-stop.puml) — *how does a Futures Grid keep
an exchange-side stop under its position, and what does a restart do with it?* Built by `EPIC-039L`
C2; the halt policy that relies on the stop is C3 and is Planned below. The choices, and what
Binance's pages did not say, are in
[`DECISION_2026-10-16`](../../../Tasks/epics/EPIC-039_futures_venue_profile/DECISION_2026-10-16_futures_protective_stop_minimum.md).

**Place.** The start asks its protection right after the opening and before the ladder
(`bots/application/kinds/grid/start/grid_start_sequence.py` → `GridStartSequence.run`;
`bots/contracts/i_exposure_protection.py` → `IExposureProtection`). Futures' is
`bots/application/kinds/grid/protection/protection_futures.py` → `ProtectiveStopService`. For each
stop the plan asks for, it saves a record `INTENDED` with the stop's `clientAlgoId` and trigger price
in the runtime (`protective_stop_book.py` → `ProtectiveStopBook.intend`), then sends a `STOP_MARKET`
with `closePosition=true` and `workingType=MARK_PRICE` through trading, as a protective order the
owner's pacing checks do not refuse, and saves `STANDING` on the answer (`ProtectiveStopBook.send`).
A LONG grid's stop is a SELL at its stop-loss price, a SHORT grid's a BUY; a NEUTRAL grid's other side
is its take profit, placed only for the side that covers the position until the owner has recorded
check T3 (`protective_stop_plan.py` → `NEUTRAL_BOTH_SIDES_VERIFIED`). A plan with no stop loss places
none and is *unprotected*, said in a warning. A stop that cannot stand halts the bot, which closes its
position (it is never left bare); an opening that left the account flat has nothing to protect yet,
and the first beat that finds a position places it. A send with no answer leaves the record
`INTENDED`: the next look finds the order among the open ones, or sends it again under the same id
(unique among *open* orders, so a resend cannot make a second open order).

**Keep.** On the price watch's beat (`bots/application/kinds/grid/grid_facts.py` →
`GridFacts.on_price_age_check`, `GridFacts._supervise_protection`) the service compares its records
with the open protective orders and the position: a record that is on no open list is placed again
when a position stands; with the account flat the order is read by its client id (no cache), and
`TRIGGERED` — it ran, the verdict the bot stops on with `GridReason.PROTECTIVE_STOP_TRIGGERED` —
is told from the exchange ending it without a fill (the record is dropped, the bot runs on); an
answer that cannot be read counts as ran. An untracked stop of the right side and trigger is adopted;
a stop standing over a flat symbol is cancelled after a second read, because it could open a
position; a recorded stop that no longer covers the position (a NEUTRAL grid whose position changed
sign, while check T3 is unrecorded) goes once the covering one stands. A beat costs about two or three
REST reads per Futures bot: the position, the open protective orders and, only when a stop has
vanished with the account flat, the one order. The fill of a stop reaches the bot under its id when the
stream has linked it, and then runs the same look at once.

**Exit.** Every exit (Stop, stop loss, take profit, a halt that closes) runs the same close, and the
stop goes as one more step after it: `ProtectedCloser` calls the stop's `release` only when the
inner closer answers `None` — the bot's own position is closed, or what remains is below one market
step or not the bot's (`bots/application/kinds/grid/protection/protected_closer.py` →
`ProtectedCloser.close`). A close that failed or is unfinished is returned untouched and the stop
stands; a stop that could not be cancelled keeps the stop sequence waiting on the exchange, so the bot
is never reported stopped with a stop standing. A stop is told from a ladder order by one seam: the
gateway's ladder read returns ladder orders only and a separate read returns the stops
(`bots/application/services/orders/bot_account_reads.py` → `BotAccountReads.ladder_orders`,
`BotAccountReads.protective_orders`).

**Restart.** `GridFacts.reconcile_recovering` looks at the stops twice
(`bots/application/kinds/grid/grid_facts.py` → `GridFacts.reconcile_recovering`). Before the
reconcile it only reads: a stop that ran while the app was closed has left the account flat, which the
reconcile would call a position mismatch, so the bot stops there with the reason
`protective_stop_triggered`. After the reconcile has registered the budget (trading takes a tagged
order only under one) a missing stop is placed, before anything held is laid; a standing one is
adopted from the open list. The bot is never bare at any step.

## Built: a transient halt recovers by itself

[`diagrams/06-halt-recovery.puml`](diagrams/06-halt-recovery.puml) — *what happens to a Spot Grid whose
price feed goes quiet and comes back?* Built by `EPIC-042C`; the state and its rows are in
[`state-machines.md`](state-machines.md), the choices in [the decision](../../../Tasks/epics/EPIC-042_halt_auto_recovery/DECISION_2026-10-17_halt_auto_recovery.md).

**The halt.** `GridPriceReaction.check_age` (`bots/application/kinds/grid/watch/grid_price_reaction.py` →
`GridPriceReaction.check_age`) halts a bot in `PRICE_STALENESS_HALTS` that heard no tick for
`PRICE_STALE_AFTER_SECONDS`, and `GridStreamGap.halt` does the same for a stream down too long. Both
call `halt_with` (`bots/application/kinds/grid/grid_order_failure.py` → `halt_with`), which now asks
`BotRunState.halt` (`bots/application/services/lifecycle/bot_run_state.py` → `BotRunState.halt`) for the
event. The halt-recovery director (`.../services/lifecycle/halt_recovery_director.py` →
`HaltRecoveryDirector.decide`) answers `halt_transient` when the bot is `RUNNING` or `STARTING`, the
bot's effective policy (`bots/contracts/venue_profile.py` → `recovery_policy_of`: the common, the Grid's
and the venue's layers merged) has a rule for the reason, and the bot's ledger holds fewer attempts than
the rule allows in its window; otherwise `halt`, and when the budget is what made it plain the reason
says "the 3 automatic recoveries allowed in 24 h are used up". A `PAUSED` or `RECOVERING` bot halts
plainly, and a Futures venue has no rule but the exchange's pause. The ladder comes off on entering the state
(`.../kinds/grid/grid_task_guard.py` → `GridTaskGuard`). When that cancel fails the bot lands in plain
`HALTED` instead (`GridTaskGuard._halt_unparked`): the wait presumes a ladder off the exchange, and
`BOT_HALTED` then says the orders may still rest. A cancel stopped by the exchange's pause is told once,
at INFO, as `[exchange-pause]` (`GridTaskGuard._pause_met_while_parking`; `BUG-257`), and only a bot that
holds an order takes that path to `HALTED`: one that holds none, a start refused before its ladder,
stays in the wait, since recovery cancels the tagged orders it reads before it lays anything.

**The wait.** The bot keeps its price stream and keeps watching its stop loss and take profit
(`GridPriceReaction`), so a tick that reaches either runs Stop as it does in `HALTED`. On every beat of
the price watch (`bots/application/services/watches/bot_price_watch.py` → `CHECK_EVERY_SECONDS`) the
Grid posts `GridHaltRecovery.check` on its worker (`.../kinds/grid/recovery/grid_halt_recovery.py` →
`GridHaltRecovery.check`). It asks the probe (`.../kinds/grid/watch/grid_halt_probe.py` →
`GridHaltProbe.is_clear`) whether each cause of the bot's effective policy is clear (every one, not only the one it halted on:
a feed that returns while the stream is still down waits): for the feed, a tick heard since the bot began to
wait and younger than `RECOVERY_TICK_MAX_AGE_SECONDS` (`bots/domain/grid/price_freshness.py`), read from
the last tick and never from `GridPriceAge.stale_detail`; for the stream, the venue's stream reporting
CONNECTED (`.../services/watches/user_stream_status.py` → `UserStreamStatus`). A clear sample starts the
*clear since* mark and a not-clear one resets it, so the dwell is continuous to the beat.

**The attempt.** When the cause has been clear for the dwell the run: (1) saves the attempt in the
bot's ledger before anything is asked of the exchange (`BotRunState.record_recovery_attempt`); (2) reads a
fresh price and, if it is beyond the stop loss or take profit, runs Stop and ends there, laying no
ladder; (3) runs the person's own Resume, `GridResumeSequence.propose` (budget registered from exchange
evidence, every tagged order cancelled, a ladder sized from the price now and the inventory held) and
`GridResumeSequence.confirm` with `condition_cleared`, which re-reads the price and lays the ladder
into the run it resumes (`bots/domain/grid/grid_resumed_runtime.py` → `resumed_runtime`, `LADDER_FIELDS`;
`BUG-268`): only the levels, the owed orders, the entry side, the halt reason and the stop-in-progress
flag come from the new ladder, and every other field of the runtime (commissions, funding, realised
figures, protective stops, earlier runs' base) is carried, so a field added later is kept by default.
The inventory is trading's; its cost too only when the quantity changed, because trading's cost holds
no quote fee and the run's holds the fees its buys paid;
(4) publishes `BotAutoRecoveredEvent` (`bots/contracts/events/bot_auto_recovered_event.py`), which
`alerting` carries to the owner from `EPIC-042D`; a wait that lasts `stalled_after` publishes
`BotRecoveryStalledEvent` once, which `alerting` already carries as `BOT_RECOVERY_STALLED`. An attempt that meets a new cause (a moved price, a
symbol that does not trade, a rejected key) ends in `HALTED` through `halt_with`; one that meets the
exchange's pause goes back to waiting, for the pause (below); one that
changes nothing (the budget registration refused, the price unreadable) leaves the bot waiting with the
attempt spent, and with the budget spent it goes to `HALTED` with `budget_exhausted`. The run does
nothing while a person's resume proposal is held, and a person's Resume, a Stop or an Emergency Stop
moves the bot out and the next beat forgets the wait. The cancel in step (3) is also the retry of an
entry park that failed during the outage: no ladder is laid over orders that may still rest.

**A quiet price stream is not a halt, and a Futures wait under a stop** (`BUG-270`, [the decision](../../../Tasks/epics/EPIC-042_halt_auto_recovery/DECISION_2026-10-25_a_silent_stream_is_not_a_halt.md)). The age check no longer looks at the WebSocket alone: `GridPriceAge` keeps the last tick and the last price **read over REST** (`note_poll`) and judges the younger (`.../watch/grid_price_age.py` → `GridPriceAge.stale_detail`). A position venue's bot reads its mark every beat for its exits (`GridMarkExit`), so `GridPriceReaction.on_mark` is that read: a stream that dies while the mark answers halts nothing, costs no extra request, and is told once at WARNING `[price-poll]` after `STREAM_SILENT_AFTER_SECONDS` (15 s). Spot has no such read and is unchanged. When neither source answers for `PRICE_STALE_AFTER_SECONDS` the bot halts for `price_feed_stale`. On a **Futures** venue that reason is now in the venue layer (`contracts/venue_profile.py` → `_FUTURES`: the default rule, 120 s dwell, three attempts per 24 h), but the halt is a wait only while a stop on the exchange covers the position: `GridPriceReaction.check_age` asks `GridCoveredWait.halt_plain_words` (`.../kinds/grid/recovery/grid_covered_wait.py`), which reads `IExposureProtection.read_coverage` fresh from the exchange and answers a plain halt (the old path: cancel the ladder, close at market) for anything but `COVERED`, an unread stop included. A covered wait keeps its ladder and its stop and closes nothing (`GridTaskGuard._orders_may_rest` parks nothing while `GridCoveredWait.holds`; `BotRunState.waits_for_a_quiet_feed`); its stop is supervised like a running bot's (`ProtectiveStopService.supervise`); each beat `GridHaltRecovery.check` asks `GridCoveredWait.ends_with`, and the wait ends in the plain halt, which now parks because the ladder was never taken off, when the stop stops covering, could not be read three times in a row (the coverage is read once in `COVERAGE_READ_EVERY_BEATS`, three, beats: 15 s), or the wait outlasts `COVERED_WAIT_LIMIT` (15 min, the owner's limit); a spent budget ends it the same way. `user_stream_down` and any reason a kind adds stay unrecovered on Futures; but a covered wait does not resume while the user-data stream is down (`GridHaltRecovery._every_cause_clear`), so a ladder is never laid while its fills would go unreported. What else a waiting bot meets (`tests/unit/modules/bots/application/services/test_a_covered_wait_meets_a_fill_a_stream_gap_and_a_pause.py`): a fill is booked and its counter order is held, nothing is sent; a stream that goes down does not end the wait (the stream watch acts on RUNNING and PAUSED bots) and stops its resume; a pause the recovery attempt meets hands the wait to the rate-limit wait (`EPIC-042F`: the position stays open under its stop, nothing is sent into the pause), and a pause over an hour halts plainly, leaving the position under its stop, as a rate limit always did on this venue.

```mermaid
sequenceDiagram
    participant Stream as Price WebSocket
    participant Runner as Bot runner (worker)
    participant Reconciler as Reconciler (halt, park)
    participant Exchange
    participant UI as Owner (alerts, UI)
    Stream--xRunner: connection dies (no tick)
    loop every 5 s beat
        Runner->>Exchange: REST mark price (exits judged)
        Exchange-->>Runner: mark
        Runner->>Runner: note_poll, age = younger of tick and poll
    end
    Note over Runner: stream quiet 15 s, told once [price-poll], no halt
    opt neither source answers for 60 s
        Runner->>Exchange: read stop coverage, fresh
        alt COVERED
            Runner->>Runner: halt_transient, AWAITING_RECOVERY, ladder and stop stay
            loop every 3rd beat (15 s), at most 15 min
                Runner->>Exchange: stop still covers?
            end
            Runner->>Exchange: 120 s clear then propose and confirm
        else not covered or unread
            Runner->>Reconciler: plain halt
            Reconciler->>Exchange: cancel ladder, close at market
            Reconciler->>UI: STOPPED
        end
    end
```

**The library's records, and a stream that stays blind after it drops** (`BUG-270`). The Binance client library's `binance.*` records are re-emitted on `App.BinanceClient` as `[binance-client] <logger>: <text>` at WARNING at most (`src/shell/binance_client_log.py` → `route_binance_client_logs`, installed by `create_app`). They showed what the stream's exit costs: on the library's `{"e": "error"}` message the market-data adapter leaves `async with socket` (`src/modules/market_data/adapters/binance/binance_websocket_service.py` → `BinanceWebsocketService._run_stream`), and the library's `__aexit__` waits for a read loop that its own reconnect keeps alive, so the consumer reads nothing until `BinanceWebsocketQueueOverflow` (100 messages, 25 s at the Futures rate) ends the loop; measured by the one-off probe of BUG-270 (method and output in the report). That is a price knowingly paid, not a bug fixed here: a bot rides it on the REST price, or waits under its stop. Leaving the socket without waiting for the library is the open follow-up of the decision record (O3).

**The exchange's pause** (`EPIC-042F`). A rate limit is one more reason of the policy, `rate_limited`,
declared in the Grid's layer (`GRID_RECOVERY_LAYER`) with a dwell of `AUTO_RESUME_MARGIN` and the common
budget (three per rolling 24 h per bot, counted with every other reason) and stalled alert; a Futures
venue clears the lower layers and lists it alone, so a Futures bot resumes from a pause as it always did
(`BUG-216`). The halt reaches the mechanism from two doors that end in one function
(`.../kinds/grid/grid_order_failure.py` → `pause_with`): an order the venue's gate refused (`fail_with`)
and a read or cancel that raised (`GridRateLimitPause.halt`). A bot that places or waits to goes to
`AWAITING_RECOVERY`, keeping its ladder (no cancel is sent into a pause, `GridTaskGuard`), unless the
pause is longer than `MAX_AUTO_RESUME_WAIT` (`.../domain/grid/rate_limit_pause.py` →
`too_long_to_wait_words`): that halt is plain and says "resume by hand". After the task,
`GridRateLimitPause.after_task` records when the pause ends on the bot's monotonic clock; the probe
(`GridHaltProbe`) says `rate_limited` is clear when it has ended (`GridRateLimitPause.holds`), so the
run's dwell is the margin and its attempt is the person's own Resume, **with the exits re-checked on a
fresh price first**: a stop loss crossed during the pause ends the bot as a Stop and no ladder is laid,
which the retired timer never checked. A bot already waiting for another reason keeps that reason and its
dwell; the pause only joins the causes the run samples (`GridHaltRecovery._every_cause_clear`), so a
limit cannot shorten a quiet feed's 120 s. A limit met by an attempt costs that attempt, and the waiting
bot attempts again after the pause; a spent budget ends the wait in `HALTED` (`budget_exhausted`). What
the mechanism never recovers is left to a person and says so: a `PAUSED` or `RECOVERING` bot that meets a
limit is `HALTED` (the owner's Pause is not undone by a machine), and so is a `HALTED` bot whose Resume met
one (resume again once the pause ends). The pause's end is kept in memory: a restart ends the wait in
`HALTED` like any other. All bots of a venue wait for the same instant (the gate is the venue's) and
attempt on the same beat of the price watch, about a beat later than the old timer fired.

**The long wait.** The wait has no limit. After the rule's `stalled_after` the run publishes
`BotRecoveryStalledEvent` once (`bots/contracts/events/bot_recovery_stalled_event.py`), which `alerting`
turns into an alert in `EPIC-042D`, and goes on waiting. A restart is not a recovery: the order session is
closed after one, so the bot is `HALTED` with its ledger, and the owner resumes it from the GUI or with
`run --resume-halted` (`EPIC-042E`).

## Built: what a halt that cannot close says (EPIC-039L C3)

A switch-off, a rejected key or a rate limit halts a Futures bot without a cancel or a close, so its
position stays open. The halt's words now say whether the protective stop stands, read from the exchange
at that moment (`bots/application/kinds/grid/grid_parking.py` → `GridParking.left_open_words`; the question is
`bots/contracts/i_exposure_protection.py` → `IExposureProtection.describe_stop`; the words are
`bots/application/kinds/grid/protection/stop_words.py` → `stop_words`): "its protective stop stands on the
exchange", "is not on the exchange" (the record says one stands and the exchange does not list it),
"no protective stop stands over it", or "could not be read", never "none" for an unread list.

## Built: the Bots screen judges a bot, and where each read runs (EPIC-048B)

*What happens, in order, when the selected bot's detail is refreshed (a read answered, an edit
paused for `presenter_pacing.py` → `REJUDGE_MS`, the screen's clock), and on which thread?*

The screen's reads of a bot (`ListBotsQuery`, `GetPlannerMarketQuery`, `GetBotFillsQuery`,
`GetExchangeFactsQuery`, `GetPlanRiskFactsQuery`, `GetBotRunFactsQuery`, `GetVenueChoicesQuery`) run on the thread manager and
answer through `bots/ui/bots_screen/fenced_reads.py` → `FencedReads`, which drops an answer for a
selection no longer current; the Connect step's `GetVenueConnectionQuery` runs the same way
(`connect_step.py` → `ConnectStep`). The Run facts, what only the host knows of the Run step, are asked
on selection, whenever the bots are read again, when a command finishes and on the screen's clock
(`run_facts_check.py` → `RunFactsCheck`), and held with the bot's other facts (`selected_bot.py` →
`SelectedBot.take_run`).

A refresh then runs on the Qt thread (`detail_effects.py` → `DetailEffects.refresh`;
`selected_bot.py` → `SelectedBot.detail`) and reads nothing: `detail_for` sends `AssessBotQuery`, a pure
function of the facts held and the parameters on screen, whose budget is judged from the caps the Run
facts carry. A re-judge after an edit therefore never waits on a store or a link, and a remote backend
answers the host's queries over its link and this one where the screen runs (`EPIC-048` D5). Until the
Run facts are read, a bot with nothing else left is not offered Start: the Run step says it is being
checked (`RUN_FACTS_READING`).

No read of the screen runs on the Qt thread. The venues a bot may be on are asked when the screen opens,
after every command and on the screen's clock (`bot_venues.py` → `BotVenues.refresh`), and New bot offers
what is held, so its click reads nothing. Export plan… asks its dialogs on the Qt thread, then sends
`ExportBotPlanQuery` (Copy JSON) or `ExportBotPlanToFileCommand` (Save…) as one fenced read of its own
(`ReadKind.EXPORT`; `plan_export_flow.py` → `PlanExport`); a second export waits for the first, so the
answer of a written file is never superseded. The planner's answer also carries the symbol's tick and
step sizes, which the orders, fills and ladder tables are quoted in from then on
(`bots_view_model.py` → `BotsViewModel.learn_market`); before it, on the first selection of a venue and
symbol, the tables keep the formatter's magnitude rule.

## Built: the VPS tab reads and commands a host (EPIC-047E)

*What happens when the VPS tab is asked for a bot's detail, and when a person presses Start, and on which thread?*

A read is a query the screen sends as always. `RemoteCommandDispatcher.dispatch` answers it on the pool thread from
the latest `HostWorld` (`LinkHostWorld.current`, an immutable value swapped under a lock by the link's thread), so
it waits on nothing and never reaches a network. The picture is filled at each welcome from the bridge's snapshot,
then kept by events: a bot's file by revision, the host's three files (`facts`, `market`, `reads`) by their own
revision and liveness. Each host file carries its own currency (`bots/contracts/host_world.py` → `HostFile`): a heartbeat or a bot event proves the link, never that the facts are current, so a host that stopped writing its facts shows "host quiet" and answers no fact as live. A cut leaves the picture and flips `connected`; the next welcome replaces it whole, so a bot
deleted while the link was down is gone.

A command is built by the screen after its own question; `request_of` gives the host's request, `LinkHostControl.send`
makes one request id and calls the bridge's `command`, and the host's own gate and audit answer. If the link is cut
while the command waits, the caller gets `NO_ANSWER` with the id, the command is not sent again, and the host's
audit says whether it ran, and the dispatcher refuses another command on that bot until it is settled. The Resume of a HALTED bot answers with the proposal and its fingerprint in words;
`proposal_in` reads the fingerprint, and the tab's Confirm resume names that proposal and no other.

### The tab's first show and a typed real-money command (EPIC-047E PR 2)

Every mode's presenter is built when the window is, so the VPS tab's is built at start with its session and no connection.
The first time the tab is shown, `bots/ui/bots_screen/first_shown.py` → `FirstShown` calls `IVpsTab.opened()`, and
`shell/vps_tab/vps_tab_session.py` → `VpsTabSession.start` reads the selected profile and starts the supervised link; with no
profile the line says so and nothing connects. A Start, Resume, Confirm resume or Stop on a mainnet venue asks the person to
type the venue (`typed_venue_consent.py` → `TypedVenueConsent`), every time. Once the typed word equals the venue's identifier the
request carries the bot's venue as `confirmed_venue` (`remote_requests.py` → `_confirmed_venue`) for the host's own gate to judge;
the host does not see the typed text. A cancel or a wrong word sends no Start, Resume or Confirm resume. A Stop is the exception:
it is sent anyway, without `confirmed_venue`, because a Stop only reduces exposure; the host's own gate judges it without a
confirmed venue.

### After a cut: what became of a lost command (EPIC-047E PR 3a)

When the link is cut while a command waits, `LinkHostControl.send` returns `NO_ANSWER` and files the request id in the
`UnansweredLedger`; the bot is blocked for every verb but Stop and Pause. On the next welcomed link
`ReconcilingObserver.on_link_up` lets `LinkHostWorld` take its snapshot, then a daemon thread runs
`CommandReconciler.reconcile`: for each entry it sends the bridge an `outcome` call (it runs nothing; for an id the host never saw it appends a fence) and settles it from the host's
audit. The person is told by a toast in the host's words (ran, did not run, or never reached the host: send it again if
wanted); an entry the host has recorded nothing for stays blocked and is asked again up to `PASSES` times. A link lost again
or a bridge without the call leaves the ledger as it was and says so. When the asks run out the person is told once that the bot
stays blocked. For an id the host never saw, the bridge's `outcome` first fences it, so a late delivery from the old bridge
process is refused by id. No path sends the command again.

### Add to VPS: a bot sent to the host once (EPIC-047E PR 3c)

*What happens when the owner presses Add to VPS host… on a bot in the Bots tab, and on which thread?*

```mermaid
sequenceDiagram
    participant UI as Bots tab (UI thread)
    participant Pool as Pool thread
    participant H as AddBotToVpsCommandHandler
    participant S as VpsTabSession
    participant L as LinkHostControl
    participant Host as VPS host (its own gate)
    UI->>UI: AddToVps asks "Add <bot> to the VPS host?" (Add to VPS / Cancel)
    UI->>Pool: fenced read ADD_TO_VPS (AddBotToVpsCommand)
    Pool->>H: ExportBotPlanQuery for the bot, then IVpsDelivery.send(add, entry)
    H->>S: deliver (starts the link if the VPS tab never did)
    S->>L: send (one fresh request id)
    alt link up
        L->>Host: command add
        Host-->>L: recorded reply (DRAFT created, or refused in its words)
    else link not up
        L-->>H: NOT_RUNNING, nothing was sent
    else cut or no reply in time
        L-->>H: NO_ANSWER, id filed in the ledger
    end
    H-->>Pool: AddedToVps or NotAddedToVps
    Pool-->>UI: queued answer (UiThreadRelay)
    UI->>UI: status line and toast, or a failure notice (unknown told as "may or may not")
```

The bot is named by its id when the question opened, so a selection that changes meanwhile cannot send another bot. A second
press while one waits is ignored. The request is never sent again by this flow; a reply that never came is `unknown` and the
person reads the VPS tab before sending it again, because the host may have created the bot.

### New bot in the VPS tab: the symbol list comes from the host (EPIC-047J)

*Where does the picker's list come from in the VPS tab, how old can it be, and what is asked of the exchange?*

```mermaid
sequenceDiagram
    participant Host as Host (static read, ROUTINE, once a day per enabled venue)
    participant F as state/venue-symbols.json
    participant B as Bridge
    participant W as LinkHostWorld (desktop)
    participant UI as New bot dialog (UI thread)
    participant Pool as Pool thread
    Host->>Host: provider.refresh() then listed_symbols() (the same exchangeInfo, one request)
    Host->>F: write when a list changed, and at the 30 s heartbeat
    B->>F: look every 0.5 s
    B-->>W: snapshot and events of kind symbols
    UI->>Pool: SymbolListReader.load(venue) on the first open of the picker, and again on an open once the list is a day old
    Pool->>W: RemoteSymbolCatalog.list_symbols(venue)
    alt file live and the venue read
        W-->>Pool: VenueSymbolList(symbols, read_at)
        Pool-->>UI: queued answer; the dialog notes "Symbols as the host read them N h ago."
    else link down, file missing or stale, venue not read
        W-->>Pool: VenueSymbolsNotPublishedError (the host's words)
        Pool-->>UI: failure bar with Retry; the dialog says it; no list
    end
```

The exchange is asked once a day by the host, never by the desktop. (The venue's account has its own job and cadence, `BOT-241`:
`07-deployment.md`, "The account is the venue's, read once".) A list is at most as old as the host's last static read
(24 h by `STATIC_EVERY_S`, brought forward at most every `ASKED_STATIC_MIN_S` when a bot is asked for); a symbol listed in the
last hours is missing until then, and the host re-reads a symbol's status at Start (`SymbolStatusGate`), so a stale list cannot
start a bot on a delisted one. The picker's refresh button re-reads the host's last list; it asks no one anything. The reader asks again on an open once a venue's list is `LIST_MAX_AGE_S` (one day) old; the old list stays shown
while the new one is read and stays if that read fails. The first
Connect read of a bot created here takes the path of `BUG-281` above (`refresh-facts` on the first read, again each tick only
while the host reports it not read).

## Built: a backtest from the workbench (EPIC-040D)

[`diagrams/06-backtest-run.puml`](diagrams/06-backtest-run.puml) — *what happens, in order, when the
owner presses Run on the Backtest workbench?* The replay and the candle sync run off the UI thread
(`bots/ui/backtest_workbench/backtest_run_coordinator.py` → `BacktestRunCoordinator.start_backtest`,
`start_sync`) and answer with the id of the action that started them
(`backtest_workbench_presenter.py` → `BacktestWorkbenchPresenter._on_finished`). One fence
(`ActionOwnershipTracker`) covers both, so the page has at most one action at a time. **Cancel**
invalidates the action before it stops the worker (a per-run `threading.Event` the kind's backtester
polls): the answer of a cancelled run is never shown, and the last result stays; a Cancel with
nothing running does nothing. **Another bot selected** replaces the sandbox with that bot's copy,
ends the run the same way and clears the result, because a result is only ever shown beside the
bot it was run for; the same bot read again changes nothing. While the sandbox keeps edits (the
question is open, or the person chose to keep them) it stays the source bot's: it is judged,
replayed and drawn with the market numbers and risk facts that bot came with
(`backtest_workbench_presenter.py` → `BacktestWorkbenchPresenter.follow`; `sandbox_editing.py` → `SandboxEditing.copies`),
never another symbol's, and a run already in flight when the question opens is not cancelled: it
finishes for the sandbox's own bot. **A refusal for candles that
are not stored** offers a sync and never fetches by itself (`BUG-107`); after the sync the same query
runs again with the funding the person chose for it. **A failure** is a command failure to the notifier (`bots.backtest.backtest` or
`bots.backtest.sync`) and the page says "The run failed." only; the exception travels as the
notice's detail (`BOT-169`). The sandbox plan the request carries is a copy, so no step of this
sequence reaches the bot, its orders or the account.

**The candles under the chart before a run (`BOT-233`).** `CandleDrawing.follow` (called on every refresh)
asks `CandlePreview.want` for the window the page is set to (the sandbox's symbol and venue, the chosen
interval and period); only a *different* window starts a read, so the Bots screen's clock does not. The read
(`GetStoredCandlesQuery`, stored candles of the venue's own market, never a fetch) runs on the thread
manager, and its answer reaches the Qt thread through a queued signal; `CandlePreview`'s own
`ActionOwnershipTracker` drops an answer for a window no longer asked for, so changing the interval twice
quickly draws only the last. The chart is drawn from it unless a result holds it. **Sync candles** from this
state fetches the window (candles, and 1-second klines for a period within `candle_window.py` → `FINE_KLINES_MAX_PERIOD`, through the same `BacktestRunCoordinator.start_sync`
and the run's fence, so it locks Run and Cancel reads "Stop"), then reads the window again instead of
running; a sync a run's refusal offered still runs it again (`sync_offer.py` → `sync_plan`). A read that
raises is a command failure `bots.backtest.candles`, told once.

## Built: the mainnet lock removed (EPIC-039L C4-lite)

**The mainnet gate (C4-lite), built.** Futures mainnet is open to bots since the owner's O2
(2026-10-17): `CLOSED_VENUES` is gone and every path asks only the real-money confirmation
(`TradingVenue.is_mainnet`). No port, no state file, no setting. The 14-day soak and checks T1–T5 are an
optional runbook (`Docs/OPERATIONS/futures_testnet_soak.md`), not enforced by code; the owner manages the
risk.

## Planned: EPIC-039L, a halt that leaves the position (D10, D13)

**Halt that leaves the position (D10) and custody (D13), deferred.** Whether a halt closes or leaves the
position would be decided at the moment of the halt by reading the exchange: a position stays only under
a stop that reads standing and matches the record (`PositionExposureCloser.closes_on_halt` in
`bots/application/services/positions/closer_futures.py` becomes a question about that moment). That also
needs the custody of decision D13: a stop kept under a stopped or halted bot keeps the symbol claimed,
and a check at boot cancels it once the exposure is closed. Today a Futures position is never kept
(`keep_on_stop_closed_reason`), so no path leaves a stop standing under a stopped bot, and a halt that
can close does close (O8). Not built in C3: leaving real-money positions is the larger risk and the owner
has not asked for it.
