# EPIC-049B — The ten exchange rows have verdicts, so the build rests on Binance's behaviour and not on this record's guesses

**Status:** 🟡 In progress (the ten rows ran 2026-12-20; the pull request is open for the owner; the file moves to `completed/` when the owner merges it)
**Task type:** Research
**Reasoning demand:** Medium — measured facts on a live exchange, read against the decision record
**Readiness:** Ready — the testnet keys are enrolled in the owner's `.env` (O4); the contract meets the Research standard (task-contract §3: sections 1.2, 2, 3 and a plan); the stop conditions are in 4.3
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟡 — placing orders on the **testnets only**; nothing is sent to a mainnet venue
**Complexity:** M — ten small experiments
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** 049A accepted; the testnet keys enrolled (O4)

---

## 1. Context and problem

### 1.1 Context
R1–R10 of [`derisk/README.md`](../derisk/README.md). The owner enrolled Spot-testnet and Futures-testnet keys and a separate read-only Spot mainnet key in the gitignored `.env`; the mainnet key is used only for reads that create nothing. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Which facts of the decision record are only guesses? | ⚠️ items of §1: acceptance of the entry, status weights, cancel retention, who cancelled, margin lock, OTO availability. |
| PRB-2 | Does any measured fact contradict a row of the record? | A row built on an assumed exchange behaviour (D5, D7, D9, D14, D20, F9). |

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
| CR-1 | Each row has a verdict | Confirmed / Overturned / Inconclusive / Measured, with the raw result and what was not proven | PRB-1 |
| CR-2 | No order on a mainnet venue; no secret written anywhere | Zero mainnet order requests; `git grep` of the diff finds no key | PRB-1 |
| CR-3 | Every contradiction is surfaced before a build task starts | A verdict that overturns a decision row changes the record first, or stops the work | PRB-2 |

## 3. Acceptance criteria
- [x] 1. R1–R10 each have a file with the question, what was run, the result and the verdict (`derisk/R1…R10`).
- [x] 2. Every verdict that overturns the record changes the record before 049C starts: none overturns a row; the refinements are in the record's §1a and the `derisk/README.md` Amendments.
- [x] 3. No order on a mainnet venue and no secret in the diff (CR-2).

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
| 1 | `grep -c "^- \*\*Verdict:" derisk/R*.md` shows one verdict line in each of ten files | manual | ten files, one verdict each | the ten files in `derisk/`, run 2026-12-20 | Pass |
| 2 | read the decision record's §1a and the Amendments list against each file's "What it does" | manual | no row overturned; refinements recorded | `decisions/…#1a`, `derisk/README.md` | Pass |
| 3 | `git grep -nE "[A-Za-z0-9]{40,}" -- Tasks/epics/EPIC-049*` finds no key; the helper requested no mainnet write (a hard-coded read-only guard) | manual | no secret; no mainnet order | the spike's guard and the grep | Pass |
| 4 | `python3 scripts/check_skill_prompt_references.py`, `tests/unit/test_task_board_is_consistent.py`, `tests/unit/architecture/test_claude_tree_is_wired.py` | integration (documentation guards) | green | `check_skill_prompt_references.py`: OK, 7 checks over 49 documents; the two pytest files: 78 passed (run with `--noconftest`: the unit conftest's network block needs `socket.sendmsg`, absent on this Windows PC); the Gantt rendered by `mmdc` 11.17.0 to a 14 KB SVG | Pass |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`derisk/README.md`, `derisk/R1…R10`, the decision's §1a, the epic's README and TRACKING

## Implementation notes
- **Where it ran.** The owner's PC, 2026-12-20, base `8ef8b9fc5` of `claude/design-exchange-held-entry`. Spike code (a signed-request helper, one script per row) lives outside the repository; keys were read from the gitignored `.env` into the process and never printed or written. The mainnet key made only `GET` requests (the helper refuses anything else on a mainnet host): the connection check and the unknown-id status read of R3. The `VPS_*` variables of the same `.env` were not read or used.
- **Deviations, all inside the contract.** (1) The Spot testnet's REST listen key answers 410, so the stream rows used the WebSocket API subscription. (2) ETHUSDT's book is too deep for a one-account fill, so R4–R7 ran on GNSUSDT (a wide-spread symbol) with `selfTradePreventionMode=NONE`. (3) R10's application-side recovery could not run (no held entry exists); the exchange side was measured. (4) Futures weight (R3) was unmeasurable on the testnet's shared counter.
- **Connection check.** Both testnets answered `canTrade: true` and held play money; `SPEC-003`'s own command was not used, the same read was made directly.

## Resume
Done: R1–R10 recorded. Next: the owner answers O5b and confirms D19's Stop reading and D23's retry reading; until then 049C–049H stay `Draft`, none `Ready`. Unproven items are listed in `derisk/README.md`.
