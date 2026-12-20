# BUG-283 — In the VPS tab the strip says "Futures Mainnet: 75.00 USDT available as margin" while the Run step of the same bot says the account has "0.00 USDT available"

- **Reported:** 2026-12-20 (the owner, a screenshot pasted in chat, on a Futures Mainnet DRAFT `uc6bf3` created from the VPS tab)
- **Severity:** 🟡 P2 — two lines of one screen state two different margins for the same account, so Start stays blocked by a number that is out of date and the owner cannot tell which to trust. Nothing is placed and no money is touched; Start is refused, which is the safe direction. If the stale number ever ran the other way (old high, real low) the same mechanism would let a Start pass its margin rule on a balance that is gone; that direction is not shown by this evidence.
- **Status:** Fixed (2026-12-20)
- **Board:** The VPS tab's strip shows `_newer` of the venue account read and the bot account, while the Run step's `margin_short_for_ladder` judges only the bot's own `FuturesLoaded` snapshot. Per owner decision (Option A, display only, no change to real-money margin logic), the Run margin refusal now shows `(read YYYY-MM-DD HH:MM:SS UTC)` from `facts.read_at`.
- **Context:** Use case [`SPEC-018`](../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) → `bots` (`adapters/remote_host/remote_connection.py`, `application/services/venue/futures_rules.py` → `margin_short_for_ladder`, `application/services/venue/futures_facts_reader.py`) → `operations` (the host's published reads: account read and the bot's facts read)
- **Environment:** the owner's Windows desktop, VPS tab, and the real VPS host `nathan-vps` serving `master-warrior` at about `a7496d6f` (EPIC-049 design merged; no runtime change since the 047J merge). Futures Mainnet bot `uc6bf3` (Grid, ETHUSDT, Long, lower 1524, upper 1594, leverage 2×), DRAFT. Never include keys.

## Reproduction
Observed once, from one screenshot; not yet reproduced. Steps as the owner lived them: (1) create the DRAFT from New bot in the VPS tab while the Futures account holds 0 USDT (the strip read `Connected · 0.00 USDT available as margin · key can trade · read 07:51:29`); (2) the Futures account then shows 75 USDT (how it got there is the owner's; not recorded here); (3) fill lower, upper and capital and Save. Expected: the Run step's number matches the strip's, or says it is older. Actual: the strip reads `Connected · 75.00 USDT available as margin · key can trade · read 2026-12-20 08:13:31` and the Run row reads `The ladder's worst case needs 91.91 USDT of initial margin and Futures Mainnet has 0.00 USDT available; lower the capital or the leverage, or add margin`. Frequency: once. Not established: how long the Run row stays at the old number, and whether Retry venue account or the next 60 s tick clears it.

## Symptom
Screenshot, same moment: Bots strip `Save MAIN_NET_ETH: done. Saved as they are. Start is still blocked: 1 thing left: The ladder's worst case needs 91.91 USDT of initial margin and Futures Mainnet has 0.00 USDT available`. The earlier screenshot of the same bot (before funding) showed the strip at `0.00 USDT available as margin · read 07:51:29`. The host's published reads for the same time (`/var/lib/sew/state/host-reads.json`, pasted by the owner): the Futures account read is at `08:13:31`, the bot's planner read at `07:51:00` and its fills read at `07:51:20`, so the bot's own reads are older than the account read by about 22 minutes.

## Root cause
Confirmed by reading the code at `master-warrior` `a7496d6f` (see below): the Run rule `futures_rules.py` → `margin_short_for_ladder` compares the ladder's initial margin with `facts.available_margin`, where `facts` is the bot's own Futures facts (`futures_facts_reader.py`), while the strip shows the venue's account read. The host refreshes those two on different cycles (the account on its own cycle of about 120 s, the bot's facts and planner inputs only when asked or on the bot's schedule; a DRAFT has no exposure, so it has no schedule).

**Second observation, 2026-12-20 ~15:20 local (screenshot, after `M bot refresh-facts uc6bf3` on the host answered "the host will read ... again").** The strip reads `75.00 USDT available as margin · read 2026-12-20 08:19:31`. The Run row now reads `needs 66.03 USDT … has 0.00 USDT available` (capital 70, leverage 4× since the first screenshot, so the need was recomputed from the edited parameters) while the available margin is still 0.00. The Bots strip line on the left still holds the older Save message (91.91 USDT), a separate stale text. Not known: whether the host had finished the asked read when the screenshot was taken (an asked round took about 2.5 minutes on this host, BUG-282), so this observation does not yet refute the stale-facts hypothesis.

**Code read, `master-warrior` `a7496d6f` (read, not run).** The two lines have different sources: the strip comes from `remote_connection.py` → `_snapshot_for`, which takes `_newer` of the venue's account read and the bot's account (`_venue_account_of`, `_account_of`); the Run margin rule `futures_rules.py` → `margin_short_for_ladder` judges `facts.available_margin` of the bot's own `FuturesLoaded` snapshot (the exchange check, `exchange_check.py`), which carries only the bot's own facts read. So a newer venue account read cannot reach the Run row.

## Fix
Fixed per owner decision (Option A — display only; real-money margin rule unchanged): `src/modules/bots/application/services/venue/futures_rules.py` (`margin_short_for_ladder`) now includes `(read YYYY-MM-DD HH:MM:SS UTC)` from `facts.read_at.astimezone(UTC)` in the `RUN_MARGIN_SHORT` reason so the age of the judged balance is visible beside the strip's timestamp.

## Regression test
`tests/unit/modules/bots/application/services/test_futures_rules.py::test_margin_short_names_when_its_balance_was_read` — confirmed **red** before the fix and **green** after.

## Verification
- Regression test: red before fix (`1 failed, 15 passed`), green after fix (`25 passed` across `test_futures_rules.py` and `test_futures_readiness_path.py`).
- `ruff format --check` and `ruff check`: passed.

## Suggested next steps
None for BUG-283 Option A (fixed on `fix/bug-283-run-step-margin-age`). Deeper per-read visibility belongs with the host-reads queue work (`EPIC-047L` / `EPIC-047M`).
