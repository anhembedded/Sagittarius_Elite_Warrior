"""`EPIC-034D`, `EPIC-034H` — what a failed read of a venue's account says, in the
user's words.

One sentence per failure kind, each naming what to do (`ui-presentation-rule.md`
§10); the table is checked complete at import, so a kind added to
`ConnectionFailureKind` fails at import here rather than showing a blank (the
application layer may not import `support/ui_kit`'s `EnumLabels`, which does
the same for the screens). The
sentence is told **once**, in the message bar (`BUG-181`, `ui-presentation-rule.md`
§10); every other surface — the identity strip, the chart's place, the Plan's
Connect item, Start's reason — carries the short state below, never the advice.
It does not say how to read again: the bar's Retry does, a refusal has nothing to
retry.

Vocabulary both sides speak, so it is published with the module's contracts (`EPIC-048B`), as
trading's `connection_failure_words` is: the screen words a failed read without reaching an
application internal (`architecture-rule.md` §3.1).
"""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.modules.bots.contracts.host_not_read import (
    HostNotRead,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.connect_failure import (
    ConnectFailure,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.connection_failure_words import (
    CONNECTION_FAILURE_SENTENCES,
)
from Sagittarius_Elite_Warrior.src.modules.trading.contracts.exchange_connection_status import (
    ConnectionFailureKind,
)

#: What each kind is in a few words, for the surfaces that are not the bar.
_STATES: dict[ConnectionFailureKind, str] = {
    ConnectionFailureKind.NOT_CONFIGURED: "no API key",
    ConnectionFailureKind.BAD_SIGNATURE: "secret does not match the key",
    ConnectionFailureKind.CLOCK_SKEW: "clock out of sync",
    ConnectionFailureKind.KEY_REJECTED: "key refused",
    ConnectionFailureKind.NETWORK: "exchange unreachable",
    ConnectionFailureKind.MAINTENANCE: "exchange under maintenance",
    ConnectionFailureKind.WITHDRAWAL_ENABLED: "key can withdraw",
    ConnectionFailureKind.HEDGE_MODE_UNSUPPORTED: "Hedge Mode is on",
    ConnectionFailureKind.RATE_LIMITED: "exchange asked for a pause",
}

_MISSING = [kind.name for kind in ConnectionFailureKind if not _STATES.get(kind)]
if _MISSING:
    raise ValueError(f"connection failure kinds without a state word: {_MISSING}")

NOT_CONNECTED = "Not connected"

#: What a failure's `detail` says when it names the read that failed.
THE_ACCOUNT = "the account"


def failure_cause(failure: ConnectFailure) -> str:
    """What went wrong and what to do about it, without how to read again."""
    sentence = CONNECTION_FAILURE_SENTENCES[failure.kind]
    if failure.reply:
        sentence = f"{sentence} The exchange said: {failure.reply}"
    if failure.detail and failure.detail != THE_ACCOUNT:
        return f"{sentence} It stopped while reading {failure.detail}."
    return sentence


def state_words(failure: ConnectFailure) -> str:
    """What a failed read is, in a few words: "key refused"."""
    return kind_state_words(failure.kind)


def kind_state_words(kind: ConnectionFailureKind) -> str:
    """The same few words for a failure known by its kind alone."""
    return _STATES[kind]


def failure_state(failure: ConnectFailure) -> str:
    """The short state a surface that is not the message bar shows:
    "Not connected: key refused" (`BUG-181`)."""
    return f"{NOT_CONNECTED}: {state_words(failure)}"


#: A read that raised instead of answering: its text is behind Details…
#: (`BOT-169`), never in the sentence.
ACCOUNT_UNREADABLE = "The account could not be read."
#: The same, in a few words.
ACCOUNT_UNREADABLE_STATE = "the account could not be read"


#: The few words for a bot the host has not read yet (`BUG-281`): the host is not an exchange, and nothing is down.
HOST_NOT_READ_STATE = "the host has not read this bot yet"

_HOST_NOT_READ_SENTENCE = (
    "The host has not published this bot's exchange facts yet, so the tab has nothing to show. "
    "It was asked to read them: Retry in a moment."
)
_HOST_NOT_ASKED_SENTENCE = (
    "The host has not published this bot's exchange facts yet, and it could not be asked to read them "
    "while the link is down. Retry when the tab shows connected."
)


def host_not_read_cause(not_read: HostNotRead) -> str:
    """What the host has not done and what to do about it, with the host's own answer when it gave one."""
    if not not_read.host_said:
        return _HOST_NOT_ASKED_SENTENCE
    return f"{_HOST_NOT_READ_SENTENCE} The host said: {not_read.host_said}"
