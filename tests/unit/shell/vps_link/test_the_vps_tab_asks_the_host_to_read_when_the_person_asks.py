"""`BOT-245` - a Connect read the person asked to be made now sends the host's `refresh-facts`, though the host has published.

The business promise (PRO-020): the VPS tab reads no exchange, so Sync from host has one way to make the line newer: ask the host
to read. `BUG-281` already asks for a bot the host never read; this asks for one it has, once per ask, over the real bridge session
and the real dispatcher. An ordinary read of a published bot sends nothing."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.core.contracts.host_control import (
    HostControlAction,
    HostControlReply,
    HostControlStatus,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection import (
    GetVenueConnectionQuery,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.dispatcher_world import (
    BTC,
    QUEUED,
    ask,
    build_dispatcher,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import (
    VpsHost,
    VpsTabWorld,
)


def _published_host() -> VpsHost:
    host = VpsHost()
    host.door.reply = HostControlReply(
        HostControlStatus.DONE, QUEUED, "d" * 32, BTC.bot_id
    )
    return host


def _asks(*, ask_host_to_read: bool) -> list[HostControlAction]:
    world = VpsTabWorld(_published_host()).start()
    try:
        dispatcher, _ = build_dispatcher(world)
        ask(
            dispatcher,
            GetVenueConnectionQuery(
                BTC.venue, BTC.symbol, ask_host_to_read=ask_host_to_read
            ),
        )
        return [sent[1].action for sent in world.host.door.sent]
    finally:
        world.stop()


def test_a_read_the_person_asked_for_sends_the_hosts_refresh_facts() -> None:
    assert _asks(ask_host_to_read=True) == [HostControlAction.REFRESH_FACTS]


def test_an_ordinary_read_of_a_published_bot_sends_nothing() -> None:
    assert _asks(ask_host_to_read=False) == []
