"""`EPIC-047E` - what the remote dispatcher's tests share: the Bots screen's dispatcher over a running world."""

from __future__ import annotations

import threading
from dataclasses import replace

from Sagittarius_Elite_Warrior.src.core.contracts.host_control import (
    HostControlReply,
    HostControlRequest,
    HostControlStatus,
)
from Sagittarius_Elite_Warrior.src.core.contracts.i_command_dispatcher import (
    ICommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.remote_host.remote_command_dispatcher import (
    RemoteCommandDispatcher,
)
from Sagittarius_Elite_Warrior.src.modules.bots.adapters.remote_host.remote_queries import (
    RemoteQueries,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.services.lifecycle.bot_kind_catalog import (
    BotKindCatalog,
)
from Sagittarius_Elite_Warrior.src.modules.bots.application.use_cases.start_bot import (
    StartBotCommand,
)
from Sagittarius_Elite_Warrior.src.modules.bots.contracts.remote_host_ports import (
    RemoteHostPorts,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_kind import GridKind
from Sagittarius_Elite_Warrior.src.modules.bots.domain.grid.grid_thresholds import (
    GridThresholds,
)
from Sagittarius_Elite_Warrior.tests.unit.shell.vps_link.vps_world import (
    VpsHost,
    VpsTabWorld,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.bridge.bridge_world import (
    FakeDoor,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_bots import (
    full_bot,
    minimal_bot,
)
from Sagittarius_Elite_Warrior.tests.unit.support.wire.contract.samples_operations import (
    full_host_facts,
)

BTC = full_bot()  # b-0001, a Futures Testnet bot
ETH = minimal_bot()  # b-0002, a Spot Testnet draft
LOCAL_ANSWER = object()
QUEUED = "the host will read the bot's facts, planner inputs and fills again; each carries the time it was read"


class _Local(ICommandDispatcher):
    """The screen's own dispatcher, which answers the pure assessment."""

    def __init__(self) -> None:
        self.asked: list[type] = []

    def dispatch(self, handler_class: type, input_dto: object | None = None) -> object:
        self.asked.append(handler_class)
        return LOCAL_ANSWER


class BlockingDoor(FakeDoor):
    """A host door that holds a command until the test releases it."""

    def __init__(self) -> None:
        super().__init__()
        self.arrived = threading.Event()
        self.release = threading.Event()

    def send(
        self, request_id: str, request: HostControlRequest, wait_s: float
    ) -> HostControlReply:
        self.sent.append((request_id, request, wait_s))
        self.arrived.set()
        self.release.wait(timeout=10)
        return self.reply


def build_dispatcher(
    tab: VpsTabWorld, local: ICommandDispatcher | None = None
) -> tuple[RemoteCommandDispatcher, ICommandDispatcher]:
    local = local or _Local()
    kinds = BotKindCatalog([GridKind(None, GridThresholds())])  # type: ignore[arg-type]
    ports = RemoteHostPorts(tab.world, tab.control, tab.unanswered, local)
    return RemoteCommandDispatcher(ports, RemoteQueries(kinds)), local


def ask(dispatcher: RemoteCommandDispatcher, query: object) -> object:
    return dispatcher.dispatch(type(query), query)


def a_lost_start_then_back_up() -> tuple[
    VpsTabWorld, BlockingDoor, RemoteCommandDispatcher
]:
    """A Start sent to the host while the link was cut: the answer is lost, the link is back up, and the host's door
    (released at last) has the command once."""
    host = VpsHost()
    door = BlockingDoor()
    host.door = door
    tab = VpsTabWorld(host).start()
    dispatcher, _ = build_dispatcher(tab)
    first = threading.Thread(
        target=lambda: dispatcher.dispatch(StartBotCommand, StartBotCommand(ETH.bot_id))
    )
    first.start()
    assert door.arrived.wait(timeout=5)
    tab.cut()
    first.join(timeout=10)
    tab.wait_up()
    door.release.set()
    return tab, door, dispatcher


def a_host_that_has_not_read_the_draft() -> VpsHost:
    """`BUG-281`: a host whose published facts hold no read of any bot, as with a DRAFT just added to it."""
    host = VpsHost()
    document = full_host_facts()
    host.facts.look_now = replace(
        host.facts.look_now,
        document=replace(
            host.facts.look_now.document,  # type: ignore[arg-type]
            value=replace(document, facts=replace(document.facts, exchange_reads=())),
        ),
    )
    host.door.reply = HostControlReply(
        HostControlStatus.DONE, QUEUED, "d" * 32, ETH.bot_id
    )
    return host
