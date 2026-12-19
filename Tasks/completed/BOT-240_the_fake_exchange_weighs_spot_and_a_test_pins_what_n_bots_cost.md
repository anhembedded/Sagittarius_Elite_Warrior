# BOT-240 — The fake exchange weighs Spot, and a test pins what N bots cost

**Status:** ✅ Done (2026-12-19)
**Task type:** Execution
**Reasoning demand:** Medium — a ceiling that only falls must be pinned where the later children can lower it, and the Spot weights are documented figures, not measured ones.
**Readiness:** Ready — the decision record lists it as E2 and names what to pin.
**Board:** The fake exchange charges Spot's documented weights, and an integration test pins what five bots on one venue cost per read scope as a ceiling that only falls (E2 of the 2026-12-19 venue-account decision); Spot facts cost 112 a bot, 80 of it the earlier-runs history.
**Source:** the owner, 2026-12-19, accepting the [decision record](../epics/EPIC-047_vps_bots_tab/DECISION_2026-12-19_a_venues_account_is_read_once_and_shared.md) with *"duyệt hết làm đi"*; child E2.
**Risk:** 🟢 — test infrastructure only; no file under `src/` changes.
**Complexity:** M — one table, one test over two venues and three scopes, one old test that assumed a weight.
**Epic (optional):** [EPIC-047](../epics/EPIC-047_vps_bots_tab/README.md)
**Depends on:** None.

---

## 1. Context and problem

### 1.1 Context
`tests/sanity/fake_exchange/request_weight.py` charged Futures' weights and 1 for every `/api` (Spot) path, so a Spot journey's weight was under-counted and no test could say what N bots cost on Spot. The decision record's counts were Futures only.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause |
| :--- | :--- | :--- |
| PRB-2, PRB-3 | The cost of reading per bot is claimed in a record and checked by no test | the measurement was a scratch test, deleted |

### 1.4 Scope
- **In scope:** the Spot table in `request_weight.py`; one integration test; the old test that assumed `/api/v3/account` weighs 1.
- **Out of scope:** any change under `src/`; lowering a cost (E4, E5 do, and lower the pinned figure in the same pull request).
- **Invariant:** a ceiling only falls (`P8`); the weights are Binance's documented ones and say so in the docstring.

## 3. Acceptance criteria
- [x] 1. The fake charges Spot's documented weight per request (`account` 20, `openOrders` 6 with a symbol, `allOrders` and `myTrades` 20, tickers 2, `exchangeInfo` 20).
- [x] 2. A test reads each of facts, planner and fills for five bots on one symbol, on Futures and on Spot, and fails above the pinned weight.
- [x] 3. No other test went red because of the new weights.

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | read the table against the Spot REST "Request weight" page | manual | the listed weights match | the figures are from the documentation as known to the author; not re-read on the live page in this session | Passed with that limit |
| 2 | `test_five_bots_on_one_symbol_cost_no_more_than_the_pinned_weight` (6 cases) | integration | green; red when a ceiling is lowered by 1 | Futures facts 100, planner 125; Spot facts 560, planner 140; fills 0 on both; the Futures-facts ceiling set to 99 failed that case | Passed |
| 3 | `tests/integration/modules/bots`, `tests/unit/fake_exchange`, the weight-meter unit test, `tests/unit/modules/operations/vps_feed`, `tests/unit/architecture` | integration, unit | green | 1 failed, 1808 passed (11 m 49 s); the one failure, `test_a_held_clock_keeps_every_request_in_one_minute`, assumed `/api/v3/account` weighs 1, and now asks the table; rerun with the new test: 137 passed | Passed |

## 7. Docs touched
The decision record's §1.5, §6 and E2 row now carry the Spot figures. No design change in `Docs/MODULES/`: no `src/` file moves.

## Implementation notes
- The Spot facts read is dominated by the earlier-runs inventory (`allOrders` and `myTrades` twice each, 80 of 112), which the fills handler's `CachedHistoryReader` does not share: a finding for E4 and E5, not fixed here.
- `ExchangeCallPolicy` gates at 70 % of the venue's limit; no existing Spot journey crossed it with the new weights (the integration directory is green).
