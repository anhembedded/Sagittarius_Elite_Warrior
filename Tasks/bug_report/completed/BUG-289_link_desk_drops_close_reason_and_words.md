# BUG-289 — `DeskLink` drops `LinkError.words` when logging a closed link

- **Reported:** 2026-12-27 (user in chat with desktop log from VPS Bots tab)
- **Severity:** 🟢 P3 — When the host's bridge closes a session with `BridgeRefusedError` (or any other `LinkError`), the desktop log records only the class name, hiding the refusal reason (`internal`, `bad_json`, `line_too_long`, etc.) and sentence needed to diagnose why the link ended and stayed closed.
- **Status:** ✅ Fixed (2026-12-27)
- **Board:** `DeskLink.on_closed` logged only `type(reason).__name__`, discarding `reason.words` and refusal codes; fixed in PR #810 by logging sanitized single-line bounded `reason.words` in `_close_detail`, `_refusal`, and `_reason_of`.
- **Context:** Remote VPS link → `src/support/wire/desk/desk_link.py` (`DeskLink.on_closed`)
- **Environment:** Windows desktop UI connected to VPS `42.96.2.248` (`sew.link/1`), commit `4110b820b`.

## Reproduction
1. Establish a `DeskLink` session to the bridge.
2. Receive a `refused` message (for example `{"type":"refused","reason":"internal","differs":[],"words":"the bridge failed on an unforeseen error"}`) or any `LinkError`.
3. **Expected:** `[link-desk] closed:` records the error class **and** its safe `words` (including `BridgeRefusedError.reason`).
4. **Actual:** `[link-desk] closed: BridgeRefusedError (1 calls unanswered)` — the reason and words are discarded.

Frequency: deterministic on every non-desktop close.

## Symptom
Desktop log at `2026-12-27 13:24:45,734`:

```text
2026-12-27 13:24:45,734 - App.LinkDesk - INFO - [link-desk] closed: BridgeRefusedError (1 calls unanswered)
```

VPS `sshd` logged `Dec 27 13:24:40 nathan-vps sshd[634757]: Received disconnect from 123.21.93.233 port 64966:11: Disconnected by application`, and because `BridgeRefusedError.retriable` is intentionally `False` (pinned by `test_a_refusal_after_the_welcome_is_not_retried`), the link stayed disconnected until restart (~5 h 18 m later). The log could not distinguish `internal` from `bad_json`, `line_too_long`, or another refusal code.

Note: this bug fixes diagnostic logging only; it does **not** change `BridgeRefusedError.retriable`.

## Root cause
At commit `4110b820b`, `DeskLink.on_closed` (`src/support/wire/desk/desk_link.py:202-206`) formats only `type(reason).__name__` instead of including `reason.words`. Per `src/support/wire/desk/contracts/link_errors.py:1-7`, `LinkError.words` is the safe operator-facing sentence (never a secret, key, or raw library exception text), and `BridgeRefusedError.__init__` (`link_errors.py:72-74`) embeds `reason` inside `words` (`"the host's bridge ended the session ({reason}): {words}"`).

## Fix
In `src/support/wire/desk/desk_link.py` (`DeskLink.on_closed`):
- Format `detail = "desktop" if reason is None else f"{type(reason).__name__}: {reason.words}"` while keeping the existing log template `"[link-desk] closed: %s (%d calls unanswered)"` (no template catalogue churn).

## Regression test
`tests/unit/support/wire/desk/test_desk_link.py::test_a_bridge_refusal_logs_its_reason_and_words_on_close` — failed red before fix (`AssertionError: assert '(internal)' in '[link-desk] closed: BridgeRefusedError (0 calls unanswered)'`); passes after.

## Verification
- Red before fix: `pytest tests/unit/support/wire/desk/test_desk_link.py -k "bridge_refusal_logs" -q` → `1 failed, 14 deselected in 1.00s` (`AssertionError: assert '(internal)' in '[link-desk] closed: BridgeRefusedError (0 calls unanswered)'`).
- Green after fix with positive log proof (`-o log_cli=true --log-cli-level=INFO`): `pytest tests/unit/support/wire/desk/ tests/unit/support/log_view/test_the_log_template_catalogue_is_current.py tests/unit/architecture/test_god_files_only_shrink.py tests/unit/test_task_board_is_consistent.py -q` → `116 passed in 17.75s`. Logged `INFO App.LinkDesk:desk_link.py:207 [link-desk] closed: VersionDifferenceError: ...` and `LinkLostError: ...` and `desktop (0 calls unanswered)` with the existing template unchanged.
- `ruff check` and `ruff format --check` clean on touched files.
- Merged via PR #810 (`c80d0f9ec`): Round-2 independent review `Verdict: PASS` (111 Check IDs, 0 Blocking, 0 Should-fix; Round-1 finding on newline/control-char sanitization and `reason` bounding fixed in `4247a409d`); GitHub Actions `ci-local.ps1 -Full` run `52108610356` PASS (coverage `98%`).
