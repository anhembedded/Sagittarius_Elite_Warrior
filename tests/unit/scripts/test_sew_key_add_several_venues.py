"""`BOT-237` — `sew-key add` stores one key for several venues in one run, when the operator names them.

Decision: `Tasks/epics/EPIC-038_headless_operation/DECISION_2026-12-14_one_key_several_venues_in_one_run.md`.
See `sew_key_world.py` for the setup.

Retire when: `sew-key` is replaced by a command inside the app (the app writes no systemd credential today, D1 of
the 2026-10-20 record).
"""

from __future__ import annotations

import os
from pathlib import Path

from Sagittarius_Elite_Warrior.tests.unit.scripts.service_files_world import (
    require_tool,
)
from Sagittarius_Elite_Warrior.tests.unit.scripts.sew_key_world import (
    KEY,
    OLD_KEY,
    OLD_SECRET,
    SCRIPT,
    SECRET,
    World,
    accepted,
    mode_of,
    nothing_leaked,
    typed,
)

BOTH_MAINNET = accepted("spot_mainnet", "futures_mainnet")
BOTH_TESTNET = accepted("spot_testnet", "futures_testnet")
VENUES = ("spot_mainnet", "futures_mainnet")


def _stored(world: World, venue: str) -> bool:
    return (
        world.mainnet(venue, "key").exists() or world.mainnet(venue, "secret").exists()
    )


def _assert_both_hold_the_new_pair(world: World) -> None:
    for venue in VENUES:
        key_file = world.mainnet(venue, "key")
        secret_file = world.mainnet(venue, "secret")
        assert key_file.read_text(encoding="utf-8") == KEY
        assert secret_file.read_text(encoding="utf-8") == SECRET
        assert mode_of(key_file) == mode_of(secret_file) == 0o600


def _assert_the_old_pairs_are_untouched(world: World) -> None:
    for venue in VENUES:
        assert world.mainnet(venue, "key").read_text(encoding="utf-8") == OLD_KEY, venue
        assert (
            world.mainnet(venue, "secret").read_text(encoding="utf-8") == OLD_SECRET
        ), venue


def _failing_mv(tmp_path: Path, pattern: str) -> str:
    """A PATH whose `mv` fails for a target matching `pattern`, and is the real one otherwise."""
    shim = tmp_path / "failing-mv"
    shim.mkdir()
    mv = shim / "mv"
    mv.write_text(
        f'#!/bin/sh\ncase "$*" in {pattern}) exit 1;; esac\nexec {require_tool("mv")} "$@"\n',
        encoding="utf-8",
    )
    mv.chmod(0o755)
    return f"{shim}:{os.environ['PATH']}"


def test_the_word_all_stores_the_key_for_every_venue_the_check_listed(
    world: World,
) -> None:
    run = world.run("add", answers=typed("all"), check=BOTH_MAINNET)

    assert run.code == 0, run.err
    _assert_both_hold_the_new_pair(world)
    assert world.leftovers() == []
    nothing_leaked(run)


def test_several_venue_names_separated_by_spaces_store_each_of_them(
    world: World,
) -> None:
    run = world.run(
        "add", answers=typed("futures_mainnet   spot_mainnet"), check=BOTH_MAINNET
    )

    assert run.code == 0, run.err
    _assert_both_hold_the_new_pair(world)
    assert "spot_mainnet" in run.out and "futures_mainnet" in run.out
    nothing_leaked(run)


def test_all_stores_the_key_for_the_venues_listed_and_for_no_other(
    world: World,
) -> None:
    """The check listed one venue: `all` means that one, not the four the script knows."""
    run = world.run("add", answers=typed("all"), check=accepted("futures_mainnet"))

    assert run.code == 0, run.err
    assert _stored(world, "futures_mainnet")
    assert not _stored(world, "spot_mainnet")


def test_one_venue_name_still_stores_only_that_venue(world: World) -> None:
    """Today's behaviour, unchanged: a key for both venues is stored for the one typed."""
    run = world.run("add", answers=typed("spot_mainnet"), check=BOTH_MAINNET)

    assert run.code == 0, run.err
    assert _stored(world, "spot_mainnet")
    assert not _stored(world, "futures_mainnet")


