"""`BUG-286` — a live candle that skips one or more intervals past the last rendered candle
reloads history once instead of leaving a permanent gap."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from Sagittarius_Elite_Warrior.src.core.vo.market_data import MarketData
from Sagittarius_Elite_Warrior.src.support.charting.live_chart.live_chart_fsm_matrix import (
    LiveChartCommand,
    LiveChartState,
)
from Sagittarius_Elite_Warrior.tests.unit.support.charting.live_chart.live_chart_fixtures import (
    ScriptedCandleFeed,
    build_chart,
)

_BASE = datetime(2026, 12, 20, 13, 0, tzinfo=UTC)


def _minute(offset: int, *, is_closed: bool = True) -> MarketData:
    open_time = _BASE + timedelta(minutes=offset)
    close_time = open_time + timedelta(minutes=1) - timedelta(milliseconds=1)
    price = 1550.0 + offset
    return MarketData(
        symbol="ETHUSDT",
        interval="1m",
        open_time=open_time,
        open_price=price,
        high_price=price + 5.0,
        low_price=price - 5.0,
        close_price=price + 1.0,
        volume=100.0,
        close_time=close_time,
        quote_asset_volume=0.0,
        number_of_trades=0,
        taker_buy_base_asset_volume=0.0,
        taker_buy_quote_asset_volume=0.0,
        is_closed=is_closed,
    )


def test_a_live_candle_that_skips_an_interval_reloads_history_instead_of_leaving_a_gap(
    qapp, caplog: pytest.LogCaptureFixture
) -> None:
    feed = ScriptedCandleFeed()
    feed.stored = (_minute(0),)
    chart, _card = build_chart(feed)
    chart.show_symbol("ETHUSDT")
    chart.run_command(LiveChartCommand.GO_LIVE)
    assert chart.live_state is LiveChartState.LIVE
    history_calls = feed.calls.count("history")

    # Upstream now holds the missing offset 1 and 2 bars.
    feed.stored = (_minute(0), _minute(1), _minute(2), _minute(3, is_closed=False))
    with caplog.at_level("INFO", logger="App.LiveCandleChart"):
        chart.apply_candle(_minute(3, is_closed=False))

    assert feed.calls.count("history") == history_calls + 1
    assert chart.live_state is LiveChartState.LIVE
    assert any("[chart-gap]" in record.message for record in caplog.records)


def test_a_consecutive_live_candle_does_not_reload_history(qapp) -> None:
    feed = ScriptedCandleFeed()
    feed.stored = (_minute(0),)
    chart, _card = build_chart(feed)
    chart.show_symbol("ETHUSDT")
    chart.run_command(LiveChartCommand.GO_LIVE)
    history_calls = feed.calls.count("history")

    chart.apply_candle(_minute(1, is_closed=False))

    assert feed.calls.count("history") == history_calls


def test_a_persistent_gap_reloads_only_once_per_skipped_candle(qapp) -> None:
    feed = ScriptedCandleFeed()
    feed.stored = (_minute(0),)
    chart, _card = build_chart(feed)
    chart.show_symbol("ETHUSDT")
    chart.run_command(LiveChartCommand.GO_LIVE)
    history_calls = feed.calls.count("history")

    chart.apply_candle(_minute(3, is_closed=False))
    assert feed.calls.count("history") == history_calls + 1

    # Second tick for the exact same skipped bar must not trigger a reload storm.
    chart.apply_candle(_minute(3, is_closed=False))
    assert feed.calls.count("history") == history_calls + 1


def test_a_gap_on_a_chart_at_rest_does_not_trigger_reload(qapp) -> None:
    feed = ScriptedCandleFeed()
    feed.stored = (_minute(0),)
    chart, _card = build_chart(feed)
    chart.show_symbol("ETHUSDT")
    history_calls = feed.calls.count("history")

    chart.apply_candle(_minute(3, is_closed=False))

    assert feed.calls.count("history") == history_calls
