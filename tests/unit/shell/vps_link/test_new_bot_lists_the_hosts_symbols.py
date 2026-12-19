"""`EPIC-047J` - New bot in the VPS tab lists the symbols the host published, and only those.

The tab opens no connection to Binance, so the picker's list is the host's `venue-symbols` file, carried by the real bridge
and read by the real `LinkHostWorld`. What is promised: the list of the venue asked for comes with the moment the host
read it; a file the host never wrote, one from a host that went quiet, a venue the host has not read and a link that
is down are each a failure in words, never an empty list and never a read of the exchange."""

from __future__ import annotations

import pytest
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.remote_host.remote_symbol_catalog import (
    NOT_CONNECTED_WORDS,
    NOT_LIVE_WORDS,
    NOT_PUBLISHED_WORDS,
    RemoteSymbolCatalog,
    VenueSymbolsNotPublishedError,
)
from Sagittarius_Elite_Warrior.src.modules.operations.composition.wire_roots import (
    VENUE_SYMBOLS_DOCUMENT_ROOT,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.src.support.wire.contracts.bridge_values import (
    FactsLook,
    FactsState,
    Wired,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import (
    VpsHost,
    VpsTabWorld,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_operations import (
    full_venue_symbols,
)


def _world(look: FactsLook | None = None, *, hold_after_cut: bool = False):
    host = VpsHost()
    if look is not None:
        host.symbols.look_now = look
    return VpsTabWorld(host, hold_after_cut=hold_after_cut).start()


def test_the_list_of_the_venue_asked_for_comes_with_the_moment_the_host_read_it(
    tab: VpsTabWorld,
) -> None:
    listed = RemoteSymbolCatalog(tab.world).list_symbols(TradingVenue.FUTURES_TESTNET)

    assert listed.symbols == ("BTCUSDT", "ETHUSDT")
    assert listed.read_at is not None
    assert RemoteSymbolCatalog(tab.world).list_symbols(
        TradingVenue.SPOT_TESTNET
    ).symbols == ("BNBUSDT",)


def test_a_venue_the_host_has_not_read_is_said_not_listed_empty(
    tab: VpsTabWorld,
) -> None:
    with pytest.raises(VenueSymbolsNotPublishedError, match="futures_mainnet"):
        RemoteSymbolCatalog(tab.world).list_symbols(TradingVenue.FUTURES_MAINNET)


def test_a_file_the_host_never_wrote_is_said_not_published() -> None:
    tab = _world(FactsLook(FactsState.MISSING))
    try:
        with pytest.raises(VenueSymbolsNotPublishedError, match=NOT_PUBLISHED_WORDS):
            RemoteSymbolCatalog(tab.world).list_symbols(TradingVenue.FUTURES_TESTNET)
    finally:
        tab.stop()


def test_the_last_list_of_a_host_that_went_quiet_is_not_offered_as_current() -> None:
    stale = FactsLook(
        FactsState.STALE,
        7,
        600.0,
        Wired(VENUE_SYMBOLS_DOCUMENT_ROOT, full_venue_symbols()),
    )
    tab = _world(stale)
    try:
        with pytest.raises(VenueSymbolsNotPublishedError, match=NOT_LIVE_WORDS):
            RemoteSymbolCatalog(tab.world).list_symbols(TradingVenue.FUTURES_TESTNET)
    finally:
        tab.stop()


def test_a_link_that_is_down_offers_nothing() -> None:
    tab = _world(hold_after_cut=True)
    try:
        tab.cut()
        tab.wait_down()

        with pytest.raises(VenueSymbolsNotPublishedError, match=NOT_CONNECTED_WORDS):
            RemoteSymbolCatalog(tab.world).list_symbols(TradingVenue.FUTURES_TESTNET)
    finally:
        tab.stop()
