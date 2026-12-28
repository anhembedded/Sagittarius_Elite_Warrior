# EPIC-050B — Add `ACCOUNT` cooldown in `FactsRefresher._take_requests()` and skip idle queue-view rebuilds

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Low — mirrors the existing `ASKED_STATIC_MIN_S` (`BUG-281`) cooldown pattern directly in the same class.
**Readiness:** Draft — `ASKED_ACCOUNT_MIN_S` conflicts with `test_an_asked_refresh_brings_the_venues_account_read_forward` (`BOT-241` E6, which calls `request("draft001")` only 5 s after the startup read at `t = 25` and expects a second read before `t = 85`). Owner must choose: relax that test / keep a shorter cooldown, or drop the `ACCOUNT` cooldown and ship only the idle queue-view optimization.
**Source:** Owner request (2026-12-29): *"vậy giờ bạn check xem xem . đón xem sẽ có cơ chết nào ko tối ưu, list ra , sau đó check tui nó thử"* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "Check and predict what mechanisms might be suboptimal, list them, and verify them." / "Create one epic task for everything you discovered."
**Risk:** 🟢 — bounded pacing tweak in `FactsRefresher`; `vps_facts_refresher.py` is currently at 397/400 lines so helper logic must stay compact or live in `vps_refresh_work.py`/`vps_refresh_order.py`.
**Complexity:** S — small change with deterministic unit tests in `tests/unit/modules/operations/vps_feed/`.
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
At commit `e1031b44c`:
1. `FactsRefresher._take_requests()` (`vps_facts_refresher.py:211-218`) protects `STATIC` reads with `ASKED_STATIC_MIN_S = 300.0` (`_ask_for_the_rules`, `BUG-281`), so refreshing N bots on one venue costs one rules read. Right below it (line 217), `self._account_due.done(self._targets[bot_id].venue, now)` pulls `ACCOUNT` (26 weight on Spot) straight to `now` with **no cooldown**, so clicking refresh on two bots on the same venue seconds apart re-reads `ACCOUNT` every time.
2. `FactsRefresher.step()` (`vps_facts_refresher.py:153-155`) calls `build_refresh_queue_view(self._snap(self._clock()))` on every step even when `job is None` and nothing changed (every `IDLE_S = 5.0`).

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Rapid asked refreshes on the same venue re-read `ACCOUNT` without cooldown, spending extra weight and competing with bot rounds on Spot. | `FactsRefresher._take_requests` calls `self._account_due.done(venue, now)` unconditionally instead of checking elapsed time since last account read. |
| PRB-2 | `step()` rebuilds `RefreshQueueView` on every idle wake-up. | No dirty/elapsed gate around `build_refresh_queue_view`. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/operations/application/vps_facts_refresher.py` | `FactsRefresher.step`, `_take_requests`, `_ask_for_the_rules` (`#L140-L225`; `_take_requests` at `#L206`) | Authoritative | `e1031b44c` (397 lines) |
| `src/modules/operations/application/vps_refresh_work.py` | `ASKED_STATIC_MIN_S`, `VenueDues` (`#L36-L113`) | Authoritative | `e1031b44c` |
| `src/modules/operations/application/vps_refresh_order.py` | `build_refresh_queue_view` (`#L322-L364`) | Reference | `e1031b44c` |
| `tests/unit/modules/operations/vps_feed/test_a_venues_account_is_read_once_on_its_own_cadence.py` | `test_an_asked_refresh_brings_the_venues_account_read_forward` (`#L104-L116`) | Authoritative | `e1031b44c` |

### 1.4 Scope
- **In scope:** Add cooldown guard for asked `ACCOUNT` reads (e.g. `ASKED_ACCOUNT_MIN_S` or checking `last_account_at` vs `every = self._settings.account_every_s(venue)`), skip redundant `build_refresh_queue_view` when nothing changed on idle ticks, keep `vps_facts_refresher.py <= 400` lines.
- **Out of scope:** Changing `ACCOUNT_DEFAULT_SPOT_S`, `ACCOUNT_DEFAULT_FUTURES_S`, `BUG-290` ordering, or `RefreshQueueView` schema.
- **Invariants to preserve:** `BOT-241` E6 must still hold — an asked refresh brings `ACCOUNT` forward when the last account read is older than the cooldown (and when never read yet); `test_no_new_god_files_appear[src]` must pass (`vps_facts_refresher.py <= 400`).

