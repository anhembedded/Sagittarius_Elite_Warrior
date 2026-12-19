"""`EPIC-047J` (acceptance 3, decision record 2026-10-27 D7b and 2026-12-19 D1) - creating a bot in the VPS tab makes no
connection to the outside.

The whole path runs for real: the Bots tab's own `NewBotDialog` and `NewBotSymbols` over `RemoteSymbolCatalog` (the host's
published list, carried by the real bridge and read by the real `LinkHostWorld`), the picker chooses the symbol, the
tab's dispatcher sends the command as the host's `add`, and the host's door receives that entry as a DRAFT to create. A
recorder stands where `socket.connect` is and is shown to catch a connection first; it records none beyond the loopback."""

from __future__ import annotations

import concurrent.futures
import socket
from collections.abc import Iterator

import pytest
from Sagittarius_Elite_Warrior.src.core.contracts.host_control import (
    ADD_SUBJECT,
    HostControlAction,
)
from Sagittarius_Elite_Warrior.src.core.contracts.testing.recording_notifier import (
    RecordingNotifier,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.remote_host.remote_symbol_catalog import (
    RemoteSymbolCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.use_cases.create_bot import (
    CreateBotCommand,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_choice import (
    KEY_SAVED,
    VenueChoice,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.new_bot_dialog import (
    NewBotDialog,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.new_bot_symbols import (
    NewBotSymbols,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.symbol_picker import (
    SymbolPickerOverlay,
    SymbolPreferences,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.dispatcher_world import (
    build_dispatcher,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import VpsTabWorld
from sagittarius_engine.interfaces.i_thread_manager import IThreadManager

_LOOPBACK = ("127.", "::1", "localhost")
VENUE = TradingVenue.FUTURES_TESTNET


class _InlinePool(IThreadManager):
    def submit(self, task, *args, **kwargs):  # type: ignore[no-untyped-def]
        task(*args, **kwargs)
        return concurrent.futures.Future()

    def shutdown(self, wait: bool = True) -> None:
        return None


class _Recorder:
    """Stands where `socket.socket.connect` is; remembers every address it is asked for."""

    def __init__(self) -> None:
        self.addresses: list[str] = []

    def connect(self, address: object) -> None:
        host = str(address[0]) if isinstance(address, tuple) else str(address)
        self.addresses.append(host)
        raise OSError("the test refuses every connection")

    def non_loopback(self) -> list[str]:
        return [a for a in self.addresses if not a.startswith(_LOOPBACK)]


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Recorder]:
    found = _Recorder()
    monkeypatch.setattr(socket.socket, "connect", found.connect)
    yield found


def test_the_recorder_catches_a_connection_to_the_outside(recorder: _Recorder) -> None:
    with pytest.raises(OSError, match="refuses every connection"):
        socket.create_connection(("192.0.2.1", 443), timeout=1)

    assert recorder.non_loopback() == ["192.0.2.1"]


def test_a_bot_is_created_in_the_vps_tab_from_the_hosts_list_with_no_connection_to_the_outside(
    recorder: _Recorder, qtbot
) -> None:
    tab = VpsTabWorld().start()
    try:
        symbols = NewBotSymbols(
            RemoteSymbolCatalog(tab.world),
            _InlinePool(),
            SymbolPreferences(),
            RecordingNotifier(),
        )
        dialog = NewBotDialog(["grid"], [VenueChoice(VENUE, KEY_SAVED)], symbols)
        qtbot.addWidget(dialog)

        dialog.symbol.click()
        picker = dialog.findChild(SymbolPickerOverlay)
        assert picker is not None
        assert list(symbols.catalog_symbols()) == ["BTCUSDT", "ETHUSDT"]
        picker.symbol_chosen.emit("ethusdt")
        command = dialog.command()
        dispatcher, _ = build_dispatcher(tab)
        result = dispatcher.dispatch(CreateBotCommand, command)

        assert "read them" in dialog.symbols_note.text()
        assert result.accepted
        (_id, request, _wait) = tab.host.door.sent[-1]
        assert request.action is HostControlAction.ADD
        assert request.bot_id == ADD_SUBJECT
        assert request.confirmed_venue is None
        assert request.entry is not None
        assert (request.entry.venue, request.entry.symbol) == (VENUE.value, "ETHUSDT")
    finally:
        tab.stop()

    assert recorder.non_loopback() == []
