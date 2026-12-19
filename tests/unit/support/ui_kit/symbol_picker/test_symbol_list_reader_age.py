"""A `SymbolListReader` given `max_age_s` reads a key again once its list is older than that, and keeps showing
the old list until the new one arrives or when the new read fails."""

from __future__ import annotations

import concurrent.futures

from Sagittarius_Elite_Warrior.src.core.contracts.testing.recording_notifier import (
    RecordingNotifier,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.symbol_picker.symbol_list_reader import (
    SymbolListReader,
)
from sagittarius_engine.interfaces.i_thread_manager import IThreadManager

DAY = 24 * 60 * 60.0


class _InlinePool(IThreadManager):
    def submit(self, task, *args, **kwargs):  # type: ignore[no-untyped-def]
        task(*args, **kwargs)
        return concurrent.futures.Future()

    def shutdown(self, wait: bool = True) -> None:
        return None


class _Source:
    def __init__(self) -> None:
        self.now = 0.0
        self.reads = 0
        self.lists = [["BTCUSDT"], ["BTCUSDT", "ETHUSDT"]]
        self.fail = False

    def read(self, key: str) -> list[str]:
        self.reads += 1
        if self.fail:
            raise RuntimeError("down")
        return self.lists[min(self.reads - 1, len(self.lists) - 1)]


def _reader(
    src: _Source, max_age_s: float | None, qapp, notifier=None
) -> SymbolListReader[str]:
    return SymbolListReader(
        src.read,
        _InlinePool(),
        notifier or RecordingNotifier(),
        cause="t.symbols",
        scope="t",
        max_age_s=max_age_s,
        clock=lambda: src.now,
    )


def test_a_list_younger_than_the_bound_is_reused(qapp):
    src = _Source()
    reader = _reader(src, DAY, qapp)
    reader.load("v", "h")
    src.now = DAY - 1
    reader.load("v", "h")
    assert src.reads == 1


def test_a_list_older_than_the_bound_is_read_again(qapp):
    src = _Source()
    reader = _reader(src, DAY, qapp)
    reader.load("v", "h")
    src.now = DAY + 1
    reader.load("v", "h")
    assert src.reads == 2
    assert list(reader.symbols("v")) == ["BTCUSDT", "ETHUSDT"]


def test_a_failed_refresh_keeps_the_old_list(qapp):
    src = _Source()
    notifier = RecordingNotifier()
    reader = _reader(src, DAY, qapp, notifier)
    reader.load("v", "h")
    src.now = DAY + 1
    src.fail = True
    reader.load("v", "h")
    assert list(reader.symbols("v")) == ["BTCUSDT"]
    assert len(notifier.failures) == 1
    src.fail = False
    reader.load("v", "h")
    assert src.reads == 3


def test_without_a_bound_a_list_is_read_once(qapp):
    src = _Source()
    reader = _reader(src, None, qapp)
    reader.load("v", "h")
    src.now = 10 * DAY
    reader.load("v", "h")
    assert src.reads == 1
