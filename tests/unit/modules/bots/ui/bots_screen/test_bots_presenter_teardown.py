"""`BUG-280` — a read answering after `BotsPresenter.shutdown()` (or after `BotsView` is
destroyed) must not call `DetailEffects.refresh()` or sibling subscribers against a deleted
`BotsViewModel`."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.list_bots import (
    BotList,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.fenced_reads import (
    ReadKind,
)
from Sagittarius_Elite_Warrior.tests.unit.modules.bots.ui.bots_screen.bots_screen_fixtures import (
    open_screen,
)


def test_a_read_answering_after_shutdown_does_not_refresh_a_deleted_model(
    tmp_path: Path, qtbot
) -> None:
    screen = open_screen(tmp_path, qtbot)
    presenter = screen.presenter
    reads = presenter._reads
    model = screen.view.model
    presenter.shutdown()
    with qtbot.waitSignal(model.destroyed):
        model.deleteLater()

    reads.answered.emit(ReadKind.LIST, "", BotList(bots=(), refused=()))
    reads.answered.emit(ReadKind.VENUES, "", ())
    reads.failed.emit(ReadKind.FILLS, "bot", "boom")
    qtbot.wait(0)


def test_refresh_detail_after_shutdown_does_not_touch_deleted_model(
    tmp_path: Path, qtbot
) -> None:
    screen = open_screen(tmp_path, qtbot)
    presenter = screen.presenter
    model = screen.view.model
    presenter.shutdown()
    with qtbot.waitSignal(model.destroyed):
        model.deleteLater()

    presenter._refresh_detail()
    qtbot.wait(0)


def test_destroying_view_shuts_down_presenter_and_disconnects_reads(
    tmp_path: Path, qtbot
) -> None:
    screen = open_screen(tmp_path, SimpleNamespace(addWidget=lambda _w: None))
    presenter = screen.presenter
    reads = presenter._reads
    view = screen.view
    with qtbot.waitSignal(view.destroyed):
        view.deleteLater()

    assert presenter._closed is True
    reads.answered.emit(ReadKind.LIST, "", BotList(bots=(), refused=()))
    reads.answered.emit(ReadKind.VENUES, "", ())
    reads.failed.emit(ReadKind.FILLS, "bot", "boom")
    qtbot.wait(0)
