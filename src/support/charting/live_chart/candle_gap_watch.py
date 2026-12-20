"""`BUG-286` — detects when an incoming live candle skips one or more intervals past the last
drawn candle, so `LiveCandleChart` can reload history once instead of leaving a permanent gap."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import datetime, timedelta

from Sagittarius_Elite_Warrior.src.core.vo.market_data import MarketData
from Sagittarius_Elite_Warrior.src.core.vo.timeframe import TimeFrame

logger = logging.getLogger("App.LiveCandleChart")
_DECEMBER = 12


def _next_bar_open(last: datetime, timeframe: TimeFrame) -> datetime:
    """Returns the expected `open_time` of the bar immediately following `last`."""
    if timeframe is TimeFrame.ONE_MONTH:
        year, month = (
            (last.year + 1, 1)
            if last.month == _DECEMBER
            else (last.year, last.month + 1)
        )
        return last.replace(year=year, month=month, day=1)
    return last + timedelta(seconds=timeframe.to_seconds())


class CandleGapWatch:
    """Tracks the latest rendered candle's `open_time` and asks for at most one reload per
    skipped bar when live candles jump ahead."""

    def __init__(self) -> None:
        self._last_open_time: datetime | None = None
        self._reloaded_for: datetime | None = None

    def reset(self) -> None:
        self._last_open_time = None
        self._reloaded_for = None

    def note_history(self, klines: Sequence[MarketData]) -> None:
        self._last_open_time = klines[-1].open_time if klines else None

    def note_drawn(self, candle: MarketData) -> None:
        if self._last_open_time is None or candle.open_time > self._last_open_time:
            self._last_open_time = candle.open_time

    def needs_reload(self, candle: MarketData, symbol: str, interval: str) -> bool:
        """Returns `True` (and logs `[chart-gap]`) when a gap reload should run."""
        last = self._last_open_time
        if last is None:
            return False
        if candle.open_time <= _next_bar_open(last, TimeFrame(interval)):
            return False
        if self._reloaded_for == candle.open_time:
            return False
        self._reloaded_for = candle.open_time
        logger.info(
            "[live-chart] %s %s gap detected (%s -> %s); reloading history [chart-gap]",
            symbol,
            interval,
            last.isoformat(),
            candle.open_time.isoformat(),
        )
        return True
