# EPIC-049A — The design of a held entry is on the record and the owner can decide it

**Status:** 🟡 In progress (pull request open, 2026-12-20)
**Task type:** Design
**Reasoning demand:** High — real-money mechanism, a port every kind shares, restart and race scenarios
**Readiness:** Ready — a Design task; choosing is its work
**Source:** the owner, 2026-12-20: *"bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại"* — "a bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again"
**Risk:** 🟢 — documents only
**Complexity:** L — one decision record, a learning page, eight contracts
**Epic (optional):** [EPIC-049](../README.md)
**SPEC (optional):** [`SPEC-014`](../../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
The owner reversed the 2026-10-28 decline and widened the scope to every kind. This task writes the design, the options, the owner's open questions and the task contracts; it changes nothing under `src/`, `tests/` or `scripts/`. Authority: [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | How does a bot keep an exchange-held entry without double-buying, orphaning it or losing it across a restart? | Absence from an open list is not evidence; a cancel races a fill; a restart closes the order session. |
| PRB-2 | What does the owner still have to decide? | Real money: O5b (after the probe) and the confirmations of D19's Stop reading and D23's reading; O1–O4, O1b, O6 and O7 are answered. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| [The decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) | §1–§11 | Authoritative | `b87f2b3` |
| `src/modules/bots/domain/grid/grid_entry_gate.py` | → `entry_gate`, `entry_band`, `entry_price` | Reference | `b87f2b3` |

### 1.4 Scope
- **In scope:** this epic's documents, `Docs/LEARNING/008`, the vocabulary row, the epic index row, the pointer in the 2026-10-27 record
- **Out of scope:** any code, test, guard, script, SPEC or `Docs/MODULES` file (049H writes them once the design is accepted)
- **Invariants to preserve:** documentation-only (`ONBOARDING.md` §7) except that a reviewer is requested by the owner; no model is named; every cited symbol exists at `b87f2b3`

## 2. Evaluation criteria (CR-n)
| ID | Criterion | Target and measurement | Addresses |
| :--- | :--- | :--- | :--- |
| CR-1 | Meets the owner's three points | quoted in §2 | PRB-1 |
| CR-2 | Every real-money behaviour is the owner's | no decision marked default | PRB-2 |

## 3. Acceptance criteria
- [ ] 1. The decision record quotes the owner's direction verbatim and translated and marks only those points 🟢.
- [ ] 2. The record compares options with scores, recommends one and states the unprotected window.
- [ ] 3. Unverifiable facts are marked ⚠️ and have a probe row.
- [ ] 4. Eight task contracts exist; none whose inputs wait on an owner answer is `Ready`.

## 3a. Reuse
`None: no UI or application need`; documents only.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Write the record and its sibling documents; review by a separate session.
- **Rationale:** Design under `CONSTITUTION.md` P5–P7; authority: the owner's request through the coordinating session.
- **Authority:** Reuse `EPIC-039L`'s pattern, `find_order`, the client id, `resume_plan`.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `decisions/DECISION_2026-12-20_…md` | write | the record |
| 2 | `Docs/LEARNING/008_…md` | write | the page |
| 3 | `derisk/README.md` | write | the ten rows |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition
- **Stop conditions:** An input differs in a way that changes the options; every option breaks an invariant; the entry order needs an Engine change (none found).

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| as listed in 1.4 | the in-scope set |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `python3 scripts/check_skill_prompt_references.py` | doc guard | exit 0 | Not done | Not done |
| 2 | `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/unit/test_task_board_is_consistent.py -q` | unit | pass | Not done | Not done |

- **Review:** a code PR gets a reviewer session (`ONBOARDING.md` §7); this contract is revised by the Planner when an owner answer or a probe verdict lands.

## 7. Docs touched
`Docs/LEARNING/008…`, `Docs/LEARNING/README.md`, `Docs/VOCABULARY/README.md`

## Resume (handover to the session that holds the testnet key files, 2026-12-20)

**Where it stands.** The design is complete and reviewed: [PR #784](https://github.com/anhembedded/Sagittarius_Elite_Warrior/pull/784) (draft, documentation only), branch `claude/design-exchange-held-entry`, reviewer verdict PASS at `faee57a` (the head moves when this handover is pushed; the `ci-local.ps1 -Full` job log of the final head is the coordinator's to read before merging; every earlier red `-Full` was a run cancelled by a newer push). Nothing under `src/`, `tests/` or `scripts/` changed. The author session is `session_01TcvhNFHzDyqcWyf4xhU3yP` (its design work ends here); the reviewer is `session_01TcvhNGNZLAdd2rP8TXaJGL` (one reviewer per PR: later rounds go to it by `send_message`), the coordinator is `session_016sGQHsRy729Fp4cY1cTXfu`.

**What the owner decided (🟢, verbatim in [the decision record](../decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) §2).** Held entry common to every kind (D1); still fills below the range (D2); may fill while no host runs (D3); a position below the range is left alone, only a stop loss acts (D18); the order is removed only when completely filled (D19); a cancel the bot did not ask for is never replaced (D20); the owner creates the testnet keys (D21; created 2026-12-20); the held ladder is a later slice (D22); retry every 30 minutes when the order cannot be read (D23); **scope confirmed for the probe (049B) and the seam (049C) only (O5 = B)**; the ladder is laid when the price returns into the range (O1b = A).

**Still open.** **O5b**: after the probe's verdicts, ask the owner in plain Vietnamese whether the Spot slice that places orders (049D, 049E) may be built; nothing that places an order is built before that yes. Two readings to confirm with the owner: D19's Stop (cancel the rest, close what filled) and D23's retry (the retry is the status read). 049C–049H are `Draft`; none is `Ready`.

**What the next session does** (it runs where the owner's key files are, the owner's computer; this cloud session has no keys and was deliberately never given them):
1. Read `CLAUDE.md`, `.claude/ONBOARDING.md`, then this epic's [README](../README.md), the decision record and [`derisk/README.md`](../derisk/README.md). Run `git status` in both repositories first.
2. Check that the owner has enrolled the **Spot-testnet** and **Futures-testnet** keys in the app (the connection page; testnet keys are read from `src/config/secrets.local.json`, which is untracked, `SPEC-003`) and that the exchange connection check passes for both venues. **Never commit a key, never paste one into a document, a log or a pull request**; the two key pairs were pasted once in the author's chat and the owner may want to regenerate them.
3. Complete task [EPIC-049B](EPIC-049B_the_probe_on_the_exchange.md) (a `Research` task): run R1, R3 and R9 first (no order is created), then R2 and R8 on the Spot testnet, then R4–R7, R10; write one `derisk/R{n}_{slug}.md` per row in the format of `.claude/templates/derisk.md`, with raw evidence and a verdict; update the Summary table and the epic's Gantt and matrix. Testnet only: **no order on a mainnet venue, and the owner's live Spot Mainnet bot `q4ndgx` is never touched or restarted.** Spike code stays outside the repository or in a fenced block.
4. A verdict that overturns a row of the decision record changes the record (bump its status and revision) before any build task starts. Then complete 049C's contract to the Definition of Ready and report to the owner and the coordinator; ask O5b.
5. Tooling note: the commit hook runs `.venv/bin/ruff` (pinned `0.16.7`); a different `ruff` first on `PATH` fails the hook with a version mismatch (install-rule: install the pinned one).

