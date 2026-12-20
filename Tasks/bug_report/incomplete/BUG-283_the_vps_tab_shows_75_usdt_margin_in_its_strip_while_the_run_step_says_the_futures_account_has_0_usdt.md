# BUG-283 — In the VPS tab the strip says "Futures Mainnet: 75.00 USDT available as margin" while the Run step of the same bot says the account has "0.00 USDT available"

- **Reported:** 2026-12-20 (the owner, a screenshot pasted in chat, on a Futures Mainnet DRAFT `uc6bf3` created from the VPS tab)
- **Severity:** 🟡 P2 — two lines of one screen state two different margins for the same account, so Start stays blocked by a number that is out of date and the owner cannot tell which to trust. Nothing is placed and no money is touched; Start is refused, which is the safe direction. If the stale number ever ran the other way (old high, real low) the same mechanism would let a Start pass its margin rule on a balance that is gone; that direction is not shown by this evidence.
- **Status:** Open
- **Board:** The VPS tab's strip reads the account's margin (75.00 USDT, read 08:13:31 UTC) while the Run step's "worst case needs 91.91 USDT … has 0.00 USDT available" still uses an older 0.00 (the first read, before the account showed 75 USDT); the two come from different host reads and only one was refreshed. Cause not yet established.
- **Context:** Use case [`SPEC-018`](../../../Docs/SPEC/SPEC-018_add_a_bot_to_the_vps.md) → `bots` (`adapters/remote_host/remote_connection.py`, `application/services/venue/futures_rules.py` → `margin_short_for_ladder`, `application/services/venue/futures_facts_reader.py`) → `operations` (the host's published reads: account read and the bot's facts read)
- **Environment:** the owner's Windows desktop, VPS tab, and the real VPS host `nathan-vps` serving `master-warrior` at about `a7496d6f` (EPIC-049 design merged; no runtime change since the 047J merge). Futures Mainnet bot `uc6bf3` (Grid, ETHUSDT, Long, lower 1524, upper 1594, leverage 2×), DRAFT. Never include keys.

## Reproduction
Observed once, from one screenshot; not yet reproduced. Steps as the owner lived them: (1) create the DRAFT from New bot in the VPS tab while the Futures account holds 0 USDT (the strip read `Connected · 0.00 USDT available as margin · key can trade · read 07:51:29`); (2) the Futures account then shows 75 USDT (how it got there is the owner's; not recorded here); (3) fill lower, upper and capital and Save. Expected: the Run step's number matches the strip's, or says it is older. Actual: the strip reads `Connected · 75.00 USDT available as margin · key can trade · read 2026-12-20 08:13:31` and the Run row reads `The ladder's worst case needs 91.91 USDT of initial margin and Futures Mainnet has 0.00 USDT available; lower the capital or the leverage, or add margin`. Frequency: once. Not established: how long the Run row stays at the old number, and whether Retry venue account or the next 60 s tick clears it.

## Symptom
Screenshot, same moment: Bots strip `Save MAIN_NET_ETH: done. Saved as they are. Start is still blocked: 1 thing left: The ladder's worst case needs 91.91 USDT of initial margin and Futures Mainnet has 0.00 USDT available`. The earlier screenshot of the same bot (before funding) showed the strip at `0.00 USDT available as margin · read 07:51:29`. The host's published reads for the same time (`/var/lib/sew/state/host-reads.json`, pasted by the owner): the Futures account read is at `08:13:31`, the bot's planner read at `07:51:00` and its fills read at `07:51:20`, so the bot's own reads are older than the account read by about 22 minutes.

## Root cause
Not yet established. What the code shows at `master-warrior` `a7496d6f`, read not run: the Run rule `futures_rules.py` → `margin_short_for_ladder` compares the ladder's initial margin with `facts.available_margin`, where `facts` is the bot's own Futures facts (`futures_facts_reader.py`), while the strip shows the venue's account read. The host refreshes those two on different cycles (the account on its own cycle of about 120 s, the bot's facts and planner inputs only when asked or on the bot's schedule; a DRAFT has no exposure, so it has no schedule). The working hypothesis is that the Run step still holds the bot's facts from 07:51 (0.00 USDT) and nothing asked for a newer one after the owner funded the account. To confirm: read which published file `remote_connection.py` fills `available_margin` from for the Run step and which for the strip, and the `read_at` of that file; then ask the host to refresh the bot (`M bot refresh-facts uc6bf3`) and see whether the Run row follows.

**Second observation, 2026-12-20 ~15:20 local (screenshot, after `M bot refresh-facts uc6bf3` on the host answered "the host will read ... again").** The strip reads `75.00 USDT available as margin · read 2026-12-20 08:19:31`. The Run row now reads `needs 66.03 USDT … has 0.00 USDT available` (capital 70, leverage 4× since the first screenshot, so the need was recomputed from the edited parameters) while the available margin is still 0.00. The Bots strip line on the left still holds the older Save message (91.91 USDT), a separate stale text. Not known: whether the host had finished the asked read when the screenshot was taken (an asked round took about 2.5 minutes on this host, BUG-282), so this observation does not yet refute the stale-facts hypothesis.

**Code read, `master-warrior` `a7496d6f` (read, not run).** The two lines have different sources: the strip comes from `remote_connection.py` → `_snapshot_for`, which takes `_newer` of the venue's account read and the bot's account (`_venue_account_of`, `_account_of`); the Run margin rule `futures_rules.py` → `margin_short_for_ladder` judges `facts.available_margin` of the bot's own `FuturesLoaded` snapshot (the exchange check, `exchange_check.py`), which carries only the bot's own facts read. So a newer venue account read cannot reach the Run row.

## Fix
Not started.

## Regression test
Not written. It must reach the real wiring: a host holding a newer account read and an older bot facts read, one screen state, and assert the Run row and the strip agree or the Run row names the age of its number.

## Verification
Not run.

## Suggested next steps
1. Establish the cause from the code and from one host check: `M bot refresh-facts uc6bf3` on the host, then look whether the Run row changes; `read_at` fields of `uc6bf3` in `host-reads.json` before and after.
2. Decide with the owner, if confirmed, between making the Run step read the newer of the two margins, or showing the age of the number it used ("0.00 USDT, read 14:51") so the owner can see it is stale; the first changes what a margin rule judges against and needs the owner's word because it is real-money behaviour.
3. Belongs with the host-reads queue work (`BUG-282`, EPIC-047K): the age of each read per bot is what that panel will show.
