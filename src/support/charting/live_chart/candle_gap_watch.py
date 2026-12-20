"""`BUG-286` — detects when an incoming live candle skips one or more intervals past the last
drawn candle, so `LiveCandleChart` can reload history once instead of leaving a permanent gap."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

from Sagittarius_Elite_Warrior.src.core.vo.market_data import MarketData
from Sagittarius_Elite_Warrior.src.core.vo.timeframe import TimeFrame


class CandleGapWatch:
    """Tracks the latest rendered candle's `open_time` and asks for at most one reload per
    skipped bar when live candles jump ahead."""

    def __init__(self) -> None:
        self._last_open_time: datetime | None = None
        self._reloaded_for: datetime | None = None

    def reset(self, *, clear_guard: bool = False) -> None:
        self._last_open_time = None
        if clear_guard:
            self._reloaded_for = None

    def note_history(self, klines: Sequence[MarketData]) -> None:
        self._last_open_time = klines[-1].open_time if klines else None

    def note_drawn(self, candle: MarketData) -> None:
        if self._last_open_time is None or candle.open_time > self._last_open_time:
            self._last_open_time = candle.open_time

    def should_reload(self, candle: MarketData, interval: str) -> datetime | None:
        """Returns the last drawn `open_time` when a reload should run, else `None`."""
        last = self._last_open_time
        if last is None:
            return None
        step = timedelta(seconds=TimeFrame(interval).to_seconds())
        if candle.open_time - last <= step:
            return None
        if self._reloaded_for == candle.open_time:
            return None
        self._reloaded_for = candle.open_time
        return last
