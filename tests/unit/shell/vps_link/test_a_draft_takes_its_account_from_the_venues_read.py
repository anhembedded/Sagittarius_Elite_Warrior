"""`BOT-241` - the Connect line of a draft shows the account the host read for the venue, not a bot's own facts.

The business promise (decision record 2026-12-19, D1, D2): a bot at rest is never scheduled, so its own facts are as old as
the last read somebody asked for; the account is the venue's, read once for every venue with a bot. Over the real bridge
session and the real dispatcher, as the VPS tab asks: a draft with no facts of its own is Connected with the venue's
balance and the moment the host read it, and an older host that wrote no account read still answers as before."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection import (
    GetVenueConnectionQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.exchange_reads import (
    AccountRead,
    BotPlannerRead,
    SymbolRulesRead,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_not_read import (
    HostNotRead,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.venue_account_snapshot import (
    VenueAccountSnapshot,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.dispatcher_world import (
    ETH,
    a_host_that_has_not_read_the_draft,
    ask,
    build_dispatcher,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import (
    VpsHost,
    VpsTabWorld,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_bots import (
    full_planner_market,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_operations import (
    full_host_reads,
)

ACCOUNT_AT = datetime(2026, 12, 19, 19, 13, 28, tzinfo=UTC)
BALANCE = Decimal("140.33")


def _host(*, with_account: bool) -> VpsHost:
    """A host with no facts of the draft, whose reads hold the draft's planner and rules (as an asked read leaves them)."""
    host = a_host_that_has_not_read_the_draft()
    reads = full_host_reads()
    rules = next(r for r in reads.reads.symbol_rules if r.venue is ETH.venue).rules
    accounts = (
        (AccountRead(ETH.venue, ACCOUNT_AT, "USDT", BALANCE, True),)
        if with_account
        else ()
    )
    held = replace(
        reads.reads,
        planner=(BotPlannerRead(ETH.bot_id, ACCOUNT_AT, full_planner_market()),),
        symbol_rules=(
            SymbolRulesRead(
                ETH.venue, ETH.symbol, ACCOUNT_AT, replace(rules, symbol=ETH.symbol)
            ),
        ),
        accounts=accounts,
    )
    host.reads.host_wrote(replace(reads, reads=held), 8)
    return host


def _connect(host: VpsHost) -> object:
    world = VpsTabWorld(host).start()
    try:
        dispatcher, _ = build_dispatcher(world)
        return ask(dispatcher, GetVenueConnectionQuery(ETH.venue, ETH.symbol))
    finally:
        world.stop()


def test_a_draft_with_no_facts_of_its_own_is_connected_with_the_venues_balance() -> (
    None
):
    answer = _connect(_host(with_account=True))

    assert isinstance(answer, VenueAccountSnapshot)
    assert answer.available == BALANCE
    assert answer.read_at == ACCOUNT_AT
    assert answer.can_trade is True


def test_a_host_that_wrote_no_account_read_still_says_the_draft_is_not_read() -> None:
    answer = _connect(_host(with_account=False))

    assert isinstance(answer, HostNotRead)


def test_the_answer_never_comes_from_another_venues_account() -> None:
    host = _host(with_account=False)
    reads = host.reads.look_now.document.value  # type: ignore[union-attr]
    futures = AccountRead(
        TradingVenue.FUTURES_TESTNET, ACCOUNT_AT, "USDT", Decimal(1), True
    )
    host.reads.host_wrote(
        replace(reads, reads=replace(reads.reads, accounts=(futures,))), 9
    )

    answer = _connect(host)

    assert isinstance(answer, HostNotRead), "a Futures account is not the Spot draft's"
