# EPIC-047I — A bot is created and edited in the VPS Bots tab, from the facts the host publishes

**Status:** 🔵 Planned — not started; the owner starts it when they choose (decision D3 below)
**Source:** the owner, 2026-12-19, after the tab first connected to a real host: *"tui muốn VSP là serve á, còn UI là client, vậy khi kết nối được rùi thì UI phải làm được mấy việc đó chứ nhỉ?"* ("I want the VPS to be the server and the UI the client, so once connected the UI should be able to do those things, no?"); recorded in [the decision of 2026-12-19](../DECISION_2026-12-19_the_vps_tab_designs_a_bot_from_the_hosts_own_facts.md), D1 and D3.
**Risk:** 🟡 — the tab already sends lifecycle commands to a real-money host; this adds a write path that creates a bot there. A bot is created as DRAFT through the host's own gate and a mainnet start still asks for the venue's name, so no new way to place an order is added. The risk is a regression of the rule that the tab opens no connection to Binance.
**Complexity:** L — not measured. The first step measures it; do not trust this letter until step 1 is written.
**Epic:** [EPIC-047](../README.md)
**Depends on:** [EPIC-047E](../completed/EPIC-047E_the_vps_bots_tab.md) (the tab, the `add` verb) and [EPIC-047H](EPIC-047H_the_host_serves_market_data_and_refreshed_facts_to_the_bridge.md) (the host's market data and exchange facts). Recommended before starting (decision O1, the owner has not decided): the owner has run row 11 of [`headless_runbook.md`](../../../../Docs/OPERATIONS/headless_runbook.md) §14.6 on a real host.

---

## 1. Context and problem
In the VPS Bots tab, `New bot…`, `Save bot` and `Save and start` are greyed out, and `Add to VPS host…` is off with "Add to VPS is done from the Bots tab: this tab already shows the host's bots" ([`SPEC-018`](../../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) §5). The reason is D6 of [the 2026-10-27 record](../DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md): the editor reads a symbol list, filters and candles from the exchange, and the VPS tab opens no connection to Binance. The owner wants the VPS to be the server and the desktop only a client, so the tab should design a bot too.

What exists on the real host (observed 2026-12-19, build `7488f3a5`): its `hello` lists the wire roots `sew.exchange-facts/1`, `sew.venue-choices/1`, `sew.candle-window/1`, `sew.planner-market/1`, `sew.plan-risk-read/1` and `sew.market-data-document/1`. The host's door already has an `add` verb that creates a DRAFT (`IVpsDelivery`, `AddBotToVpsCommand`).

## 2. Acceptance criteria
Evidence is the pull request's head and its runs; "owner step" means not run on a real machine.
- [ ] **Step 1, before any code: a written finding in §3 that the owner reads.** It answers, with `path` → `symbol` at a named commit: (a) where the Bots tab's `New bot` editor and its helpers get the symbol list, filters and precision, candles and account facts from; (b) which of those the host already publishes (name the wire root) and which it does not; (c) what the host must publish additionally and its cost in REST weight against the ceiling of D4 of the 2026-10-27 record; (d) a proposed cut for version one (decision record O2) and an honest size. The owner decides the cut.
- [ ] **In the VPS tab, `New bot…`, `Save bot` and, if the cut includes it, `Save and start` work for the host's bots**, and the bot exists on the host as DRAFT with the host's own Checks; the host's own words are shown. The host's gate judges the entry again after the wire; the app adds no rule.
- [ ] **The editor offers only what the host published.** The symbol picker lists the host's symbols; offline the editor is read-only with the age of the data ("data as of …") and never falls back to Binance.
- [ ] **The VPS tab still opens no connection to Binance.** The static guard (baseline 0, it only falls) and the zero-call test of D7 of the 2026-10-27 record pass, and a new test creates a bot in the VPS tab over a fake host with a recording fake exchange and records zero exchange calls.
- [ ] **A real-money start still goes through the host's own handlers and asks for the venue's name** (charter AC4). Nothing in this task sets a threshold on orders, positions or money.
- [ ] **The Bots tab is unchanged** (AC8), the two tabs still use the same classes (AC7), and `Add to VPS host…` in the Bots tab still works.
- [ ] **The design is updated in step:** the module design under `Docs/MODULES/bots/`, [`SPEC-018`](../../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) (its §5 row and §6 list) and the runbook's §14.6 row 11.
- [ ] **Owner step:** on a real host, design a bot in the VPS tab, see it as DRAFT in the list, start it on a testnet venue. Not run.

## 3. Design
Not written. Step 1 above is the design's first section. Constraints that hold whatever it finds:
- Pattern: a thin client over a server that owns the state. The write path is the host's existing door (`add` or a sibling verb); the desktop adds no rule the host does not also enforce.
- The bridge keeps calling no exchange and loading no key (D2 of the 2026-10-27 record). New data reaches it as files the host writes.
- Prefer reusing the Bots screen's classes behind its doors (EPIC-048) over a second editor; the `IVpsTab` allowlist entry in `architecture-rule.md` §3.1 is the seam.
- Not in this task: the Backtest workbench in the VPS tab (D6's other half; decision O3), editing exchange keys, alert channels or the loss cap remotely (README §5).

## 4. Notes
Created 2026-12-19 as documentation only. No code was written and no model or session is assigned. The coordinator's advice, not the owner's decision: start after the owner has run row 11, so a defect in Add to VPS is found before this task builds on it.
