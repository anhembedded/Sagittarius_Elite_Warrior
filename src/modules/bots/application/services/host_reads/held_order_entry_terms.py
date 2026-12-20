"""`BOT-244` - a symbol's order filters and fee rates, held for a day for the host's refresh.

@details The planner the host reads for the VPS tab asked `IOrderEntryTerms.terms_for` for each symbol every round: the symbol's
filters (cached by the venue) and the account's fee, which is a read of its own (20 weight on Futures, the whole account on Spot).
A fee moves with a tier or a discount, a filter with the exchange's daily info, which the host already reads once a day
(`STATIC_EVERY_S`), so `HeldOrderEntryTerms` holds `terms_for` per symbol for a day, as the static read does.

**Only the host's planner.** The ports that carry it (`HeldTermsPorts`) are built for the refresh alone; Start, Resume and the Bots
tab read the venue's own terms, and `fresh_terms_for`, the read that confirms a symbol's filters, is passed on unheld. A failed
read raises and is not kept; every other read (price, funding, mark, brackets, the symbol's setting) is passed on as it is.
"""

from __future__ import annotations

import threading
from dataclasses import replace
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.application.services.risk.bounded_age_reading import (
    BoundedAgeReading,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_monotonic_clock import (
    IMonotonicClock,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.best_bid_ask import (
    BestBidAsk,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.funding_rate import (
    FundingRate,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.futures_symbol_setting import (
    FuturesSymbolSetting,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_order_entry_terms import (
    IOrderEntryTerms,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.i_venue_trading_ports import (
    IVenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.leverage_brackets import (
    LeverageBrackets,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.mark_price import (
    MarkPrice,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.not_applicable import (
    NotApplicable,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_entry_terms import (
    OrderEntryTerms,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.request_priority import (
    RequestPriority,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.venue_trading_ports import (
    VenueTradingPorts,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)

#: How long a symbol's terms are held: the host's static read runs once a day (`STATIC_EVERY_S`).
HELD_TERMS_MAX_AGE_S = 24 * 3600.0


class HeldOrderEntryTerms(IOrderEntryTerms):
    """@brief `IOrderEntryTerms` whose `terms_for` is held per symbol; every other read is the inner one."""

    def __init__(
        self, inner: IOrderEntryTerms, monotonic: IMonotonicClock, max_age_s: float
    ) -> None:
        self._inner = inner
        self._monotonic = monotonic
        self._max_age_s = max_age_s
        self._lock = threading.Lock()
        self._held: dict[str, BoundedAgeReading[OrderEntryTerms]] = {}

    def terms_for(self, symbol: str) -> OrderEntryTerms:
        with self._lock:
            reading = self._held.get(symbol)
            if reading is None:
                reading = BoundedAgeReading[OrderEntryTerms](
                    lambda: self._inner.terms_for(symbol),
                    self._monotonic,
                    self._max_age_s,
                )
                self._held[symbol] = reading
        return reading.current()

    def fresh_terms_for(self, symbol: str) -> OrderEntryTerms:
        return self._inner.fresh_terms_for(symbol)

    def futures_setting_for(self, symbol: str) -> FuturesSymbolSetting | NotApplicable:
        return self._inner.futures_setting_for(symbol)

    def leverage_brackets_for(self, symbol: str) -> LeverageBrackets | NotApplicable:
        return self._inner.leverage_brackets_for(symbol)

    def mark_price_for(
        self, symbol: str, priority: RequestPriority = RequestPriority.ROUTINE
    ) -> MarkPrice | NotApplicable:
        return self._inner.mark_price_for(symbol, priority)

    def funding_rate_for(self, symbol: str) -> FundingRate | NotApplicable:
        return self._inner.funding_rate_for(symbol)

    def best_bid_ask_for(self, symbol: str) -> BestBidAsk:
        return self._inner.best_bid_ask_for(symbol)

    def order_notional_limit(self) -> Decimal:
        return self._inner.order_notional_limit()


class HeldTermsPorts(IVenueTradingPorts):
    """@brief A venue's ports with its order-entry terms held, for the planner of the host's refresh."""

    def __init__(
        self, inner: IVenueTradingPorts, monotonic: IMonotonicClock, max_age_s: float
    ) -> None:
        self._inner = inner
        self._monotonic = monotonic
        self._max_age_s = max_age_s
        self._lock = threading.Lock()
        self._held: dict[TradingVenue, VenueTradingPorts] = {}

    def enabled(self) -> tuple[TradingVenue, ...]:
        return self._inner.enabled()

    def get(self, venue: TradingVenue) -> VenueTradingPorts:
        with self._lock:
            held = self._held.get(venue)
            if held is None:
                ports = self._inner.get(venue)
                held = replace(
                    ports,
                    order_entry_terms=HeldOrderEntryTerms(
                        ports.order_entry_terms, self._monotonic, self._max_age_s
                    ),
                )
                self._held[venue] = held
            return held

    def primary(self) -> VenueTradingPorts:
        return self._inner.primary()
