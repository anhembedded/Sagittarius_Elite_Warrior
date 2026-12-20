# EPIC-049 — Tracking

- **Epic:** [README](README.md)
- **Status:** 🔵 Planned — 049A in review
- **Target Completion:** 2027-02-26
- **Renders:** GitHub Markdown, VS Code Mermaid preview, or mermaid.live.

---

## 1. Schedule (Gantt)

```mermaid
gantt
    title EPIC-049 - a held entry for every kind
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m
    todayMarker stroke-width:2px,stroke:#d33,opacity:0.6

    section Phase 0 - design
    049A design and decision record       :active,  a1, 2026-12-20, 1d
    Owner confirms probe and seam (O5 = B) and answers O1b, O7 :crit,    g0, after a1, 3d
    Phase 0 exit check                    :milestone, m0, after g0, 0d

    section Phase 1 - the probe
    049B probe on the exchange            :done,    b1, 2026-12-20, 1d
    Phase 1 exit check                    :milestone, m1, after b1, 0d

    section Phase 2 - the Spot slice
    049C seam, record, verdict            :         c1, after g0, 5d
    049D Spot arms and checks             :         d1, after b1, 7d
    049E fill, restart, stop              :         e1, after d1, 7d
    Phase 2 exit check                    :milestone, m2, after e1, 0d

    section Phase 3 - Futures, replay, surfaces
    049F Futures                          :         f1, after m2, 6d
    049G backtest parity                  :         g1, after c1, 4d
    049H surfaces and docs                :         h1, after e1, 5d
    Phase 3 exit check                    :milestone, m3, after f1, 0d
```

---

## 2. Sub-tasks & PR Matrix

| Id | Sub-task | Branch / PR | Risk | Status | Target / Merged |
| :--- | :--- | :--- | :-: | :--- | :--- |
| EPIC-049A | [the design](incomplete/EPIC-049A_the_design_of_a_held_entry.md) | `claude/design-exchange-held-entry` | 🟢 | 🟡 Active | 2026-12-20 |
| EPIC-049B | [the probe](incomplete/EPIC-049B_the_probe_on_the_exchange.md) | `claude/epic-049b-probe` | 🟡 | 🟡 Active (ran; PR open) | 2026-12-20 |
| EPIC-049C | [seam, record, verdict](incomplete/EPIC-049C_the_seam_the_record_and_the_verdict.md) | — | 🟡 | 🔵 Planned | — |
| EPIC-049D | [Spot arms and checks](incomplete/EPIC-049D_a_spot_grid_holds_its_entry.md) | — | 🔴 | 🔵 Planned | — |
| EPIC-049E | [fill, restart, stop](incomplete/EPIC-049E_the_fill_the_restart_and_the_stop.md) | — | 🔴 | 🔵 Planned | — |
| EPIC-049F | [Futures](incomplete/EPIC-049F_a_futures_grid_holds_its_entry.md) | — | 🔴 | 🔵 Planned | — |
| EPIC-049G | [backtest parity](incomplete/EPIC-049G_the_replay_enters_where_the_live_bot_enters.md) | — | 🟡 | 🔵 Planned | — |
| EPIC-049H | [surfaces and docs](incomplete/EPIC-049H_the_surfaces_and_the_docs.md) | — | 🟡 | 🔵 Planned | — |

---

## 3. Milestone & Status Log

| Date | Item | Event & Outcome |
| :--- | :--- | :--- |
| 2026-12-20 | 049A | Epic scaffolded; decision record, learning page 008 and task contracts written; pull request open for review. |
| 2026-12-20 | 049B | Ten probe rows ran on the testnets; verdicts in `derisk/`; the decision record gained §1a, no row overturned. |

---

## 4. Blockers & Dependencies

| Blocker / Dependency | Impacted Tasks | Resolution / Owner | Status |
| :--- | :--- | :--- | :--- |
| Owner confirms the Spot slice that places orders (O5b, asked after the probe's verdicts) | 049D–049H | Owner | 🟡 Open |
| O5b after the probe (O1b, O5 = B, O6, O7 answered 2026-12-20): may the Spot slice that places orders be built | 049D; 049D–049H | Owner | 🟡 Open |
| Testnet keys (O4 answered 2026-12-20) | 049B and every slice that proves a fill | The owner enrolled them in `.env`; the probe used them | ✅ Closed |
