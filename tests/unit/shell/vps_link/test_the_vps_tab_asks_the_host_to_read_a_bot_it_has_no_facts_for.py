"""`BUG-281` - a bot the host has not read yet is asked for, not reported as an unreachable exchange.

The business promise: when the Connect step's read finds none of the host's published facts for a bot (a DRAFT just added,
which the host's schedule does not reach), the VPS tab sends the host's `refresh-facts` through the same link and shows the
host's own sentence, in words that blame neither the network nor the exchange; once the host has published, the same read
answers Connected and sends nothing. Over the real bridge session and the real dispatcher, so the request is the one the
host's `bot refresh-facts` verb receives.
"""

from __future__ import annotations

import threading

import pytest
from Sagittarius_Elite_Warrior.src.core.contracts.host_control import (
    HostControlAction,
    HostControlReply,
    HostControlRequest,
    HostControlStatus,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.get_venue_connection import (
    GetVenueConnectionQuery,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.use_cases.start_bot import (
    StartBotCommand,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.connect_failure_words import (
    HOST_NOT_READ_STATE,
    host_not_read_cause,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_not_read import (
    HostNotRead,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.dispatcher_world import (
    BTC,
    ETH,
    QUEUED,
    BlockingDoor,
    a_host_that_has_not_read_the_draft,
    ask,
    build_dispatcher,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import (
    VpsTabWorld,
)

ASKED = HostControlRequest(HostControlAction.REFRESH_FACTS, ETH.bot_id)


@pytest.fixture
def unread() -> VpsTabWorld:
    built = VpsTabWorld(a_host_that_has_not_read_the_draft()).start()
    yield built  # type: ignore[misc]
    built.stop()


def _connect(dispatcher: object) -> object:
    return ask(dispatcher, GetVenueConnectionQuery(ETH.venue, ETH.symbol))  # type: ignore[arg-type]


def test_the_read_of_an_unread_bot_sends_the_hosts_refresh_facts(
    unread: VpsTabWorld,
) -> None:
    dispatcher, _ = build_dispatcher(unread)

    _connect(dispatcher)

    assert [sent[1] for sent in unread.host.door.sent] == [ASKED]


def test_the_failure_says_the_host_has_not_read_the_bot_and_never_that_the_exchange_is_unreachable(
    unread: VpsTabWorld,
) -> None:
    dispatcher, _ = build_dispatcher(unread)

    failure = _connect(dispatcher)

    assert isinstance(failure, HostNotRead)
    words = f"{HOST_NOT_READ_STATE} {host_not_read_cause(failure)}"
    assert "unreachable" not in words
    assert "network" not in words.lower()
    assert "host" in words


def test_the_failure_carries_the_hosts_own_answer(unread: VpsTabWorld) -> None:
    dispatcher, _ = build_dispatcher(unread)

    failure = _connect(dispatcher)

    assert isinstance(failure, HostNotRead)
    assert QUEUED in host_not_read_cause(failure)


@pytest.mark.parametrize(
    ("status", "answer"),
    [
        (
            HostControlStatus.DONE,
            "already fresh (read within 30 s), read at 2026-12-19",
        ),
        (
            HostControlStatus.REFUSED,
            "the host's refresh is off (operations.vps_facts_refresh_interval_s is 0)",
        ),
        (
            HostControlStatus.REFUSED,
            "no bot has that id on an enabled venue (see `bot list`)",
        ),
    ],
)
def test_whatever_the_host_answers_is_what_the_tab_shows(
    unread: VpsTabWorld, status: HostControlStatus, answer: str
) -> None:
    unread.host.door.reply = HostControlReply(status, answer, "e" * 32, ETH.bot_id)
    dispatcher, _ = build_dispatcher(unread)

    failure = _connect(dispatcher)

    assert isinstance(failure, HostNotRead)
    assert answer in host_not_read_cause(failure)


def test_a_bot_the_host_has_published_is_not_asked_for_again() -> None:
    tab = VpsTabWorld().start()
    dispatcher, _ = build_dispatcher(tab)

    answer = ask(dispatcher, GetVenueConnectionQuery(BTC.venue, BTC.symbol))
    tab.stop()

    assert not isinstance(answer, HostNotRead)
    assert tab.host.door.sent == []


def test_a_link_that_is_down_asks_nothing_and_still_does_not_blame_the_exchange() -> (
    None
):
    tab = VpsTabWorld(a_host_that_has_not_read_the_draft(), hold_after_cut=True).start()
    dispatcher, _ = build_dispatcher(tab)
    tab.cut()
    tab.wait_down()

    failure = _connect(dispatcher)
    tab.stop()

    assert tab.host.door.sent == []
    assert isinstance(failure, HostNotRead)
    assert failure.host_said == ""
    assert "unreachable" not in host_not_read_cause(failure)


def test_an_ask_lost_with_the_link_does_not_lock_the_bots_later_commands() -> None:
    """Review round 1 of the fix: a refresh is a read, so losing its answer leaves nothing unknown to reconcile."""
    host = a_host_that_has_not_read_the_draft()
    door = BlockingDoor()
    host.door = door
    tab = VpsTabWorld(host).start()
    dispatcher, _ = build_dispatcher(tab)
    asker = threading.Thread(target=lambda: _connect(dispatcher))
    asker.start()
    assert door.arrived.wait(timeout=5)

    tab.cut()
    asker.join(timeout=10)
    tab.wait_up()
    door.release.set()
    started = dispatcher.dispatch(StartBotCommand, StartBotCommand(ETH.bot_id))
    tab.stop()

    assert tab.unanswered.entries() == ()
    assert [sent[1].action for sent in door.sent] == [
        HostControlAction.REFRESH_FACTS,
        HostControlAction.START,
    ]
    assert started.accepted  # type: ignore[attr-defined]