def test_naming_the_venue_on_the_command_line_keeps_the_add_to_that_venue(
    world: World,
) -> None:
    """`sew-key add <venue>` is the one-venue form: typing `all` there cannot widen it."""
    run = world.run("add", "futures_mainnet", answers=typed("all"), check=BOTH_MAINNET)

    assert run.code == 0, run.err
    assert _stored(world, "futures_mainnet")
    assert not _stored(world, "spot_mainnet")


def test_an_empty_answer_never_defaults_to_both_venues(world: World) -> None:
    for answer in ("", "   "):
        run = world.run("add", answers=typed(answer), check=BOTH_MAINNET)

        assert run.code == 2, run.err
        assert "nothing was written" in run.err
        assert not _stored(world, "spot_mainnet")
        assert not _stored(world, "futures_mainnet")


def test_a_venue_the_check_did_not_list_refuses_the_whole_answer(world: World) -> None:
    world.seed_mainnet("spot_mainnet")

    for answer in (
        "spot_mainnet futures_testnet",  # a real venue, but not one this key is for
        "spot_mainnet spot_mainet",  # a typo beside a good name
        "spot_mainnet,futures_mainnet",  # a separator the prompt does not offer
    ):
        run = world.run("add", answers=typed(answer), check=BOTH_MAINNET)

        assert run.code == 2, answer
        assert "does not match" in run.err, answer
        assert "nothing was written" in run.err, answer
        assert not _stored(world, "futures_mainnet"), answer
        assert (
            world.mainnet("spot_mainnet", "key").read_text(encoding="utf-8") == OLD_KEY
        ), answer
    assert world.leftovers() == []


def test_all_cannot_be_mixed_with_a_name(world: World) -> None:
    run = world.run("add", answers=typed("all spot_mainnet"), check=BOTH_MAINNET)

    assert run.code == 2, run.err
    assert "does not match" in run.err
    assert not _stored(world, "spot_mainnet")
    assert not _stored(world, "futures_mainnet")


def test_a_venue_named_twice_is_stored_once(world: World) -> None:
    run = world.run(
        "add",
        answers=typed("spot_testnet spot_testnet"),
        check=BOTH_TESTNET,
    )

    assert run.code == 0, run.err
    lines = world.env_file.read_text(encoding="utf-8").splitlines()
    assert sorted(lines) == [
        f"BINANCE_SPOT_TESTNET_API_KEY={KEY}",
        f"BINANCE_SPOT_TESTNET_API_SECRET={SECRET}",
    ]
    assert run.out.count("spot_testnet: key and secret written") == 1


def test_the_prompt_lists_the_venues_and_offers_all_only_when_there_are_several(
    world: World,
) -> None:
    several = world.run("add", answers=typed("all"), check=BOTH_MAINNET)
    single = world.run("add", answers=typed("futures_mainnet"))

    assert "(type: all)" in several.err
    assert "spot_mainnet futures_mainnet" in several.err
    assert "MAINNET" in several.err
    assert "(type: all)" not in single.err


def test_a_shadowed_venue_refuses_the_whole_run_and_names_it(world: World) -> None:
    """Per venue: the spot variable is set, the futures one is not; neither pair may be written."""
    world.seed_mainnet("futures_mainnet")
    world.env_file.write_text(
        "BINANCE_SPOT_MAINNET_API_KEY=SHADOWKEY\n", encoding="utf-8"
    )

    run = world.run("add", answers=typed("all"), check=BOTH_MAINNET)

    assert run.code == 2, run.err
    assert "spot_mainnet" in run.err
    assert "environment variable" in run.err
    assert str(world.env_file) in run.err
    assert "nothing was written" in run.err
    assert (
        world.mainnet("futures_mainnet", "key").read_text(encoding="utf-8") == OLD_KEY
    )
    assert not _stored(world, "spot_mainnet")
    assert world.leftovers() == []
    nothing_leaked(run)


