# Charter — EPIC-049 A held entry for every kind

| Field | Value |
| :--- | :--- |
| Document type | Charter (Clarify): why, what, scope, constraints, acceptance; no solution is chosen here (the decision record compares them) |
| Epic | EPIC-049 — a bot whose trigger is a limit holds its entry as an order on the exchange |
| Version | 0.1 (Draft) |
| Status | The direction is the owner's (2026-12-20); the owner confirmed only the probe and the seam (O5 = B); the slices that place orders wait for O5b, asked after the probe's verdicts |
| Origin | The owner's words, quoted in the [README](../README.md) and the decision record §2 |
| Next step | De-risk (the probe), then the owner's O5b (O1–O4, O1b, O6 and O7 are answered) |

**Revision history**

| Version | Date | Author | Description |
| :--- | :--- | :--- | :--- |
| 0.1 | 2026-12-20 | author session | initial draft from the owner's chat |

---

## 1. Problem
### 1.1 Background
[BUG-276](../../../bug_report/completed/BUG-276_a_waiting_grid_with_a_trigger_price_never_sees_a_wick_that_touched_the_trigger.md), [ADR 046](../../EPIC-046_grid_trigger_price/DECISION_2026-10-22_a_grid_trigger_price.md) and the declined [2026-10-27 record](../../EPIC-046_grid_trigger_price/DECISION_2026-10-27_a_triggered_entry_the_bot_cannot_miss.md).

### 1.2 Problem statement
A bot with a limit-style trigger samples the price and can miss a wick (fact: BUG-276, bot `ixr5v8`, 2026-10-27). Unknown: how often it happens on the owner's bots; the bot's own log lines of that wick were never supplied.

## 2. Objectives
### 2.1 Requirement versus solution
**Requirement (owner):** a bot with a trigger price enters at the trigger or better even if the price only touches it between samples, for every kind; the bot must notice if its entry is gone. Candidate solutions (compared in the decision record §3): faster sampling, a held limit, a held conditional order, a latch plus market entry.

### 2.2 Objectives
| ID | Objective | Measure |
| :--- | :--- | :--- |
| O1 | A touch of the trigger opens the bot | the probe and the fake exchange: a fill becomes `entry_filled` |
| O2 | No order is lost, doubled or orphaned | the verdict table's tests; the probe rows R2, R6 |
| O3 | The worst case is today's behaviour once the order is proven terminal | every proven-terminal error path ends in the sampled gate and an alert; an unverifiable order is alerted and is the owner's decision (O6) |
| O4 | Every kind can opt in | one declaration on `IBotKind` |

## 3. Deliverables
| ID | Deliverable | Objective |
| :--- | :--- | :--- |
| D1 | The decision record and its owner questions | O1–O4 |
| D2 | The probe's verdicts | O2 |
| D3 | The port, the record, the keeper, the Grid's adapters | O1–O4 |
| D4 | Replay parity, surfaces, SPEC and module docs | O1 |

## 4. Scope and open decisions
**In scope:** the Grid (Spot LONG; Futures LONG and SHORT) as the first kind; the port for the others.

**Out of scope:** see the README §5.

| ID | Open decision | Candidates | Settled by |
| :--- | :--- | :--- | :--- |
| G1 | The position held below the range | hold with a sell-only ladder · halt · close | owner (O1) |
| G2 | The partial-fill behaviour | settled by the owner 2026-12-20: remove the order only when completely filled (D19) | owner (answered) |
| G3 | What a manual cancel means | settled by the owner 2026-12-20: never replace (D20) | owner (answered, O3) |
| G4 | Testnet or mainnet minimum size | see the decision O4 | owner |
| G5 | A bot that cannot verify its order for long | settled by the owner 2026-12-20: retry every 30 minutes with the gate off (D23) | owner (answered, O6) |

## 5. Constraints and assumptions
### 5.1 Constraints
Real money (`ONBOARDING.md` §7: the owner decides); one host writes, the VPS tab opens no Binance connection (unchanged); no Engine, dependency, setting or secret change; the live bot `q4ndgx` is not touched; the layers and doors of `architecture-rule.md`.

### 5.2 Assumptions
| ID | Assumption | How it is verified | Status |
| :--- | :--- | :--- | :--- |
| A1 | The owner's account accepts a resting `LIMIT` `GTC` entry on each venue and position mode | R1 | Open |
| A2 | A status read by client id answers for a cancelled order and costs a known weight | R2, R3 | Open |
| A3 | A resend with the same client id never creates a second order | R2 | Open |
| A4 | The stream reports a fill, a partial fill and an order end to the bot | R4, R5, R7 | Open |
| A5 | A resting order locks a known amount of quote asset or margin | R8 | Open |

## 6. Acceptance
| ID | Criterion | Metric | Target | How measured |
| :--- | :--- | :--- | :--- | :--- |
| AC1 | No double entry | orders filled for one episode | ≤ 1 position's worth | verdict tests, R6 |
| AC2 | Check cost | status reads a minute on a venue | ≤ 7 at 5 bots | R3 |
| AC3 | Unprotected window stated | document | §6 of the decision | review |

## 7. Approval
| Name | Role | Decision | Date |
| :--- | :--- | :--- | :--- |
| owner | Owner | Pending | Pending |
