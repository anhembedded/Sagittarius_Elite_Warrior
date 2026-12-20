# EPIC-049 — A bot whose trigger is a limit holds its entry as an order on the exchange

- **Status:** 🔵 Planned — the design (049A) and the probe (049B, 2026-12-20) are written and in review; nothing is built and no build task is `Ready`; the owner confirmed only the probe (049B) and the seam (049C) (O5 = B), and every order-placing slice waits for O5b, asked after the probe
- **Repositories:** Elite
- **Origin:** the owner, 2026-12-20, in chat with the coordinating session: *"ko. cân nhắc lại lại chổ đó cho tui, cái này là sepc chung cho tất cả loại bot. bot nào có trigger price mà có thể đặ lệnh giữ cửa được thì đặt, và lấy mẫu cũng pahir chek xem cái lệnh đó còn trên binace, nếu ko thì phải đặt lại."* Translated: "No. Reconsider that for me; this is a spec common to every kind of bot. A bot that has a trigger price and can hold a door order places it, and the sampling must also check that the order is still on Binance, and if not, place it again." It reverses the owner's decline of 2026-10-28 ([BUG-276](../../bug_report/completed/BUG-276_a_waiting_grid_with_a_trigger_price_never_sees_a_wick_that_touched_the_trigger.md)).
- **North star:** [`Docs/SPEC/SPEC-014_run_a_grid_bot.md`](../../../Docs/SPEC/SPEC-014_run_a_grid_bot.md) and [`Docs/MODULES/bots/`](../../../Docs/MODULES/bots/README.md); both change in 049H.
- **Phases:** Charter: written ([`charter/README.md`](charter/README.md)): real money and several candidate solutions · Discover: skipped — the area is drawn in `Docs/MODULES/bots/` and read in `EPIC-044`, `EPIC-046` and `EPIC-039L`; the decision record's §1 holds the facts read at `b87f2b3` · De-risk: ran 2026-12-20 ([`derisk/README.md`](derisk/README.md)): ten rows on the testnets, all with a verdict, none overturns the decision record (its §1a).
- **Tracking:** [`TRACKING.md`](TRACKING.md)
- **Decisions:** [`DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md`](decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) — the owner's three direction points (🟢), the port, the order per venue, the check, the fill, the fallback, the restart and stop paths, options with scores, O1–O6.
- **Teaching:** [`Docs/LEARNING/008`](../../../Docs/LEARNING/008_an_entry_order_the_exchange_holds_and_the_bot_keeps_checking.md).
- **Dependencies:** [`EPIC-046`](../EPIC-046_grid_trigger_price/README.md) (the trigger this extends), [`EPIC-044`](../EPIC-044_grid_waits_for_the_range/README.md) (the wait), `EPIC-039L` (the protective stop pattern reused).

---

