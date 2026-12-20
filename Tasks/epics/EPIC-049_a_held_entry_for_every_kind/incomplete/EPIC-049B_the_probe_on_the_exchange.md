# EPIC-049B — The ten exchange rows have verdicts, so the build rests on Binance's behaviour and not on this record's guesses

**Status:** 🔵 Backlog
**Task type:** Research
**Reasoning demand:** Medium — measured facts on a live exchange; the owner runs them
**Readiness:** Draft — waits on the owner enrolling the Spot-testnet and Futures-testnet keys (O4 answered: the owner will create them) and on the owner's scope confirmation (O5)
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟡 — placing orders (testnet, or minimum notional on mainnet)
**Complexity:** M — ten small experiments
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049A accepted; the testnet keys enrolled (O4)

---

## 1. Context and problem

### 1.1 Context
R1–R10 of [`derisk/README.md`](../derisk/README.md). The owner has no testnet keys; mainnet-only rows (R1, R3, R9) create no order. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Which facts of the decision record are only guesses? | ⚠️ items of §1: acceptance of the entry, status weights, cancel retention, who cancelled, margin lock, OTO availability. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `derisk/README.md` | the Summary table | Authoritative | `b87f2b3` |
| `src/modules/trading/contracts/i_account_activity.py` | → `IAccountActivity.find_order` | Reference | `b87f2b3` |
| `src/modules/trading/contracts/i_venue_weight_meter.py` | → `IVenueWeightMeter.read` | Reference | `b87f2b3` |

### 1.4 Scope
- **In scope:** `derisk/R{n}_{slug}.md` files, the Summary table and the decision's ⚠️ lines; throwaway spike code only in a fenced block or outside the repository
- **Out of scope:** anything under `src/`
- **Invariants to preserve:** an experiment on mainnet is real money and is the owner's call; no experiment places an order that can fill on mainnet without the owner's word

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Each row has a verdict | Confirmed / Overturned / Inconclusive / Measured | PRB-1 |

## 3. Acceptance criteria
- [ ] 1. R1–R10 each have a file with the question, what was run, the result and the verdict.
- [ ] 2. Every verdict that overturns the record changes the record before 049C starts.

## 3a. Reuse
`None: no UI or application need`.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Run the rows in the order of the table; stop the Spot slice's rows before the Futures'.
- **Rationale:** Research; authority: the decision's §7.
- **Authority:** Use existing verbs (`order-dry-run`, the order CLI) — ⚠️ which verbs place and cancel by client id is read at the start of this task.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `derisk/R1…` | run R1, R3, R9 | verdicts without an order |
| 2 | `derisk/R2…` | run R2, R8 first on Spot | status and lock facts |
| 3 | `derisk/R4…` | run R4–R7 | fill, partial, race, cancel facts |
| 4 | `derisk/R10…` | run R10 on the fake exchange then the testnet | restart fact |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** A row shows the exchange refuses the entry order on the owner's account (then D5 changes: stop and report).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | the owner's run, each `R{n}` file with raw evidence | manual | a verdict per row | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`derisk/README.md`, the decision's §1
