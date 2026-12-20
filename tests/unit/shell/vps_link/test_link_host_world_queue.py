"""`EPIC-047M` — `LinkHostWorld` loads `queue` from snapshots, clears it on reconnect, and maps it to `HostRefreshQueue`."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.application.queries.list_bots.result import (
    BotList,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_world import (
    HostFileState,
)
from Sagittarius_Elite_Warrior.src.shell.vps_link.link_host_world import (
    FILE_KINDS,
    QUEUE,
    LinkHostWorld,
    _to_host_queue,
)
from Sagittarius_Elite_Warrior.src.shell.wire_roots import link_roots
from Sagittarius_Elite_Warrior.src.support.wire.desk.link_supervisor import (
    ConnectionEpoch,
)
from Sagittarius_Elite_Warrior.src.support.wire.revision_gate import RevisionGate
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_operations import (
    full_refresh_queue,
)


class _FakeLink:
    def __init__(self, snapshot: dict[str, object]) -> None:
        self._snapshot = snapshot
        self.calls: list[str] = []

    def call(self, verb: str) -> dict[str, object]:
        self.calls.append(verb)
        return self._snapshot if verb == "snapshot" else {}


def test_queue_kind_is_followed_and_mapped_into_host_refresh_queue() -> None:
    assert QUEUE in FILE_KINDS
    doc = full_refresh_queue()

    mapped = _to_host_queue(doc)

    assert len(mapped.venues) == 1
    assert mapped.venues[0].venue == "futures_mainnet"
    assert mapped.venues[0].ceiling_weight == 72
    assert mapped.venues[0].spent_weight == 25
    assert mapped.venues[0].held_because == "ceiling"
    assert len(mapped.jobs) == 1
    assert mapped.jobs[0].bot_id == "uc6bf3"
    assert mapped.jobs[0].waits_because == "next"
    assert mapped.more_jobs == 2
    assert len(mapped.bots) == 1
    assert mapped.bots[0].symbol == "ETHUSDT"
    assert mapped.more_bots == 1


def test_snapshot_loads_queue_and_reconnect_without_queue_clears_it() -> None:
    roots = link_roots()
    world = LinkHostWorld(roots)
    doc = full_refresh_queue()
    encoded_queue = {
        "state": "live",
        "revision": doc.header.revision,
        "age_s": 2.0,
        "document": roots.encode("sew.refresh-queue-document/1", doc),
    }
    empty_list = roots.encode("sew.bot-list/1", BotList())
    first_link = _FakeLink(
        {
            "list": empty_list,
            "revisions": {},
            "facts": {"state": "missing"},
            "documents": {"queue": encoded_queue},
        }
    )

    world.on_link_up(first_link, ConnectionEpoch(1, RevisionGate()))
    current = world.current()
    assert current.queue_file.state is HostFileState.LIVE
    assert current.refresh_queue is not None
    assert current.refresh_queue.jobs[0].bot_id == "uc6bf3"

    # Reconnecting to a host whose snapshot omits `queue` resets it to MISSING / None.
    second_link = _FakeLink(
        {
            "list": empty_list,
            "revisions": {},
            "facts": {"state": "missing"},
            "documents": {},
        }
    )
    world.on_link_up(second_link, ConnectionEpoch(2, RevisionGate()))
    reconnected = world.current()
    assert reconnected.queue_file.state is HostFileState.MISSING
    assert reconnected.refresh_queue is None
