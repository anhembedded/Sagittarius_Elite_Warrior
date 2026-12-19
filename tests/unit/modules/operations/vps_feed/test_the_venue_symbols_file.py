"""`EPIC-047J` - what the host holds of each venue's symbols is written to `state/venue-symbols.json` the way the host's
other published files are: owner-only, atomic, with a revision, rewritten when a list changed and at the heartbeat only.

The writer is the host's own `DocumentPublisher` over the real sink and the real wire codec, read back with the bridge's
own view of the file, so what the tab will decode is what this test sees."""

from __future__ import annotations

import os
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

from Sagittarius_Elite_Warrior.src.modules.bots.adapters.held_host_venue_symbols import (
    HeldHostVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.latest_venue_symbols import (
    LatestVenueSymbols,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.venue_symbols_read import (
    VenueSymbolsRead,
)
from Sagittarius_Elite_Warrior.src.modules.operations.adapters.wire_document_file import (
    WireDocumentSink,
    WireDocumentView,
)
from Sagittarius_Elite_Warrior.src.modules.operations.application.document_publisher import (
    DocumentPublisher,
)
from Sagittarius_Elite_Warrior.src.modules.operations.composition.wire_roots import (
    OPERATIONS_WIRE_ROOTS,
    VENUE_SYMBOLS_DOCUMENT_ROOT,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.i_operations_clock import (
    IOperationsClock,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.venue_symbols_document import (
    VENUE_SYMBOLS_FILE_NAME,
    VENUE_SYMBOLS_HEARTBEAT_SECONDS,
    VenueSymbolsDocument,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from Sagittarius_Elite_Warrior.src.support.wire.wire_roots import WireRoots

START = datetime(2026, 12, 19, 9, 0, tzinfo=UTC)


class _Clock(IOperationsClock):
    def __init__(self) -> None:
        self.at = START

    def now(self) -> datetime:
        return self.at


class _World:
    def __init__(self, directory: Path) -> None:
        self.clock = _Clock()
        self.held = LatestVenueSymbols()
        self.path = directory / VENUE_SYMBOLS_FILE_NAME
        roots = WireRoots(OPERATIONS_WIRE_ROOTS)
        self.publisher = DocumentPublisher(
            HeldHostVenueSymbols(self.held).read,
            VenueSymbolsDocument,
            WireDocumentSink(self.path, roots, VENUE_SYMBOLS_DOCUMENT_ROOT),
            self.clock,
            os.getpid(),
            1,
            VENUE_SYMBOLS_HEARTBEAT_SECONDS,
        )
        self.view = WireDocumentView[VenueSymbolsDocument](
            self.path,
            roots,
            VENUE_SYMBOLS_DOCUMENT_ROOT,
            lambda document: document.header,
            self.clock,
        )

    def read(self, venue: TradingVenue, *symbols: str) -> None:
        self.held.record(VenueSymbolsRead(venue, self.clock.at, symbols))

    def revision(self) -> int:
        return self.view.look().revision


def test_the_first_tick_writes_the_file_even_before_any_venue_was_read(
    tmp_path: Path,
) -> None:
    world = _World(tmp_path)

    world.publisher.tick()

    assert world.path.is_file()
    assert stat.S_IMODE(world.path.stat().st_mode) == 0o600


def test_a_list_is_written_when_it_changed_and_not_again_while_it_stays_the_same(
    tmp_path: Path,
) -> None:
    world = _World(tmp_path)
    world.publisher.tick()
    first = world.revision()

    world.read(TradingVenue.FUTURES_TESTNET, "BTCUSDT", "ETHUSDT")
    world.publisher.tick()
    changed = world.revision()
    world.clock.at += timedelta(seconds=VENUE_SYMBOLS_HEARTBEAT_SECONDS - 1)
    world.publisher.tick()

    assert changed == first + 1
    assert world.revision() == changed


def test_a_quiet_list_is_rewritten_at_the_heartbeat_so_a_day_old_list_still_reads_live(
    tmp_path: Path,
) -> None:
    world = _World(tmp_path)
    world.read(TradingVenue.SPOT_TESTNET, "BNBUSDT")
    world.publisher.tick()
    written = world.revision()

    world.clock.at += timedelta(seconds=VENUE_SYMBOLS_HEARTBEAT_SECONDS)
    world.publisher.tick()

    assert world.revision() == written + 1
