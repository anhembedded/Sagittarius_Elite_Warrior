Status: Current

# Learning — one engineering idea per page, taught from this project

**Reader:** the owner, and anyone who wants to explain a design of this repository in an
interview. **Question:** what problem did a design decision solve here, what else could have
solved it, and how would I defend the choice?

A page teaches; it does not decide. The decision lives in its record and the rule in
`.claude/rules/`; a page links them and never restates them. The format and when a page is
written are `report-rule.md` §3 ("Teaching the Owner").

## Format of a page

Leave out a section that has nothing to say.

1. **The problem** — the real trigger (an incident, a log line, a request) and why it mattered.
2. **Constraints** — what any answer had to respect.
3. **Solutions considered** — one trade-off table.
4. **The choice and why.**
5. **How it is implemented** — a short sketch or diagram, citing code by path and symbol.
6. **Risks and failure modes.**
7. **Limits** — when this stops being enough.
8. **Names to know** — the standard patterns and terms.
9. **Interview questions** — three to five, each with the gist of an answer.
10. **Read more** — one or two sources.

## Pages

| # | Page | Topic | Decision it teaches |
| :-- | :--- | :--- | :--- |
| 001 | [Layered policy and a lifecycle state for halt recovery](001_layered_policy_and_lifecycle_state.md) | State machines, composition over inheritance, retry budgets | ADR 042 (`EPIC-042`), proposed in [PR #546](https://github.com/anhembedded/Sagittarius_Elite_Warrior/pull/546) |
| 002 | [Lazy composition: a command builds only what it needs](002_lazy_composition_a_command_builds_only_what_it_needs.md) | Import cost, lazy loading, dependency closure | [`PRO-014`](../../Tasks/proposal/PRO-014.md), task `BOT-188` |
| 003 | [Authorising a remote command](003_authorising_a_remote_command.md) | Authorisation, idempotency, least privilege, a gated door | [`DECISION_2026-10-21_remote_control_from_discord.md`](../../Tasks/epics/EPIC-036_alerting_module/DECISION_2026-10-21_remote_control_from_discord.md) (`EPIC-036F`) |
| 004 | [Waiting is a state: a bot that has started but may not trade yet](004_waiting_is_a_state_a_bot_that_starts_but_does_not_trade_yet.md) | State machines, state versus flag, level-triggered entry, restart safety | ADR 044 (`EPIC-044`), [`DECISION_2026-10-21_a_grid_waits_for_the_range.md`](../../Tasks/epics/EPIC-044_grid_waits_for_the_range/DECISION_2026-10-21_a_grid_waits_for_the_range.md) |
| 005 | [A trigger price is a limit order on the entry](005_a_trigger_price_is_a_limit_order_on_the_entry.md) | Guard conditions, a latch from the state machine, one rule for live and backtest | ADR 046 (`EPIC-046`), [`DECISION_2026-10-22_a_grid_trigger_price.md`](../../Tasks/epics/EPIC-046_grid_trigger_price/DECISION_2026-10-22_a_grid_trigger_price.md) |
| 006 | [A command lost with the link: ask the host, never send it again](006_a_command_lost_with_the_link_ask_the_host_never_send_again.md) | At-most-once delivery, idempotency, fencing, an honest unknown | [`EPIC-047E`](../../Tasks/epics/EPIC-047_vps_bots_tab/completed/EPIC-047E_the_vps_bots_tab.md), PR 3a |
| 007 | [The VPS link is one restricted command, not a port](007_the_vps_link_is_one_restricted_command_not_a_port.md) | Forced commands, least privilege, stdio transport, version handshake | [`DECISION_2026-10-24_the_remote_link_is_a_bridge_behind_a_forced_command.md`](../../Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-10-24_the_remote_link_is_a_bridge_behind_a_forced_command.md), `EPIC-047G` |
| 008 | [An entry order the exchange holds, and a bot that keeps checking it is still there](008_an_entry_order_the_exchange_holds_and_the_bot_keeps_checking.md) | Limit entry, idempotent placement, record-then-send, reconciliation loop, fail closed | `EPIC-049` (proposed), [`DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md`](../../Tasks/epics/EPIC-049_a_held_entry_for_every_kind/decisions/DECISION_2026-12-20_an_entry_the_exchange_holds_for_every_kind.md) |
| 009 | [A queue between a producer and a consumer, with backpressure and a view of it](009_a_queue_between_a_producer_and_a_consumer_with_backpressure.md) | Producer-consumer queue, backpressure, a token bucket, observable state | [`DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md`](../../Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) (`EPIC-047K`) |
