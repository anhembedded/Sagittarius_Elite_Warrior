"""`EPIC-047J` — which entries of an exchange's symbol catalogue can be traded: one rule for every list of symbols.

@details The Bots tab's picker lists what the desktop's own `exchangeInfo` read calls tradeable
(`PythonBinanceClient.get_available_symbols`); the host publishes the same list for the VPS tab's picker
(`IMarketMetadataProvider.listed_symbols`). Two lists built by two copies of this rule would drift, and
a symbol one tab offers and the other does not is a defect nobody sees until a person compares them
(`CONSTITUTION.md` P3). The rule is written once, here, and both callers apply it to the raw entries.

@par The rule
An entry is tradeable when its `status` is `TRADING` and its `contractType`, when it has one, is
`PERPETUAL`: a Futures catalogue also lists dated delivery contracts (`BTCUSDT_251226`), a different
instrument that no bot trades; a Spot entry carries no contract type and so passes on its status alone.

@par Extension cases
  · another market with its own entry shape - one more key read in `is_tradeable_listing`, one test.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

_SYMBOL_KEY = "symbol"
_STATUS_KEY = "status"
_CONTRACT_TYPE_KEY = "contractType"
TRADING_STATUS = "TRADING"
PERPETUAL_CONTRACT = "PERPETUAL"


def is_tradeable_listing(entry: Mapping[str, object]) -> bool:
    """Whether `entry` (one symbol of an `exchangeInfo` answer) is a symbol a bot can trade."""
    if str(entry.get(_STATUS_KEY, "")).upper() != TRADING_STATUS:
        return False
    return entry.get(_CONTRACT_TYPE_KEY, PERPETUAL_CONTRACT) == PERPETUAL_CONTRACT


def tradeable_symbols(entries: Iterable[object]) -> tuple[str, ...]:
    """The tradeable symbols of `entries`, upper-cased, de-duplicated and sorted.

    An item that is not an entry (not a mapping) or names no symbol is skipped, as the catalogue
    of a venue is read as the exchange sent it and a stray item is not a reason to lose the list."""
    found = {
        str(entry.get(_SYMBOL_KEY, "")).upper()
        for entry in entries
        if isinstance(entry, Mapping) and is_tradeable_listing(entry)
    }
    found.discard("")
    return tuple(sorted(found))