## 2. Acceptance criteria
- [ ] 1. When a venue's `ACCOUNT` was read less than the owner-selected `ASKED_ACCOUNT_MIN_S` ago (must be `<= ACCOUNT_DEFAULT_SPOT_S = 60.0` and reconciled with `BOT-241` E6), asking for a second bot on that venue does **not** pull `ACCOUNT` back to `now`.
- [ ] 2. When no `ACCOUNT` read ran within the cooldown window (or on first ask), `BOT-241` E6 still brings `ACCOUNT` forward to `now`.
- [ ] 3. `vps_facts_refresher.py` remains `<= 400` lines.
- [ ] 4. Idle `step()` ticks (`job is None`, unchanged targets/pending/deferred/budgets) do not rebuild `RefreshQueueView`.

## 3a. Reuse
Checked `.claude/rules/capabilities.md` — reuses the existing `ASKED_STATIC_MIN_S` pattern and `VenueDues` in `vps_refresh_work.py`.

## 4. Approach

### 4.1 Selected solution
- **Solution (pending owner decision):** Option A — add `ASKED_ACCOUNT_MIN_S` (`<= ACCOUNT_DEFAULT_SPOT_S = 60.0`) on `VenueDues.bring_forward(venue, now, min_age_s)` and adjust `test_an_asked_refresh_brings_the_venues_account_read_forward` (`BOT-241` E6) accordingly. Option B — keep instant `ACCOUNT` re-pull (preserve `BOT-241` E6 unchanged) and ship only the idle `RefreshQueueView` skip.
- **Rationale:** `test_an_asked_refresh_brings_the_venues_account_read_forward` currently requests a refresh only 5 s after the startup account read (`t = 25`, expecting a second read before `t = 85`), so locking a cooldown without owner approval would contradict an existing contract test.
- **Authority:** Pending owner choice before moving `Readiness` from `Draft` to `Ready`.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `vps_refresh_work.py` → `VenueDues` | Record last completion time in `done()` and add `bring_forward(venue, now, min_age_s)` | Cooldown helper stays outside god-file |
| 2 | `vps_facts_refresher.py` → `_take_requests` | Replace unconditional `self._account_due.done(venue, now)` with `bring_forward` | No duplicate `ACCOUNT` pull inside cooldown |
| 3 | `vps_facts_refresher.py` → `step` | Skip rebuilding `RefreshQueueView` on unchanged idle ticks | Lower idle CPU overhead |
| 4 | `tests/unit/modules/operations/vps_feed/` | Add cooldown & `BOT-241` E6 regression tests | Pass cleanly |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** If an existing `BOT-241` E6 test requires bringing `ACCOUNT` forward within `< 30 s` of a previous read, halt and adjust `ASKED_ACCOUNT_MIN_S` or ask the owner.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/modules/operations/application/vps_refresh_work.py` | Add `ASKED_ACCOUNT_MIN_S` and `VenueDues.bring_forward` |
| `src/modules/operations/application/vps_facts_refresher.py` | Call `bring_forward`; guard idle queue-view rebuild |
| `tests/unit/modules/operations/vps_feed/...` | Add cooldown tests |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–2 | `pytest tests/unit/modules/operations/vps_feed/ -q` | unit | Cooldown suppresses rapid re-pull; stale read still pulled forward | Not done | Not done |
| 3 | `pytest tests/unit/architecture/test_god_files_only_shrink.py -q` | unit | `vps_facts_refresher.py <= 400` | Not done | Not done |
| 4 | `pytest tests/unit/modules/operations/vps_feed/ -k "idle_queue" -q` and `ci-local.ps1 -Full` on PR | unit/rest | Idle ticks skip rebuild; full CI PASS | Not done | Not done |

- **Review:** Independent full-rubric reviewer session at PR push (`ONBOARDING.md` §7).

## 7. Docs touched
`Docs/MODULES/operations/` — update the timing constant note if `ASKED_ACCOUNT_MIN_S` is documented there; verify during execution.

## Implementation notes (written when done)
Not started yet.
