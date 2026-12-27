"""`BUG-288` — `LiveChartCoordinator._run` handles `CandlesUnavailableError` from `load_history`
as a typed refusal (matching `_sync` and `_run_older`): INFO log without traceback, verbatim
reason to `load_failed` (at rest) or `stream_failed` (going live), and no overwrite of `_sync`'s
notice on the fallback read."""

from __future__ import annotations

from unittest.mock import MagicMock

from Sagittarius_Elite_Warrior.src.support.charting.contracts.i_candle_feed import (
    CandleStreamStart,
    CandlesUnavailableError,
    ICandleFeed,
)
from Sagittarius_Elite_Warrior.src.support.charting.live_chart.live_chart_coordinator import (
    LiveChartCoordinator,
)
from Sagittarius_Elite_Warrior.tests.unit.support.charting.live_chart.live_chart_fixtures import (
    silent_callbacks,
)

_OWNER = "bot.uc6bf3"
_OFFLINE_WORDS = (
    "Not connected to the host: the chart keeps the candles it has until the link is "
    "back."
)


class _FakeToken:
    def is_cancelled(self) -> bool:
        return False


class _UnavailableReadFeed(ICandleFeed):
    def __init__(self, *, sync_error: Exception | None = None) -> None:
        self._sync_error = sync_error

    def sync(self, symbol, interval, cancelled, *, newest=None) -> None:
        if self._sync_error is not None:
            raise self._sync_error

    def load_history(self, symbol, interval, limit):
        raise CandlesUnavailableError(_OFFLINE_WORDS)

    def load_older(self, request, cancelled):
        return ()

    def start_stream(self, owner_id, symbol, interval) -> CandleStreamStart:
        return CandleStreamStart(True, "")

    def stop_stream(self, owner_id) -> None:
        return None


def test_unavailable_history_at_rest_reports_reason_without_warning_traceback(
    caplog,
) -> None:
    callbacks = silent_callbacks()
    coordinator = LiveChartCoordinator(
        MagicMock(), _UnavailableReadFeed(), callbacks, _OWNER
    )

    with caplog.at_level("INFO", logger="App.LiveChartCoordinator"):
        coordinator._run("ETHUSDT", "1h", _FakeToken(), False)

    _token, headline, detail = callbacks.load_failed.call_args.args
    assert headline == _OFFLINE_WORDS
    assert _OFFLINE_WORDS in detail
    callbacks.stream_failed.assert_not_called()
    callbacks.load_finished.assert_called_once()
    assert not [r for r in caplog.records if r.levelname == "WARNING"]
    assert any(
        "ETHUSDT at 1h is not served:" in r.getMessage() and r.levelname == "INFO"
        for r in caplog.records
    )


def test_unavailable_history_while_going_live_reports_reason_via_stream_failed(
    caplog,
) -> None:
    callbacks = silent_callbacks()
    coordinator = LiveChartCoordinator(
        MagicMock(), _UnavailableReadFeed(), callbacks, _OWNER
    )

    with caplog.at_level("INFO", logger="App.LiveChartCoordinator"):
        coordinator._run("ETHUSDT", "1h", _FakeToken(), True)

    _token, headline, detail = callbacks.stream_failed.call_args.args
    assert headline == _OFFLINE_WORDS
    assert _OFFLINE_WORDS in detail
    callbacks.load_failed.assert_not_called()
    callbacks.load_finished.assert_called_once()
    assert not [r for r in caplog.records if r.levelname == "WARNING"]
    assert any(
        "ETHUSDT at 1h is not served:" in r.getMessage() and r.levelname == "INFO"
        for r in caplog.records
    )


def test_unavailable_history_after_failed_sync_keeps_sync_notice(caplog) -> None:
    callbacks = silent_callbacks()
    coordinator = LiveChartCoordinator(
        MagicMock(),
        _UnavailableReadFeed(sync_error=RuntimeError("sync failed")),
        callbacks,
        _OWNER,
    )

    with caplog.at_level("INFO", logger="App.LiveChartCoordinator"):
        coordinator._run("ETHUSDT", "1h", _FakeToken(), True)

    assert callbacks.stream_failed.call_count == 1
    _token, headline, _detail = callbacks.stream_failed.call_args.args
    assert "Could not sync ETHUSDT at 1h" in headline
    callbacks.history_ready.assert_not_called()
    callbacks.load_finished.assert_called_once()
    assert not [
        r
        for r in caplog.records
        if r.levelname == "WARNING" and "load of ETHUSDT failed" in r.getMessage()
    ]
