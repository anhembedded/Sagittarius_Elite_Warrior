"""`EPIC-049C` — what the verdict tests share: a record in a given state, a moment after
`sent_at`, and the evidence a status read gives (split from the test files for the 400-line ceiling,
`architecture-rule.md` §5.4)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.held_entry_record import (
    HeldEntryRecord,
    HeldEntryTiming,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_fsm_matrix import (
    HeldEntryState,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_verdict import (
    HeldEntryAction,
    HeldEntryEvidence,
    no_such_order,
    status_read,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.order_status import (
    OrderStatus,
)

S = HeldEntryState
A = HeldEntryAction
O = OrderStatus
SENT = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
TIMING = HeldEntryTiming()
ZERO = Decimal(0)
QTY = Decimal("0.0100")
HALF = Decimal("0.0050")


def make_record(state: S, **changes: object) -> HeldEntryRecord:
    values: dict[str, object] = {
        "client_order_id": "SEW-abc-0000000001",
        "episode_ids": ("SEW-abc-0000000001",),
        "price": Decimal("1346.00"),
        "quantity": QTY,
        "sent_at": SENT,
        "state": state,
    }
    values.update(changes)
    return HeldEntryRecord(**values)  # type: ignore[arg-type]


def at_seconds(seconds: float) -> datetime:
    return SENT + timedelta(seconds=seconds)


def read_of(status: OrderStatus | None) -> HeldEntryEvidence:
    """The evidence a status read gives, with the quantity that status implies."""
    if status is None:
        return no_such_order()
    return status_read(
        status, QTY if status in (O.FILLED, O.PARTIALLY_FILLED) else ZERO
    )
