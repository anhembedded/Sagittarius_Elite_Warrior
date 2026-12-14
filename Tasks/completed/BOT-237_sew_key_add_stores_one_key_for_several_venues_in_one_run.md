# BOT-237 — `sew-key add` stores one key for several venues in one run

**Status:** ✅ Done (2026-12-14)
**Board:** `sudo sew-key add` can store one Spot-and-Futures key for both venues in one run: the operator types one name, several names or `all`, nothing defaults, and the run writes all venues or none ([decision](epics/EPIC-038_headless_operation/DECISION_2026-12-14_one_key_several_venues_in_one_run.md)).
**Source:** the owner, 2026-12-14, via the coordinator: *"Spot and Futures share one key at Binance, so why does the app separate them?"* then, after the explanation, *"Can you fix this spot for both?"* (translated from Vietnamese).
**Risk:** 🔴 — it handles real-money API keys: the failures to avoid are a key stored for a venue nobody named, one venue stored and the other not, a key in an argument, a log or a leftover file, and a looser file mode.
**Complexity:** M — one bash script's write path reshaped (stage, then commit with rollback), its prompt, tests and the runbook.
**Epic (optional):** [EPIC-038](../epics/EPIC-038_headless_operation/README.md)
**SPEC (optional):** [SPEC-015](../../Docs/SPEC/SPEC-015_run_the_bots_headless.md)
**Depends on:** None (changes [BOT-200](../completed/BOT-200_sew_key_adds_a_server_key_from_the_vps_command_line.md)'s script).

---

## 1. Context and problem
At `e061f95`, `deploy/linux/sew-key` → `cmd_add` stores a key for the one venue the operator types (decision D4 of the 2026-10-20 record). A Binance key that trades Spot and Futures is one key, so the owner runs the command twice and types key and secret twice (runbook §3).

## 2. Acceptance criteria
- [x] The venue prompt accepts one venue, several names separated by spaces, or `all` (every venue the key check listed); the stored venues are exactly those (`test_the_word_all_stores_the_key_for_every_venue_the_check_listed`, `test_several_venue_names_separated_by_spaces_store_each_of_them`, `test_all_stores_the_key_for_the_venues_listed_and_for_no_other`).
- [x] No silent default: an empty answer, a name the check did not list, `all` beside a name, or another separator refuses the whole answer, exit 2, nothing written (`test_an_empty_answer_never_defaults_to_both_venues`, `test_a_venue_the_check_did_not_list_refuses_the_whole_answer`, `test_all_cannot_be_mixed_with_a_name`).
- [x] `sew-key add <venue>` and typing one venue behave as before; with a venue on the command line `all` cannot widen it (`test_one_venue_name_still_stores_only_that_venue`, `test_naming_the_venue_on_the_command_line_keeps_the_add_to_that_venue`, and the unchanged `test_sew_key_add.py`).
- [x] The shadowing refusal applies per venue, names each shadowed venue and writes none (`test_a_shadowed_venue_refuses_the_whole_run_and_names_it`, `test_a_venue_shadowed_in_second_place_refuses_the_run_too`, `test_each_shadowed_venue_is_named_when_several_are_shadowed`).
- [x] All or nothing: a rename that fails for a later venue puts every earlier file back, or removes it when it was new; a credential path that is a directory refuses before any file is touched (`test_a_write_that_fails_for_the_second_venue_puts_the_first_back`, `test_a_failed_write_for_several_venues_removes_what_had_no_old_value`, `test_a_credential_path_that_is_a_directory_refuses_before_any_write`).
- [x] Same files, same modes (`0600` root mainnet; `0640` root:sew `sew.env`, both testnet venues in one rename), same atomic temp-and-rename, no key printed, in an argument or left in a temporary file (`test_the_testnet_pair_of_venues_is_written_into_sew_env_in_one_rename`, `nothing_leaked` and `leftovers()` in every new test).
- [x] The script's help text and runbook §3 describe the new prompt.

## 3. Design
[`DECISION_2026-12-14_one_key_several_venues_in_one_run.md`](../epics/EPIC-038_headless_operation/DECISION_2026-12-14_one_key_several_venues_in_one_run.md): the typed names stay the consent (D4 of the 2026-10-20 record guards consent, not count), and the write path becomes **stage every file, then commit in one pass with rollback** (`stage_venues`, `commit_plan`), which `add` and `remove` share, so a run for several venues is all or nothing. The service, the app, `--confirm-venue` and the dependencies are untouched; this is the install script only.

## 3a. Reuse
`None: no UI or application need`. The script's own `new_temp_beside`, `publish`, `shadowed_by`, `env_file_without` are reused; the one-pair restore of `write_mainnet_files` is generalised into `commit_plan`, not copied.

## 4. Changes, per file
| File | Change |
| :--- | :--- |
| `deploy/linux/sew-key` | `choose_venues` (one, several or `all`), `stage_*` and `commit_plan` replace `write_mainnet_files` / `write_env_file`; per-venue shadow check; header and prompt text |
| `tests/unit/scripts/test_sew_key_add_several_venues.py` | the new behaviours, each mutation-checked |
| `Docs/OPERATIONS/headless_runbook.md` | §3: the prompt, `all`, all-or-nothing |
| `Tasks/epics/EPIC-038_headless_operation/DECISION_2026-12-14_one_key_several_venues_in_one_run.md` | the follow-up decision |

## 5. Testing
Unit tier, the real script under bash in `tmp_path` with a stub for `key check` (`sew_key_world.py`). Shown red before the change (12 of the 17 new tests failed; the 5 that passed pin behaviour that must stay). Mutation checks, each turning exactly the named new test(s) red: `all` as the script's four venues instead of the listed ones; empty answer allowed; empty answer defaulting to `all`; any name accepted; `all` with a name; no de-duplication; `add <venue>` not narrowed; shadow checked for the first venue only; no rollback; no directory check.

## 6. Docs touched
`Docs/OPERATIONS/headless_runbook.md` §3. No `Docs/MODULES/` folder: the script is not a module.

## Implementation notes (written when done)
Decision: typed names stay the consent; the count is not the guard (decision D1-D5). The old rename-failure restore (one key beside one secret) became `commit_plan` for every file a run writes; `remove` uses it too, and its behaviour is unchanged (existing tests green). `read -p` prints its prompt only on a terminal, so the multi-venue hint is a separate `printf` line that tests can see.

Verified: `tests/unit/scripts/test_sew_key_add_several_venues.py`, `test_sew_key_add.py`, `test_sew_key_remove_list_and_guards.py` (52 passed) and `shellcheck -x` clean, at the branch head. Not verified: a real VPS (sudo hop, `chown root:sew`, systemd reading the credential files, a live key). The `-Full` gate is GitHub Actions' run on the PR head (cited in the PR).
