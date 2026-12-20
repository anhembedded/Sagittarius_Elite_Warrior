"""`EPIC-049D` — something the owner is told about a bot's held entry order.

One typed fact for every notice of `HeldEntryNoticeKind` (a replacement, a fall back to the sampled
gate, "cannot verify the entry order", a fill): the words and the alert channel are `EPIC-049H`'s.
Published from the bot's worker thread, so a consumer marshals itself.
"""

from __future__ import annotations

from dataclasses import dataclass

from sagittarius_engine.domain.base_event import BaseEvent


@dataclass
class BotHeldEntryEvent(BaseEvent):
    """
    @brief A held entry's notice. Not `frozen`, for the same `BaseEvent` reason
    `BotStopGaveUpEvent` documents.
    """

    bot_id: str
    #: `HeldEntryNoticeKind`'s value.
    kind: str
    detail: str = ""