def test_a_venue_shadowed_in_second_place_refuses_the_run_too(world: World) -> None:
    world.env_file.write_text(
        "BINANCE_FUTURES_MAINNET_API_KEY=SHADOWKEY\n", encoding="utf-8"
    )

    run = world.run(
        "add", answers=typed("spot_mainnet futures_mainnet"), check=BOTH_MAINNET
    )

    assert run.code == 2, run.err
    assert "futures_mainnet" in run.err
    assert not _stored(world, "spot_mainnet")
    assert not _stored(world, "futures_mainnet")


def test_each_shadowed_venue_is_named_when_several_are_shadowed(world: World) -> None:
    world.env_file.write_text(
        "BINANCE_SPOT_MAINNET_API_KEY=A\nBINANCE_FUTURES_MAINNET_API_SECRET=B\n",
        encoding="utf-8",
    )

    run = world.run("add", answers=typed("all"), check=BOTH_MAINNET)

    assert run.code == 2, run.err
    assert "spot_mainnet" in run.err and "futures_mainnet" in run.err


def test_a_write_that_fails_for_the_second_venue_puts_the_first_back(
    world: World, tmp_path: Path
) -> None:
    """All or nothing: the first venue's two files were already renamed when the second failed."""
    world.seed_mainnet("futures_mainnet")
    world.seed_mainnet("spot_mainnet")
    path = _failing_mv(tmp_path, "*spot_mainnet_api_secret")

    run = world.run(
        "add",
        answers=typed("futures_mainnet spot_mainnet"),
        check=BOTH_MAINNET,
        path=path,
    )

    assert run.code == 1, run.err
    assert "spot_mainnet_api_secret" in run.err
    assert "put back" in run.err
    _assert_the_old_pairs_are_untouched(world)
    assert world.leftovers() == []
    nothing_leaked(run)


def test_a_failed_write_for_several_venues_removes_what_had_no_old_value(
    world: World, tmp_path: Path
) -> None:
    path = _failing_mv(tmp_path, "*spot_mainnet_api_secret")

    run = world.run(
        "add",
        answers=typed("futures_mainnet spot_mainnet"),
        check=BOTH_MAINNET,
        path=path,
    )

    assert run.code == 1, run.err
    assert not _stored(world, "futures_mainnet")
    assert not _stored(world, "spot_mainnet")
    assert world.leftovers() == []


def test_a_credential_path_that_is_a_directory_refuses_before_any_write(
    world: World,
) -> None:
    world.seed_mainnet("futures_mainnet")
    world.mainnet("spot_mainnet", "key").mkdir()

    run = world.run(
        "add", answers=typed("futures_mainnet spot_mainnet"), check=BOTH_MAINNET
    )

    assert run.code == 2, run.err
    assert "nothing was changed" in run.err
    assert (
        world.mainnet("futures_mainnet", "key").read_text(encoding="utf-8") == OLD_KEY
    )
    assert world.leftovers() == []


def test_the_testnet_pair_of_venues_is_written_into_sew_env_in_one_rename(
    world: World,
) -> None:
    world.env_file.write_text(
        "# kept\n"
        "BINANCE_SPOT_TESTNET_API_KEY=OLDSPOT\n"
        "SOMETHING_ELSE=1\n"
        "BINANCE_FUTURES_TESTNET_API_SECRET=OLDFUTURES\n",
        encoding="utf-8",
    )
    world.env_file.chmod(0o640)

    run = world.run("add", answers=typed("all"), check=BOTH_TESTNET)

    assert run.code == 0, run.err
    lines = world.env_file.read_text(encoding="utf-8").splitlines()
    assert lines[:2] == ["# kept", "SOMETHING_ELSE=1"]
    assert sorted(lines[2:]) == sorted(
        [
            f"BINANCE_SPOT_TESTNET_API_KEY={KEY}",
            f"BINANCE_SPOT_TESTNET_API_SECRET={SECRET}",
            f"BINANCE_FUTURES_TESTNET_API_KEY={KEY}",
            f"BINANCE_FUTURES_TESTNET_API_SECRET={SECRET}",
        ]
    )
    assert mode_of(world.env_file) == 0o640
    assert world.leftovers() == []
    nothing_leaked(run)


def test_the_script_documents_all_in_its_help_and_its_usage() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    header = text.split("set -euo pipefail")[0]

    assert "all" in header and "several" in header
    assert "usage: sew-key add [venue]" in text
