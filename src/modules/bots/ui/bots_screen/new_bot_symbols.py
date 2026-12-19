"""`BUG-155` — the symbols New bot's picker lists for the chosen venue, read off the
UI thread.

The shared `SymbolPickerOverlay` asks its host for four things; the symbol
list is the one that can need the exchange. It is read through the published
`IVenueSymbolCatalog` on the thread pool and handed to the picker through a queued
Qt signal, so opening New bot never waits on the network. Favourites and
recents are the shared `SymbolPreferences` store.

The list is the venue's the dialog is on (`use_venue`), each venue read once and kept
(`EPIC-047J`: it was the venue's market until a testnet and a mainnet of one market were told apart).
The Bots tab's catalog is the desktop's own exchange read; the VPS tab's is what the host published,
and says when the host read it (`listed_note`), so the dialog can show the list's age.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from PySide6.QtCore import QObject, Signal
from Sagittarius_Elite_Warrior.src.core.contracts.i_notifier import INotifier
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.grid_ladder_texts import (
    age_text,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_venue_symbol_catalog import (
    IVenueSymbolCatalog,
    VenueSymbolList,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_profile import (
    title_word_of,
)
from Sagittarius_Elite_Warrior.src.modules.bots.ui.bots_screen.bots_screen import (
    BOTS_ROUTE,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.src.support.ui_kit.symbol_picker import (
    SymbolListReader,
    SymbolPreferences,
    find_symbol_preferences,
)
from sagittarius_engine.interfaces.i_container import IContainer
from sagittarius_engine.interfaces.i_thread_manager import IThreadManager

#: A venue's list read longer ago than this is read again when the picker next opens: the host reads the
#: exchange once a day (`DECISION_2026-12-19_the_vps_tab_lists_the_hosts_symbols.md` D4).
LIST_MAX_AGE_S = 24 * 60 * 60
_CATALOG_CAUSE = "bots.read.symbols"
_CATALOG_HEADLINE = (
    "The {title} symbol list could not be read. Retry, or check the connection."
)


class NewBotSymbols(QObject):
    """@brief The catalog of the chosen venue, favourites and recents the New bot
    picker reads."""

    #: Emitted on the main thread when the catalog has been read.
    catalog_ready = Signal()
    #: Emitted on the main thread when the catalog could not be read; the
    #: message bar carries why (`BOT-169`).
    catalog_failed = Signal()

    def __init__(
        self,
        catalog: IVenueSymbolCatalog,
        threads: IThreadManager,
        preferences: SymbolPreferences,
        notifier: INotifier,
        parent: QObject | None = None,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        super().__init__(parent)
        self._preferences = preferences
        self._catalog = catalog
        self._now = now
        #: Written by the thread pool as each list is read, read by the main thread after `catalog_ready`.
        self._read_at: dict[TradingVenue, datetime | None] = {}
        self._reader: SymbolListReader[TradingVenue] = SymbolListReader(
            self._list,
            threads,
            notifier,
            cause=_CATALOG_CAUSE,
            scope=BOTS_ROUTE,
            max_age_s=LIST_MAX_AGE_S,
            clock=lambda: self._now().timestamp(),
            parent=self,
        )
        self._reader.ready.connect(self.catalog_ready)
        self._reader.failed.connect(self.catalog_failed)
        self._venue: TradingVenue | None = None
        self._title = ""

    def use_venue(self, venue: TradingVenue) -> None:
        """The venue the dialog is on now: the picker lists its symbols."""
        self._venue = venue
        self._title = title_word_of(venue)

    def catalog_symbols(self) -> Sequence[str]:
        return () if self._venue is None else self._reader.symbols(self._venue)

    def listed_note(self) -> str:
        """When the host read the venue's list, as a sentence; empty for a list this computer read itself
        and while the list is not read yet."""
        venue = self._venue
        if venue is None:
            return ""
        read_at = self._read_at.get(venue)
        if read_at is None or not self._reader.symbols(venue):
            return ""
        seconds = max(0, int((self._now() - read_at).total_seconds()))
        return f"Symbols as the host read them {age_text(seconds)}."

    def starred(self) -> Sequence[str]:
        return self._preferences.favourites

    def recent(self) -> Sequence[str]:
        return self._preferences.recents

    def load_catalog(self) -> None:
        """Reads the catalog the first time the picker opens; later opens
        reuse it until it is a day old. A failed read is asked again on the next open."""
        if self._venue is not None:
            self._reader.load(self._venue, _CATALOG_HEADLINE.format(title=self._title))

    def _list(self, venue: TradingVenue) -> Sequence[str]:
        """The pool thread's read: the catalog's list, and when it was read, kept for `listed_note`."""
        listed: VenueSymbolList = self._catalog.list_symbols(venue)
        self._read_at[venue] = listed.read_at
        return listed.symbols

    def toggle_star(self, symbol: str) -> None:
        self._preferences.toggle_favourite(symbol)

    def note_used(self, symbol: str) -> None:
        self._preferences.note_used(symbol)


def new_bot_symbols(
    catalog: IVenueSymbolCatalog,
    threads: IThreadManager,
    container: IContainer,
    notifier: INotifier,
) -> NewBotSymbols:
    """The picker's data, on the app-wide favourites and recents when the
    container holds them."""
    preferences = find_symbol_preferences(container) or SymbolPreferences()
    return NewBotSymbols(catalog, threads, preferences, notifier)
