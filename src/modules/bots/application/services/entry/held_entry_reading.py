"""`EPIC-049D` — one read of the order, as the evidence the verdict takes (decision §5, D9).

The keeper reads an order and the verdict reasons about evidence; this is the one place the first
becomes the second, so "nothing there" and "could not ask" never blur into each other.
"""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.i_held_entry_exchange import (
    OrderReading,
    ReadKind,
)
from Sagittarius_Elite_Warrior.src.modules.bots.domain.held_entry_verdict import (
    HeldEntryEvidence,
    no_such_order,
    status_read,
    unread,
)


def evidence_of(reading: OrderReading) -> HeldEntryEvidence:
    """The evidence a read gives. A found order whose status and executed quantity contradict each
    other (`PARTIALLY_FILLED` with nothing executed) cannot be acted on: it counts as unread."""
    if reading.kind is ReadKind.ABSENT:
        return no_such_order()
    if reading.kind is ReadKind.UNREAD or reading.status is None:
        return unread()
    try:
        return status_read(reading.status, reading.executed)
    except ValueError:
        return unread()