## 1. Decisions already made
1. 🟢 The capability is common to every kind with a limit-style trigger (owner, 2026-12-20).
2. 🟢 The held entry still fills below the range's lower edge (owner: "vẫn khớp").
3. 🟢 The order may fill while no host runs (owner: "OK").
4. 🟢 (2026-12-20, the owner's answers): a position held below the range is left alone, only a stop loss acts (D18); the entry order is removed only when completely filled, a better-price fill is fine (D19); a cancel the bot did not ask for is never replaced (D20); the owner creates the testnet keys (D21).
5. 🟢 (2026-12-20, "o5 chọn B, o1b chọn A, o7 chọn C"): scope confirmed for the probe (049B) and the seam (049C) only, the owner is asked again after the probe's verdicts before anything that places an order is built (O5b); when the price returns into the range the bot lays the ladder over its holding, `close` waits for that return (O1b); the held ladder is a later slice (O7).
6. 🟢 O6 ("retry mỗi 30 phút"): a bot that cannot read its order keeps the gate off and retries the status read every 30 minutes, alerting at each unread retry (D23; the reading is 🔵 to confirm). Still open: the Stop reading of D19, and O5b.

## 2. Goals — measurable
| Metric | Today (measured 2026-12-20, `b87f2b3`) | When the epic is done |
| :--- | :-: | :-: |
| A wick that trades through a LONG trigger between two 5 s samples opens the Grid | no: BUG-276 | yes: the resting limit fills at the trigger or better |
| An order the exchange ended (cancelled, expired, rejected) with nothing filled | not applicable | placed again at most 2 times 60 s apart, else the sampled gate with one alert (the gate stays off while the order may still stand: O6) |
| An order missing from the open list that had filled | not applicable | never placed again: the status read says `FILLED` |
| Request weight of the check | 0 | ≤ 7 status reads a minute on a venue at the 5-bot cap (the per-request weight is measured in R3) |
| The live bot `q4ndgx` after the release | waits on the sampled gate | unchanged until the owner Stops and Starts it |
| A bot whose reads stay unread | not applicable | retries the status read every 30 minutes, alerts at each unread retry; the gate stays off while the order may stand (D23) |
| A kind that opts in | none | one declaration on `IBotKind`, the Grid first; a second kind adds one method |
| Replay and live enter on the same step for a held entry | not applicable | the same step (a test) |

## 3. Sub-tasks, ordered by risk
| Id | Task | Repo | Depends on | Risk | Status |
| :--- | :--- | :--- | :--- | :-: | :--- |
| [EPIC-049A](incomplete/EPIC-049A_the_design_of_a_held_entry.md) | The design: decision record, options, owner questions, task contracts | Elite | None | 🟢 | In progress (pull request open) |
| [EPIC-049B](incomplete/EPIC-049B_the_probe_on_the_exchange.md) | The probe: ten rows on the testnets, verdicts recorded | Elite | 049A accepted; O4 answered | 🟡 | In progress (ran 2026-12-20; pull request open) |
| [EPIC-049C](incomplete/EPIC-049C_the_seam_the_record_and_the_verdict.md) | The port, the record, its matrix and the verdict function, proved on the fake exchange | Elite | 049A accepted (O5 = B confirmed it) | 🟡 | Ready (contract revised for review round 1) |
| [EPIC-049D](incomplete/EPIC-049D_a_spot_grid_holds_its_entry.md) | A Spot Grid arms, checks, replaces and cancels its held entry; the sampled gate is the fallback | Elite | 049B (its R2 verdict), 049C; O5b answered | 🔴 | Planned (Draft: Ready when 049C merges and review round 2 has read the revised contract) |
| [EPIC-049E](incomplete/EPIC-049E_the_fill_the_restart_and_the_stop.md) | The fill transition, the ladder over the holding, the partial-fill behaviour of D19, the restart, the Stop and the switch-off | Elite | 049D; O1, O2, O5b answered | 🔴 | Planned (Draft: Ready when 049D merges and review round 2 has read the revised contract) |
| [EPIC-049F](incomplete/EPIC-049F_a_futures_grid_holds_its_entry.md) | The Futures shapes (LONG and SHORT), the stop placed first, the position-mode and margin facts | Elite | 049E | 🔴 | Planned (Draft) |
| [EPIC-049G](incomplete/EPIC-049G_the_replay_enters_where_the_live_bot_enters.md) | The backtest enters a held entry on the live step | Elite | 049C | 🟡 | Planned (Draft) |
| [EPIC-049H](incomplete/EPIC-049H_the_surfaces_and_the_docs.md) | The Bots screen words, alerts, `bot show`, SPEC-014 and `Docs/MODULES/bots/` | Elite | 049E | 🟡 | Planned (Draft) |

## 4. Phase exit criteria
| Phase | Required outcome | Evidence required to close |
| :--- | :--- | :--- |
| 0 — design | The owner has confirmed the probe and the seam (O5 = B, 2026-12-20) and answered O1b, O6 and O7; O5b (after the probe) remains | The answers recorded in the decision record. Not run |
| 1 — the probe | R1–R10 each with a verdict | `derisk/R*.md`, run 2026-12-20 on the testnets: all ten have a verdict, none overturns the record |
| 2 — the Spot slice | A Spot Grid holds, checks and replaces its entry; fill to ladder; the sampled fallback | 049D and 049E's tests, both gate logs, the testnet rows R2, R4–R8 recorded |
| 3 — Futures, replay, surfaces | Futures LONG and SHORT; parity; words and docs | 049F–049H's tests and frames |

## 5. Out of scope
- A conditional (stop) entry, a post-only entry, an entry with an attached protective order and a periodic orphan sweep: variants behind the port, built when a real case asks.
- A NEUTRAL trigger (ADR 046 O1) and Spot SHORT.
- Changing `q4ndgx` or any running bot: the owner's own Stop and Start.
- Any Engine file, dependency, setting or new config key.

## Notes (newest first)
- **2026-12-20** — Probe 049B ran R1–R10 on the Spot and Futures testnets; no order on a mainnet venue. No row of the decision record is overturned; D7's resend, D20's cancel tag, D6's price floor and F9's Spot weight are refined (decision §1a). Waits on the owner: O5b and the two readings (D19 Stop, D23 retry).
- **2026-12-20** — Epic scaffolded with the decision record, the learning page `008` and eight task contracts, all Draft except 049A; the author session's design pull request, with one reviewer session.
