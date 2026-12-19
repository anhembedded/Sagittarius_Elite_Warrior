"""`EPIC-047J` — one rule decides which listed symbols a bot can trade, for every list of symbols.

The Bots tab's picker and the host's published list (`venue-symbols.json`) both apply it, so a symbol one offers
the other offers (decision record 2026-12-19, D3). The entries are written the way Binance's `exchangeInfo` sends
them: Spot has no `contractType`, a Futures catalogue lists dated delivery contracts beside the perpetuals."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.tradeable_listing import (
    is_tradeable_listing,
    tradeable_symbols,
)

_CATALOGUE: list[object] = [
    {"symbol": "ETHUSDT", "status": "TRADING", "contractType": "PERPETUAL"},
    {"symbol": "BTCUSDT", "status": "TRADING", "contractType": "PERPETUAL"},
    {
        "symbol": "BTCUSDT_251226",
        "status": "TRADING",
        "contractType": "CURRENT_QUARTER",
    },
    {"symbol": "XRPUSDT", "status": "BREAK", "contractType": "PERPETUAL"},
    {"symbol": "ADAUSDT", "status": "TRADING"},
    {"symbol": "dogeusdt", "status": "trading"},
    {"symbol": "BTCUSDT", "status": "TRADING", "contractType": "PERPETUAL"},
    {"symbol": "", "status": "TRADING"},
    {"status": "TRADING"},
    "not an entry",
    None,
]


def test_a_trading_perpetual_or_a_spot_entry_is_tradeable() -> None:
    assert is_tradeable_listing(
        {"symbol": "BTCUSDT", "status": "TRADING", "contractType": "PERPETUAL"}
    )
    assert is_tradeable_listing({"symbol": "BTCUSDT", "status": "TRADING"})


def test_a_paused_symbol_and_a_delivery_contract_are_not() -> None:
    assert not is_tradeable_listing({"symbol": "XRPUSDT", "status": "BREAK"})
    assert not is_tradeable_listing(
        {"symbol": "X", "status": "TRADING", "contractType": "NEXT_QUARTER"}
    )
    assert not is_tradeable_listing({"symbol": "X"})


def test_the_list_is_upper_cased_deduplicated_and_sorted_and_skips_what_is_not_an_entry() -> (
    None
):
    assert tradeable_symbols(_CATALOGUE) == (
        "ADAUSDT",
        "BTCUSDT",
        "DOGEUSDT",
        "ETHUSDT",
    )
