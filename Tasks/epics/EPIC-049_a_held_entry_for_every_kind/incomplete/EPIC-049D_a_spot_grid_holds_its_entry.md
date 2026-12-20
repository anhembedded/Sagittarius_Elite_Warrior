# EPIC-049D — The held-entry keeper arms, checks, replaces and cancels a Spot entry order; the sampled gate is the fallback

**Status:** 🟡 In progress (code written 2026-12-20; the pull request is open for review)
**Task type:** Execution
**Reasoning demand:** High — real-money placement, races, weight, a lost-answer window
**Readiness:** Ready — 049C is merged (#786), the independent reviewer read this contract (round 2 of #785), O5b is answered (2026-12-20, "Có, build Spot"), O6 is answered (D23); one prerequisite found while starting it (the executed quantity on `Order`) was delivered first as its own pull request
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🔴 — the first order the bot places while waiting. **Safety by construction: no production kind returns an intent in this task.** `GridKind.held_entry` stays the default `None` until 049E's last step, so merging 049D changes no running bot; the keeper is exercised by a test kind and the fake exchange
**Complexity:** L
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049C merged; the probe verdicts R1–R4, R7, R8 (recorded); O5b

---

## 1. Context and problem

### 1.1 Context
D5, D6, D8, D10, D12, D14, D15 and D23 for Spot LONG, with the revised D7 (the resend waits for `sent_at` + recvWindow + margin; review round 1, blocker 1) and D20 read from the record's state. The keeper is kind-neutral. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) (revision 3) §2, §4.1, §5, §6 and §1a. Code baseline for every anchor: `a7496d6ff` unless the 049C merge moved it (re-read the anchors at start: stop condition (a)).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A wick between two 5 s samples opens nothing. | `BUG-276`: `GridRangeEntry.on_price` judges one sampled price. |
| PRB-2 | An order can double, vanish, expire in a match or be cancelled by hand. | §6 F1–F3, F8, F9; R2 (an ended order's id is reusable), R6 (`-2011` on a filled order), R7. |
| PRB-3 | The existing status read cannot tell "no such order" from "could not ask". | `BotAccountReads.order_status` returns `None` for both; the verdict needs them apart (§5: `unread` never acts). |
| PRB-4 | The placement cannot carry a saved id. | `BotOrderRequests.limit` builds an `OrderRequest` without `client_order_id`, which trading generates; D7 needs the id saved first. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| the decision record | D5, D6, D7 (revised), D8, D9, D10, D12, D14, D15, D20, D23; §5; §6 F1–F3, F8–F10, F14 | Authoritative | `63b82f6a3` |
| 049C's code | `HeldEntryIntent`, `HeldEntryRecord`, `HeldEntryTiming`, `held_entry_verdict`, `IBotKind.held_entry`, `GridRuntime.held_entry` | Authoritative | the 049C merge commit |
| `src/modules/bots/application/kinds/grid/watch/grid_range_entry.py` | → `GridRangeEntry.waits_for_the_range`, `on_price`, `_attempt`, `_budget_registers` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/recovery/grid_resume_sequence.py` | → `GridResumeSequence._gate_closed` (the flat Resume's wait) | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/services/orders/bot_order_gateway.py` | → `BotOrderGateway.place_limit`, `cancel`, `_submit_paced`, `_submit` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/services/orders/bot_order_requests.py` | → `BotOrderRequests.limit`, `_request` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/services/orders/bot_account_reads.py` | → `BotAccountReads.order_status` (the read that conflates) | Authoritative | `a7496d6ff` |
| `src/modules/trading/contracts/i_account_activity.py` | → `IAccountActivity.find_order` (`None` when none, `OrderOutcomeUnknownError` when it could not ask) | Authoritative | `a7496d6ff` |
| `src/modules/trading/contracts/order_request.py`, `client_order_id.py` | → `OrderRequest.client_order_id`; the module docstring that says a resend is an idempotent retry (false after R2) | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/kinds/grid/protection/protection_futures.py` | → `ProtectiveStopService` (record-then-send, supervise, orphan cancel) | Reference | `a7496d6ff` |
| `src/modules/bots/application/services/orders/protective_stop_request.py` | the saved-id request shape | Reference | `a7496d6ff` |
| `src/modules/bots/application/event_handlers/bot_event_router.py`, `application/services/watches/user_stream_watch.py` | how `BotOrderFill`/`BotOrderEnd` reach the executor; the reconcile on `CONNECTED` | Authoritative | `a7496d6ff` |
| `src/modules/bots/application/services/watches/bot_price_watch.py` | → `CHECK_EVERY_SECONDS` (the 5 s beat the 45 s check counts on) | Reference | `a7496d6ff` |
| `src/modules/bots/domain/grid/grid_entry_gate.py` | → `entry_gate`, `entry_price`, `better_is_lower` | Authoritative | `a7496d6ff` |
| `src/modules/bots/domain/bot_kind_inputs.py`, `trading/adapters/binance/spot/spot_metadata_parser.py` | → `PriceBand` (`PERCENT_PRICE_BY_SIDE`, `BUG-147`: already read; R1's floor is 0.5 x the 5-minute average) | Reference | `a7496d6ff` |
| `src/modules/trading/adapters/binance/order_enum_parsing.py` | `EXPIRED_IN_MATCH` reads as `EXPIRED` (self-trade prevention) | Reference | `a7496d6ff` |
| `src/modules/trading/application/session/emergency_stop/handler.py` | a symbol-wide cancel: the entry's `CANCELED` then reads "not asked by the bot" | Reference | `a7496d6ff` |
| `src/modules/trading/adapters/binance/spot/spot_user_data_stream.py` | → the Spot user stream's connect (`bsm.user_socket()`): R4 found the testnet's REST listen key answers `410` | Authoritative | `a7496d6ff` |
| `derisk/R1…R10` | R1 floor, R2 duplicate/reuse, R3 weight 4, R4 stream, R6 `-2011`, R7 | Authoritative | `63b82f6a3` |

### 1.4 Scope
- **In scope:**
  - `bots/application/services/entry/` (new): `held_entry_keeper.py` (arm, on stream event, on beat, cancel), `held_entry_arming.py` (the pre-arm judgement: side of the market, price band, balance, budget), `held_entry_reading.py` (one read → `HeldEntryEvidence`), `held_entry_notices.py` (the alerts as one event type); each ≤ 400 lines
  - the gateway: `BotOrderRequests.limit` gains an optional saved `client_order_id`; `BotOrderGateway.place_limit_with_id`; one typed read `BotOrderGateway.read_order(client_order_id)` over `IAccountActivity.find_order` that returns the order, `None`, or raises an unread marker (`BotAccountReads.order_status` is left as is)
  - `GridRangeEntry.waits_for_the_range` and `GridResumeSequence._gate_closed` call `arm` after the `PRICE_OUTSIDE_RANGE` transition; `GridRangeEntry.on_price` returns before the gate while a record is live (H1)
  - the keeper's wiring in `GridExecutor` and the composition root; the 45 s check as a counter on the existing 5 s beat; the stream callbacks only enqueue
  - the Start-check information row `HELD_ENTRY_CAPITAL`
  - `client_order_id.py`'s docstring (a resend is idempotent only while the first order is open); the log lines of the keeper under `App.Bots.HeldEntry` (and `scripts/render_log_templates.py --write`)
  - tests on the fake exchange and a test kind (`HeldEntryTestKind`) that returns an intent
- **Out of scope:** the fill path, the held-opening start, the restart reconcile, Stop and `switch_off` cancelling the entry (049E); `GridKind.held_entry` (stays `None` until 049E); Futures (049F); the replay (049G); words and screens (049H); the held ladder (D22)
- **Invariants to preserve:** H1 (one entry mechanism armed at a time); an old record never arms an order (D15); every read is `ROUTINE` and an unread changes nothing (§5); the keeper names no Grid word; the keeper acts only on the bot's worker (callbacks enqueue); a resend uses the same id only after `sent_at` + 10 s and a second `None` read, a replacement always a new id; a cancel is followed by a status read before anything is concluded (F2); `reduce_only` false; no production kind opts in; no new dependency, setting or config key; the fake exchange is never evidence about Binance

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | No double buy and no orphan order in any scenario | the fake-exchange scenarios of §6 (F1, F2, F3 before and after the window, duplicate answer) | PRB-2 |
| CR-2 | The worst case is the sampled gate, once the order is proven terminal, with one alert | scenarios end in `ENDED` + gate on + one notice | PRB-2 |
| CR-3 | The weight stays small | at the 5-bot cap, at most 7 status reads a minute per venue on Spot (4 weight each: 28/min, R3) in a test that counts reads | PRB-2 |
| CR-4 | A restored old bot places nothing | a bot loaded without the record, restarted and resumed from `RECOVERING`, sends zero orders | PRB-1 |

## 3. Acceptance criteria
- [x] 1. A Spot Grid (test kind) started with the price on the worse side of its trigger saves a record `SENDING`, sends one `LIMIT GTC` under that saved id (reduce-only false), moves the record to `RESTING` on the exchange's `NEW`, and the sampled gate stays off.
- [x] 2. A start with the price at or past the trigger, a trigger the price band refuses, a balance too short or a budget refused sends no order; the bot waits on the sampled gate and says why once.
- [x] 3. A status read of `CANCELED` (not asked by the bot, record not `ENDING`) never replaces the order: the bot falls back to the sampled gate with one alert (D20).
- [x] 4. `EXPIRED` (including a self-trade expiry) and `REJECTED` with nothing executed are replaced with a **new** id at most twice, at least 60 s apart, only while the price is still on the worse side, trading is on and the budget registers; the third time it falls back with one alert.
- [x] 5. A send whose answer was lost: before `sent_at` + 10 s the keeper only reads; after it, with a second read still `None`, it resends the **same** id (at most twice); a duplicate answer adopts the first order; it never resends the id of an order a read shows ended.
- [x] 6. An order that filled (even if absent from the open-orders list) is never placed again; a cancel's `already_gone` is followed by a status read (F1, F2).
- [x] 7. A read the weight gate refuses, or that raises the unread marker, changes nothing; the sixth unread in a row alerts once, then the keeper retries the read every 30 minutes and alerts at each retry still unread; a stream event or a stream `CONNECTED` ends the mode (D23).
- [x] 8. A bot stored without a record, restored, resumed from `RECOVERING` or restarted by the host update places zero orders (D15).
- [x] 9. The status check costs at most 7 reads a minute on a venue with five waiting bots (CR-3).
- [x] 10a. **The late-request fact (review round 2):** on the Spot testnet, by hand, a signed order whose timestamp is older than the `recvWindow` is refused with `-1021` and no order appears in the open-orders list; `sent_at` is the signing timestamp or earlier, and the resend margin (5 s) exceeds the host's clock-skew tolerance (`CLOCK_SKEW_LIMIT_MS` = 1,000 ms). The resend rule of D7 is relied on only after this is recorded; if the exchange accepts a late request, stop (condition (g)).
- [~] 10. On the Spot testnet, run by hand with a test bot: the keeper's placement, the status read by id and its own cancel behave as R2/R4 recorded, **and** the application's Spot user stream connects on `SPOT_TESTNET` (R4 found the REST listen key answers `410`); if it cannot, the result is recorded and the owner decides (stop condition (c)).

## 3a. Reuse
`None: no UI need`. Searched `capabilities.md` (order placement, idempotency, record-then-send, retry): no row. Reused, named: `BotOrderGateway` and its pacer (`_submit_paced`), `OrderRequest.client_order_id`, `IAccountActivity.find_order`, `ClientOrderId`, `GridHousekeeping.register`, `ProtectiveStopService`'s record-then-send shape, `BotPriceWatch`'s beat, `PriceBand`, `BotOrderFill`/`BotOrderEnd` routing.

## 4. Approach

### 4.1 Selected solution
- **Solution:** `HeldEntryKeeper` of the decision's §4.1 over 049C's record and verdict, on the bot's worker; arming at the two entry points; the 45 s check as a counter on the 5 s beat; a typed read that keeps "none" and "unread" apart.
- **Rationale:** the protective stop's record-then-send/supervise shape (P5); the verdict is a table, not branches (P1). Delivered **dark** (no production kind opts in) so each slice is verifiable on its own and nothing changes for a running bot (D15, and the order of 049D then 049E).
- **Authority:** the decision record revision 3 (D5–D10, D12, D14, D15, D20, D23) and the owner's O5b (2026-12-20).

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `bot_order_requests.py` → `BotOrderRequests.limit`; `bot_order_gateway.py` → `BotOrderGateway.place_limit_with_id` | an optional saved `client_order_id` flows into `OrderRequest`; the existing `place_limit` is unchanged | a test: the request carries the saved id; the old path unchanged |
| 2 | `bot_order_gateway.py` → `BotOrderGateway.read_order`; `held_entry_reading.py` | one `find_order` read at `ROUTINE`; a typed result `Found(order)` / `Absent` / `Unread(reason)`; mapped to `HeldEntryEvidence` | table test: an order, `None`, `OrderOutcomeUnknownError`, a closed weight gate |
| 3 | `held_entry_arming.py` | judge: price strictly on the worse side (D6), the trigger inside the band (`PriceBand`), the balance, the budget (`GridHousekeeping.register`), trading on; else "not armed" with the reason | scenarios of AC 2 |
| 4 | `held_entry_keeper.py` → `arm` | save the record `SENDING` (with `sent_at`), then send under the saved id; map the outcome to the matrix | scenario AC 1; a crash between save and send leaves a `SENDING` record |
| 5 | `held_entry_keeper.py` → `on_stream_event` | `NEW`, partial, fill, end events → verdict → action (fill and partial are 049E: here they only record `FILLED`/`PARTIAL` and raise a notice) | stream scenarios |
| 6 | `held_entry_keeper.py` → `on_beat` | the 45 s counter on the 5 s beat; one read; the verdict; the 30-minute unread mode (D23); the resend window; the replacement bound | AC 3–7, 9 |
| 7 | `held_entry_keeper.py` → `cancel` (also the verdict's `CANCEL_AND_REREAD`: `cancel_asked`, then the status read; `reconstruction_done` is set only after the order's trades and the holding showed nothing; `BOOK_PARTIAL` while `ENDING` books the growth and asks for the cancel again on the next beat; the record advances through `HeldEntryRecord.acknowledged_at`, `read_none_after_window`, `reconstruction_done`) | save `ENDING`, cancel by id, always read the status after (also when `already_gone`) | AC 6; the cancel-race scenario (cancel loses to a fill) |
| 8 | `grid_range_entry.py`, `grid_resume_sequence.py` | call `arm` after `PRICE_OUTSIDE_RANGE`; `on_price` returns while a record is live (H1); no call when the kind returns `None` | the sampled-gate tests pass unchanged; the H1 test |
| 9 | the Start-check row; `GridExecutor` and composition wiring | `HELD_ENTRY_CAPITAL`: "while it waits the exchange holds N USDT"; the keeper constructed by the composition root | the row test; the boot test |
| 10 | `client_order_id.py` docstring; log lines; `render_log_templates.py --write` | the docstring says the resend is idempotent only while the first order is open (R2); each decision logs under `App.Bots.HeldEntry` | the template-catalogue guard green |
| 11 | scenario suite on the fake exchange | the 14 scenarios of §6 AC rows, each red on a deliberate mutation then green | one test file per group |
| 12 | testnet by hand (AC 10) | a test bot places, reads, cancels on the Spot testnet; the stream connect check | the result in this task's Implementation notes |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** (a) an anchor of 1.3 no longer matches its baseline after the 049C merge (re-read, report); (b) the fake exchange cannot reproduce a scenario without changing its contract (stop: a double that diverges from the real adapter proves nothing, `pitfalls/tests.md`); (c) the Spot user stream cannot connect to `SPOT_TESTNET` (record it; the stream-primary design has then no testnet evidence for 049E: owner's decision); (d) a probe verdict R1–R8 is contradicted by a later reading (stop and report); (e) the gateway's pacer or `_submit` must change for the saved id beyond the optional argument (stop, the contract is revised); (f) a production kind's `held_entry` would have to return an intent in this task; (g) a signed request older than `recvWindow` is accepted by the exchange (the resend window of D7 then has no basis: stop and report).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `bots/application/services/entry/*.py` (new) | the keeper, arming, reading, notices |
| `bot_order_requests.py`, `bot_order_gateway.py` | the saved id; `read_order` |
| `grid_range_entry.py`, `grid_resume_sequence.py` | arm; H1 |
| `grid_executor.py`, composition (`bots/composition/…`) | wiring |
| Start-check module (`HELD_ENTRY_CAPITAL`) | one information row |
| `trading/contracts/client_order_id.py` | docstring only |
| log catalogue | regenerated |
| tests | scenarios, tables |

## 6. Verification
Local note for the Windows PC: run with `--noconftest` (see 049C §6); CI runs the real conftest and is the authority. Test files are in `tests/unit/modules/bots/application/services/` (`entry/` for the keeper's).
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest …/entry/test_the_keeper_arms_and_checks_the_entry.py -k "saves_the_record_before"`; `…/test_a_grid_holds_its_entry_when_its_kind_declares_one.py -k "worse_side"` | unit | one order under the saved id, record saved first, gate off | the keeper test spies on the placement and sees a `SENDING` record; the Grid test (real executor, simulated venue) sees one limit under the saved id | Pass |
| 2 | `…/entry/test_the_arming_judgement.py`; the Grid test `-k "would_fill_at_once or balance_too_short"` | unit | zero orders, reason said | 17 judgement cases (side, band edge 0.5, no band, balance, switch, budget) | Pass |
| 3 | `…/entry/test_the_keeper_arms_and_checks_the_entry.py -k "cancelled_by_someone_else"` | unit | never replaced | placements stay 1; `FELL_BACK_CANCELLED_BY_OTHERS` once; record dropped | Pass |
| 4 | same file `-k "expiry or replacement or sixty_second or partly_filled"` | unit | replaced twice 60 s apart with new ids, then fall back; a partial is held | 3 distinct ids; third expiry falls back; price-turned and gap cases fall back | Pass |
| 5 | same file `-k "lost_answer or after_the_window or late_first_order or duplicate or resends_are_bounded"` | unit | no resend before `sent_at` + 10 s, two reads, then resend; duplicate adopts; an ended id never resent | the late first order that the owner cancels is answered by no second order; mutations of the 10 s edge go red in `test_held_entry_verdict_*` | Pass |
| 6 | same file `-k "filled_order or loses_the_race"` | unit | a filled order is never placed again; a cancel is followed by a read | `fill_before_cancel` ends as `FILLED`, placements stay 1 | Pass |
| 7 | same file `-k "unread or sixth_unread"` | unit | an unread acts on nothing; alert at the 6th; 30-minute retries | zero placements, cancels; alert once; reads resume after 360 beats | Pass |
| 8 | the Grid test `-k "sampled_bot_it_was"` and the whole existing bots suite | unit | zero orders without a record; unchanged otherwise | 5115 existing bots tests pass unchanged with the wiring in place | Pass |
| 9 | same file `-k "seven_reads_a_minute"` | unit | at most 7 reads a minute for five bots | counts 6 or 7 | Pass |
| 10 | by hand on the Spot testnet | manual | the app's stream connects and delivers `NEW` keyed by our id | python-binance `user_socket()` with `testnet=True` delivered `executionReport` `NEW` for the saved id (2026-12-20); the keeper through the app is 049E's AC 11 | Partial |
| 10a | by hand on the Spot testnet: a signed order 20 s older than `recvWindow` 5000, then the status and the open orders | manual | `-1021`, no order | `-1021 Timestamp for this request is outside of the recvWindow.`; status `-2013`; no open order | Pass |
| all | the commit tier, `tests/unit/architecture`, the template-catalogue guard, `render_log_templates.py --check`, every test naming the touched symbols | unit | green | bots non-UI 6318 passed locally; ruff and format clean; mypy: no error in `modules/bots`; only `test_verify_against_base` fails (a Windows worktree test) | Pass |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/05-building-blocks.md` (the keeper and its parts), `06-runtime.md` (the sequence of §4.2 and the 45 s check with its weight), `08-concepts.md` (the record), `10-quality.md` (the timing constants), and SPEC-014's Start-check row; the rest of 049H's words stay for 049H.

## Implementation notes
- **A prerequisite the contract did not list.** `IAccountActivity.find_order` returned an `Order` that had dropped `executedQty`, so the verdict could not tell an order that ended with nothing from one that ended holding a position (R5). `Order.executed_quantity` (default 0) and its two mappers were delivered first as PR #789.
- **A duplicate id needs no new reason.** Spot's `-2010 Duplicate order sent` and Futures' `-4116` surface as an ordinary refusal; the keeper reads the order after a refused **resend** and adopts it when it is found, so the trading error translator is untouched.
- **Free balance, not total.** `BotAccountReads.holding` returns free plus locked; the arm judges `free_holding`, added beside it.
- **Out of the original list, moved to 049E.** The Start-check row `HELD_ENTRY_CAPITAL` shows what the exchange holds for a bot; no bot holds anything until the opt-in, so the row ships with it.
- **AC 10 split.** (a) done 2026-12-20 on the Spot testnet through the app's own stream mechanism (`BinanceSocketManager.user_socket()` with `testnet=True`, python-binance 1.0.37): it connects and delivers `executionReport` `NEW` keyed by our client id, so R4's REST listen-key `410` does not affect the app. (b) The keeper's place, read and cancel *through the application* needs a Grid that opts in: it is part of 049E's testnet check (AC 11). AC 10a (a signed request 20 s older than a 5,000 ms `recvWindow`): `-1021 Timestamp for this request is outside of the recvWindow.`, status by id afterwards `-2013`, no order listed: the D7 resend window rests on a measured fact.
- **Windows PC.** Local runs use `--noconftest`; the bots suites (non-UI) and the architecture suite pass except `test_verify_against_base` (a git worktree test that does not run on this PC); CI is the authority.
- **Review round 1 of #786 carried over:** the size ceiling cost three splits here too (`held_entry_outcomes.py` holds the cadence and what an outcome does to the record).
- **Review round 1 of #790, answered:** the unread streak sets the cadence in every state and the "entry unknown" notice is said once per record; only a named refusal drops the record (any fault is unanswered and read); a record the store did not take is never followed by a send, and an unsaved cancel is not asked; `RETRY_CANCEL` cancels once and leaves the read to the next beat; `on_stream_event` was deleted (nothing called it; the stream only prompts a read) and a restored record gets its intent from the source or says once that it cannot act on it; tests now fail if the flat-Resume arm or the stream prompt is removed; the read logs a warning. Docs touched, corrected from the contract's §7: only `05-building-blocks.md` and `06-runtime.md`; `08-concepts.md`, `10-quality.md` and the Start-check row go with the opt-in (049E).
