"""Ask a running host to stop, pause, resume, start, edit, add or delete one bot (`EPIC-038J`, `EPIC-038K`, `EPIC-038L`, `EPIC-045`, decision O4, channel A).

@details The `bot` command belongs to `bots`, and the thing that carries a request to the
host belongs to `operations`, which depends on `bots`; a verb therefore cannot import its
transport. What crosses is a request, the reply, and the port (`i_host_control.py`). The
transport behind it is a directory the host reads (`operations/adapters/directory_host_control.py`);
a verb does not know that.

A request names an action and a bot and nothing else (an edit adds the settings, which are what
it changes): there is no way here to say *how* to stop. The host answers each action with the command the Bots tab dispatches, and the
answer, including a refusal in the screen's own words, comes back as a reply.

The port that carries a request is `i_host_control.py`.

@par Extension cases
  · a new verb (`bot archive`) - one `HostControlAction` member, and the host's table of
    commands gains the row; the port, the reply and the transport do not change. `START`
    (`EPIC-038K`) was added this way: an older host reads the new word as a malformed document
    and refuses it without effect. `EDIT` (`EPIC-038L`) also adds the optional `settings`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from Sagittarius_Elite_Warrior.src.core.contracts.new_bot_entry import NewBotEntry
from Sagittarius_Elite_Warrior.src.core.contracts.parameter_setting import (
    ParameterSetting,
)


class HostControlAction(StrEnum):
    """What the operator asks of one bot. The value is the word on the wire and on the command line."""

    STOP = "stop"
    PAUSE = "pause"
    RESUME = "resume"
    #: `EPIC-045G`: lay the ladder a HALTED or AWAITING_RECOVERY bot's resume proposed, as the Bots tab's
    #: Confirm resume does. The second step of two: a person reads the proposal between them.
    CONFIRM_RESUME = "confirm-resume"
    #: `EPIC-038K`: start a DRAFT or STOPPED bot, once, as the Bots tab's Start does.
    START = "start"
    #: `EPIC-038L`: change the parameters of a DRAFT or STOPPED bot, as the Bots tab's Save does.
    EDIT = "edit"
    #: `EPIC-045A`: create one DRAFT bot from a plan entry, as the Bots tab's New bot does. It names
    #: no existing bot: `bot_id` is the fixed word `ADD_SUBJECT`, and the entry travels in `entry`.
    ADD = "add"
    #: `EPIC-045B`: forget a DRAFT or STOPPED bot that holds nothing, as the Bots tab's Delete does.
    DELETE = "delete"
    #: `EPIC-045G`: move a DRAFT that never ran to another Spot venue, as the Bots tab's Venue field does.
    #: The target travels in `to_venue`; the bot keeps its id.
    MOVE = "move"
    #: `EPIC-026L`: the owner accepts the account-level loss and lets bots start again. It names no
    #: bot: `bot_id` is the fixed word `LOSS_CAP_SUBJECT`.
    ACKNOWLEDGE_LOSS_CAP = "loss-cap-ack"
    #: `EPIC-045G`: arm the venue's saved strategy arming, as the Bots tab's Arm strategy does. It names no
    #: bot: `bot_id` is the fixed word `STRATEGY_SUBJECT`, and the venue travels in `strategy_venue`.
    ARM_STRATEGY = "arm-strategy"
    #: `EPIC-045G`: remove the venue's armed strategy, as the Bots tab's Disarm strategy does. Same subject.
    DISARM_STRATEGY = "disarm-strategy"
    #: `EPIC-045C`: carry out one entry of a plan file, as `bot apply` does offline: create the bot (a DRAFT) if
    #: none has the entry's name and venue, edit it if its parameters differ, leave it if they match, and record
    #: the entry's desired state. It names no existing bot: `bot_id` is the fixed word `PLAN_SUBJECT`, the entry
    #: travels in `entry` and its wish in `desired_state`.
    APPLY_ENTRY = "apply-entry"
    #: `EPIC-045C`: forget the wish the applied-plan record holds for this bot, because the plan no longer names it.
    UNPLAN = "unplan"
    #: `EPIC-047H`: read one bot's exchange facts, planner inputs and fills again now, for the VPS tab (the Bots tab's
    #: Refresh exchange and Refresh fills). It only reads: the host queues it, at `ROUTINE` priority inside its weight
    #: ceiling, at most once per 30 s per bot, and answers "already fresh, read at ..." inside that time.
    REFRESH_FACTS = "refresh-facts"


#: The actions that only read: sent twice they do what they do once and change nothing on the host, so a
#: desktop that loses the answer to one has no outcome to reconcile and records none (`BUG-281`: the VPS tab's
#: Connect read asks the host with one, and a lost ask must not lock the bot's later commands).
READ_ONLY_ACTIONS = frozenset({HostControlAction.REFRESH_FACTS})

#: What an acknowledgement's `bot_id` says: it is about the account, not a bot.
LOSS_CAP_SUBJECT = "loss-cap"
#: What an add's `bot_id` says: the bot does not exist yet, the host gives it its id.
ADD_SUBJECT = "new-bot"
#: What an arm's or a disarm's `bot_id` says: it is about a venue's armed strategy, not a bot.
STRATEGY_SUBJECT = "strategy"
#: What an apply-entry's `bot_id` says: the entry is identified by its name and venue, not by a bot id.
PLAN_SUBJECT = "plan"


class HostControlStatus(StrEnum):
    """How a request ended, from the operator's side."""

    #: The host ran the bot's own command and it accepted. A stop is asynchronous: the bot is
    #: STOPPING and becomes STOPPED once the exchange confirms no order of its remains.
    DONE = "done"
    #: The host ran the command and the bot's own gate said no (not found, invalid transition,
    #: real money not confirmed...). The words are the screen's.
    REFUSED = "refused"
    #: The host refused the request itself: unauthorised, malformed, replayed, expired, or failed.
    REJECTED = "rejected"
    #: No copy holds the data root, so nothing was written and nothing changed.
    NOT_RUNNING = "not_running"
    #: The host offers no control to this account (no directory, or one that is not owner-only).
    NO_CONTROL = "no_control"
    #: A host holds the data root and recorded no outcome in time; see `HostControlReply.message`.
    NO_ANSWER = "no_answer"


