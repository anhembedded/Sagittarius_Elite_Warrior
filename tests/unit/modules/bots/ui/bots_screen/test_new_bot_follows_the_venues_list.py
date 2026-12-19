"""`EPIC-047J` — New bot lists the symbols of the chosen *venue*, not of its market: a testnet and a mainnet of one market
list different symbols, and a symbol picked on one that the other does not list is dropped.

@details Two Futures venues, two lists, as a host publishes them (`state/venue-symbols.json`, one list per venue). The list
of a venue read by the host also says when the host read it, which the dialog shows beside the Symbol button."""

from __future__ import annotations

import concurrent.futures
from datetime import UTC, datetime, timedelta

from Sagittarius_Elite_Warrior.src.core.contracts.testing.recording_notifier import (
    RecordingNotifier,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_symbol_catalog import (
    IVenueSymbolCatalog,
    VenueSymbolList,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_choice import (
    KEY_SAVED,
    VenueChoice,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.new_bot_dialog import (
    CHOOSE_SYMBOL_TEXT,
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
from sagittarius_engine.interfaces.i_thread_manager import IThreadManager

TESTNET = TradingVenue.FUTURES_TESTNET
MAINNET = TradingVenue.FUTURES_MAINNET
NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


class _InlinePool(IThreadManager):
    def submit(self, task, *args, **kwargs):  # type: ignore[no-untyped-def]
        task(*args, **kwargs)
        return concurrent.futures.Future()

    def shutdown(self, wait: bool = True) -> None:
        return None


class _HostsLists(IVenueSymbolCatalog):
    """What a host published: the testnet lists a symbol the mainnet does not, each read three hours ago."""

    def __init__(self) -> None:
        self.asked: list[TradingVenue] = []

    def list_symbols(self, venue: TradingVenue) -> VenueSymbolList:
        self.asked.append(venue)
        listed = {
            TESTNET: ("BTCUSDT", "TESTONLYUSDT"),
            MAINNET: ("BTCUSDT", "ETHUSDT"),
        }[venue]
        return VenueSymbolList(listed, NOW - timedelta(hours=3))


def _dialog(qtbot) -> tuple[NewBotDialog, _HostsLists]:
    catalog = _HostsLists()
    symbols = NewBotSymbols(
        catalog,
        _InlinePool(),
        SymbolPreferences(),
        RecordingNotifier(),
        now=lambda: NOW,
    )
    dialog = NewBotDialog(
        ["grid"],
        [VenueChoice(TESTNET, KEY_SAVED), VenueChoice(MAINNET, KEY_SAVED)],
        symbols,
    )
    qtbot.addWidget(dialog)
    return dialog, catalog


def _pick(dialog: NewBotDialog, symbol: str) -> None:
    dialog.symbol.click()
    picker = dialog.findChild(SymbolPickerOverlay)
    assert picker is not None
    picker.symbol_chosen.emit(symbol)


def test_each_venue_lists_its_own_symbols_though_both_are_futures(qtbot) -> None:
    dialog, catalog = _dialog(qtbot)
    dialog.symbol.click()
    assert list(dialog._symbols.catalog_symbols()) == ["BTCUSDT", "TESTONLYUSDT"]

    dialog.venue.setCurrentIndex(1)

    assert list(dialog._symbols.catalog_symbols()) == ["BTCUSDT", "ETHUSDT"]
    assert catalog.asked == [TESTNET, MAINNET]


def test_a_symbol_the_other_venue_does_not_list_is_dropped_and_one_it_lists_is_kept(
    qtbot,
) -> None:
    dialog, _ = _dialog(qtbot)
    _pick(dialog, "TESTONLYUSDT")
    assert dialog.create_button.isEnabled()

    dialog.venue.setCurrentIndex(1)
    dialog.symbol.click()

    assert dialog.symbol.text() == CHOOSE_SYMBOL_TEXT
    assert not dialog.create_button.isEnabled()

    _pick(dialog, "BTCUSDT")
    dialog.venue.setCurrentIndex(0)
    assert dialog.symbol.text() == "BTCUSDT"
    assert dialog.create_button.isEnabled()


def test_the_dialog_says_how_long_ago_the_host_read_the_list(qtbot) -> None:
    dialog, _ = _dialog(qtbot)
    dialog.symbol.click()

    assert dialog.symbols_note.text() == "Symbols as the host read them 3 h ago."


def test_the_picker_reads_a_venues_list_again_once_it_is_a_day_old(qapp) -> None:
    clock = [NOW]
    catalog = _HostsLists()
    symbols = NewBotSymbols(
        catalog,
        _InlinePool(),
        SymbolPreferences(),
        RecordingNotifier(),
        now=lambda: clock[0],
    )
    symbols.use_venue(TESTNET)
    symbols.load_catalog()
    clock[0] = NOW + timedelta(hours=23)
    symbols.load_catalog()
    assert catalog.asked == [TESTNET]
    clock[0] = NOW + timedelta(hours=25)
    symbols.load_catalog()
    assert catalog.asked == [TESTNET, TESTNET]
