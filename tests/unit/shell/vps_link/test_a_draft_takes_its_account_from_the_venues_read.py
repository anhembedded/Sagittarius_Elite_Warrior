"""`BOT-241` - the Connect line of a draft shows the account the host read for the venue, not a bot's own facts.

The business promise (decision record 2026-12-19, D1, D2): a bot at rest is never scheduled, so its own facts are as old as
the last read somebody asked for; the account is the venue's, read once for every venue with a bot. Over the real bridge
session and the real dispatcher, as the VPS tab asks: a draft with no facts of its own is Connected with the venue's
balance and the moment the host read it; a venue the host has not read yet still answers as before; and the newer of the venue's
account and a bot's own facts is the one shown. (Host and desktop run one revision: the wire codec refuses a document with a
field missing or extra, so there is no older host to answer for.)"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection import (
    GetVenueConnectionQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.exchange_facts import (
    ExchangeLoaded,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.exchange_reads import (
    AccountRead,
    BotPlannerRead,
    SymbolRulesRead,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_held_facts import (
    BotExchangeRead,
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
    full_exchange_facts,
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


def test_a_venue_the_host_has_not_read_yet_still_says_the_draft_is_not_read() -> None:
    answer = _connect(_host(with_account=False))

    assert isinstance(answer, HostNotRead)


def test_a_bots_own_newer_facts_win_over_an_older_venue_read() -> None:
    host = _host(with_account=True)
    document = host.facts.look_now.document.value  # type: ignore[union-attr]
    later = ACCOUNT_AT + timedelta(minutes=5)
    own = BotExchangeRead(
        ETH.bot_id,
        ExchangeLoaded(
            replace(full_exchange_facts(), read_at=later, quote_free=Decimal(99))
        ),
    )
    host.facts.look_now = replace(
        host.facts.look_now,
        document=replace(
            host.facts.look_now.document,  # type: ignore[arg-type]
            value=replace(
                document, facts=replace(document.facts, exchange_reads=(own,))
            ),
        ),
    )

    answer = _connect(host)

    assert isinstance(answer, VenueAccountSnapshot)
    assert (answer.read_at, answer.available) == (later, Decimal(99))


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