@dataclass(frozen=True, slots=True)
class HostControlRequest:
    """One action on one bot. `confirmed_venue` is the operator's typed answer to the
    real-money question (decision O8), where the bot's own command asks it (stop, resume, confirm-resume, start). `close_position` is
    the operator's `--close-position` on a stop: close what the bot holds at market (`BUG-224`).
    `settings` are the `--set key=value` of an edit (`EPIC-038L`); empty for every other action.
    `entry` is the bot an add creates (`EPIC-045A`); `None` for every other action. `to_venue` is the venue
    a move goes to (`EPIC-045G`); `None` for every other action. `proposal` is the fingerprint of the resume
    proposal a confirm-resume lays (`EPIC-045G`); `None` for every other action. `strategy_venue` is the venue
    whose armed strategy an arm-strategy or a disarm-strategy acts on (`EPIC-045G`); `None` for every other action.
    `desired_state` is the wish (`running` or `stopped`) an apply-entry records for its entry (`EPIC-045C`)."""

    action: HostControlAction
    bot_id: str
    confirmed_venue: str | None = None
    close_position: bool = False
    settings: tuple[ParameterSetting, ...] = ()
    entry: NewBotEntry | None = None
    to_venue: str | None = None
    proposal: str | None = None
    strategy_venue: str | None = None
    desired_state: str | None = None


@dataclass(frozen=True, slots=True)
class HostControlReply:
    """The outcome and a sentence for the operator. `command_id` is empty when nothing was written."""

    status: HostControlStatus
    message: str
    command_id: str = ""
    #: The bot the host's answer is about: for an add, the id the host chose (`EPIC-045A`); otherwise
    #: the bot the request named. Empty when nothing was written.
    bot_id: str = ""
