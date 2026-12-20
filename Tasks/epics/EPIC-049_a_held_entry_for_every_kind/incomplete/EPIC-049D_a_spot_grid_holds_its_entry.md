# EPIC-049D — A Spot Grid holds its entry as a resting limit, checks it and replaces it within a bound

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** High — real-money placement, races, weight
**Readiness:** Draft — waits on 049B's verdicts, 049C, and the owner's O5b (O6 answered: D23)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🔴 — the first order the bot places while waiting
**Complexity:** L
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049B's R1 and R2 verdicts (the duplicate-id behaviour and the price filters), 049C; O5b

---

## 1. Context and problem

### 1.1 Context
D5–D10, D12, D14, D15 for Spot LONG: `HeldEntryKeeper` (arm, stream event, 45 s beat, cancel), the Grid's `held_entry`, the sampled fallback and the capital row. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | A wick between two samples opens nothing. | BUG-276. |
| PRB-2 | An order can double, vanish or be cancelled by hand. | §6 F1–F3, F8, F9. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/application/kinds/grid/watch/grid_range_entry.py` | → `GridRangeEntry.waits_for_the_range`, `on_price` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/services/orders/protective_stop_request.py` | the record-then-send shape | Reference | `b87f2b3` |
| `src/modules/trading/contracts/i_account_activity.py` | → `find_order` | Authoritative | `b87f2b3` |
| `src/modules/bots/application/services/watches/bot_price_watch.py` | → `CHECK_EVERY_SECONDS` | Reference | `b87f2b3` |

### 1.4 Scope
- **In scope:** `bots/application/services/entry/` (the keeper), `kinds/grid/` (`GridKind.held_entry`, the arming at the two entry points), the keeper's wiring, the Start-check row `HELD_ENTRY_CAPITAL`, tests on the fake exchange
- **Out of scope:** the fill path (049E), Futures (049F), the replay (049G), words (049H)
- **Invariants to preserve:** H1 (one entry mechanism armed); an old record never arms an order (D15); every read `ROUTINE`; the keeper knows no Grid word; the fake exchange is not evidence about Binance

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | No double buy | fake-exchange scenarios F1–F3 | PRB-2 |
| CR-2 | Worst case is the sampled gate | every failure ends there with one alert | PRB-2 |

## 3. Acceptance criteria
- [ ] 1. A Spot Grid with a trigger on the worse side of the market places one limit under a saved id and the sampled gate is off.
- [ ] 2. A status read shows `CANCELED`, `EXPIRED`, `REJECTED` or `None` and the bot acts per §5, at most twice 60 s apart, else falls back with one alert.
- [ ] 3. A bot restored from an old record places nothing.
- [ ] 4. A refused read changes nothing.

## 3a. Reuse
`None: no UI need`; reuses `IOrderSubmission`, `IAccountActivity`, `ClientOrderId`.

## 4. Approach

### 4.1 Selected solution
- **Solution:** The keeper of the decision's §4.1 behind the port.
- **Rationale:** Record-then-send, supervise, reconcile: `EPIC-039L`'s shapes.
- **Authority:** The decision once accepted and 049B's verdicts.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | keeper `arm` | save then send | a record and an order |
| 2 | keeper `on_beat` | status read by id each 45 s | the §5 action |
| 3 | `GridRangeEntry` | off while armed | H1 test |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** 049B overturns the entry order, the duplicate-id behaviour or the status read (stop and report).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/modules/bots tests/integration/bots -q` | unit/integration | pass | Not done | Not done |
| 2 | the testnet rows R2, R4, R7 recorded | manual | verdicts | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/MODULES/bots/06-runtime.md` (049H)
