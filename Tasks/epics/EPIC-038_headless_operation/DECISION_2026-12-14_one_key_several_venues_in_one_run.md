# ADR — `sew-key add` stores one key for several venues in one run, when the operator names them

**Epic:** [EPIC-038](README.md)
**Date:** 2026-12-14
**Status:** Accepted
**Decided by:** 🤖 Default, owner may veto (ONBOARDING §7), settling a request of the owner on 2026-12-14: *"Spot and Futures share one key at Binance, so why does the app separate them?"* and, after the explanation, *"Can you fix this spot for both?"* (translated from Vietnamese). A veto reverts to one venue per run.
**Supersedes / superseded by (optional):** narrows decision D4 of [the 2026-10-20 record](DECISION_2026-10-20_server_keys_by_root_script.md); every other decision of it (D1-D3, D5-D7) stands.

| Label | Meaning |
| :--- | :--- |
| ✅ Established | confirmed on the real code tree at the commit §1 names |
| 🟢 User decision | decided by the user; quoted verbatim, then translated |
| 🤖 Default, owner may veto | an owner question settled on its recommendation under ONBOARDING §7: its Constitution check shows every invariant passes; reverted if the owner vetoes |

## 1. Context
Read at `e061f95`. ✅ `deploy/linux/sew-key` → `cmd_add` pipes the key to `key check`, which lists the venues the key may be stored for (a Binance key that trades both markets lists `spot_mainnet futures_mainnet`), then asks the operator to type **one** venue and writes that venue's two files. ✅ D4 of the 2026-10-20 record made that typed venue the consent ("the same consent as `--confirm-venue`") and said *"a key for both mainnet venues is stored for the one typed"*. The owner's key is one key at Binance for Spot and Futures, so he must run the command twice and type the key twice.

D4 was a guard on **consent**, not on **count**: the operator must say, in words, where real money keys go. Nothing in D4, or in the reason it gives, needs the count to be one: typing two names, or the word `all`, is the same explicit act. ✅ The app's runtime treatment of venues, `--confirm-venue` (O8) and what the service reads are untouched: this is the install script only.

## 2. Decisions
| # | Decision | Status | Decided by | Consequence |
| :-- | :--- | :--- | :--- | :--- |
| D1 | **The venue prompt accepts one venue, several venue names separated by spaces, or the word `all`.** `all` means every venue the key check listed, not the four the script knows. | Accepted | 🤖 Default, owner may veto | One run stores a Spot-and-Futures key for both. The operator still types the choice; there is no default and an empty answer writes nothing. |
| D2 | **A name the check did not list, a name with `all`, an empty answer or any other separator refuses the whole answer** (exit 2, nothing written). A venue named twice is stored once. | Accepted | 🤖 Default, owner may veto | A typo cannot store a key for a venue the check did not accept, and cannot silently store fewer venues than asked. |
| D3 | **The run is all or nothing.** Every venue is checked for a shadowing environment variable and for a credential path that is a directory before any file is touched; every file is staged as a temporary file beside its target, then renamed in one pass that puts every file already renamed back (or removes it, if it was new) when one rename fails. | Accepted | 🤖 Default, owner may veto | No state where Spot holds the new key and Futures the old one, and none where a key sits beside an old secret. The refusal names each shadowed venue. |
| D4 | **`sew-key add <venue>` keeps meaning that one venue.** With a venue on the command line the prompt can only name that venue, and `all` means it. | Accepted | 🤖 Default, owner may veto | Today's one-venue form, scripted or typed, behaves as before. |
| D5 | **The files, modes, atomic rename, the key's route (stdin and builtins only) and `remove`/`list` are unchanged.** Mainnet files stay `0600` root; testnet venues are written to `sew.env` in one rename, `0640` root:sew. | Accepted | 🤖 Default, owner may veto | The change is the choice and the commit pass; no write is looser than before. |

## 2a. Constitution check (a default decision only)
| Invariant | Passes? | Evidence |
| :--- | :--- | :--- |
| P1 Mechanism over memory | ✅ | the consent is code: `choose_venues` refuses an empty answer, an unlisted name and `all` beside a name; `test_sew_key_add_several_venues.py` pins each, and each was mutation-checked (tests red when the line is changed) |
| P2 Verify, don't restate | ✅ | the allowed names are read from the check's JSON, never from the typed text or a constant; the script's own known-venue list still validates them first |
| P3 A copy drifts | ✅ | one staging and commit mechanism (`stage_venues`, `commit_plan`) serves `add` and `remove`; the old per-venue writer is gone, not duplicated |
| P4 Green proves only what was tested | ✅ | proven under bash against a temp directory with a stub check; the real sudo hop, `chown root:sew`, systemd reading the files and a live key stay unproven, as in BOT-200 |
| P5 Apply before you invent | ✅ | write-temp-then-rename and the backup-and-restore of the old pair already existed; the pass applies them across files (a staged change set committed with rollback) |
| P6 Fix the mechanism | ✅ | the old rename-failure restore lived in one function for one pair; it is now the one commit pass for every file a run writes |
| P7 Seam now, variant later | ✅ | a further store is another `stage_*` function; the commit pass is unchanged |
| P8 Ratchets only fall | ✅ | no test was weakened or removed; the one assertion on the restore message still reads the phrase "old key was put back"; no baseline grew |
| P9 Decide alone | ✅ | a coordinator-assigned task on the owner's stated wish; no owner question is open |
| P10 Pyramid and units | ✅ | unit tier, the script run for real under bash, no network |
| P11 Prompt-grade artifacts | ✅ | the script header, its prompt line and the runbook §3 say what to type |
| Reversible; no real money behaviour, dependency, setting, Engine, user data or secret | ✅ | reverting is restoring the one-name prompt. It stores real-money keys, as `sew-key` always did, but changes no trading behaviour, no dependency, setting or Engine file, and the operator's explicit typed choice remains the consent |

## 3. Alternatives considered
| Alternative | Why it lost |
| :--- | :--- |
| Store for every listed venue without asking (a silent "both") | Removes the typed consent D4 exists for; a key that was meant for one venue would reach the other without the operator ever saying so. The owner's request was to avoid typing twice, not to avoid choosing. |
| Ask a yes/no question "store for both?" | An answer of `y` names no venue; a habit of pressing `y` is the failure D4 guards. Typing the names (or the explicit word `all`) is as short and says what is stored. |
| Keep one venue per run and loop the command in the shell | The key is typed again for each run, which is the owner's complaint, and a shell loop would hold the key in a variable outside the script's care. |
| Accept a comma list too (`spot_mainnet,futures_mainnet`) | A second separator is a second way to mistype; the prompt offers spaces and `all`, and everything else is refused with the whole answer. |
| Write venue after venue and roll back on failure | A signal or a crash between the writes leaves one venue stored; staging every file before the first rename leaves the targets untouched until the pass. |

## 4. Open questions
None.

## 5. Implementation evidence
| Decision | Delivery task | State | Evidence |
| :--- | :--- | :--- | :--- |
| D1-D5 | [BOT-237](../../completed/BOT-237_sew_key_add_stores_one_key_for_several_venues_in_one_run.md) | Verified in unit tests; not on a real VPS | `tests/unit/scripts/test_sew_key_add_several_venues.py`, `tests/unit/scripts/test_sew_key_add.py`, `tests/unit/scripts/test_sew_key_remove_list_and_guards.py` |
