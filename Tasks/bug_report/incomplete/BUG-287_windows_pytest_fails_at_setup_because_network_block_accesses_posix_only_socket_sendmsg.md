# BUG-287 — Every unit test on Windows fails at setup because `network_block.install()` reads POSIX-only `socket.socket.sendmsg`

- **Reported:** 2026-12-21 (observed locally while running pytest without `--noconftest` on Windows)
- **Severity:** 🟡 P2 — local unit tests on Windows cannot run with `tests/unit/conftest.py`, forcing `--noconftest` which drops shared fixtures (e.g. `tab` in `tests/unit/shell/vps_link/`) and bypasses the local network guard. Linux CI is unaffected.
- **Status:** Open
- **Board:** Every unit test run on Windows without `--noconftest` fails at setup with `AttributeError: type object 'socket' has no attribute 'sendmsg'` in `tests/unit/network_block.py:98`; guarding `sendmsg` when absent fixes local Windows runs while keeping Linux CI enforcement unchanged.
- **Context:** Test harness → `tests/unit/network_block.py` and `tests/unit/test_unit_tests_never_reach_the_network.py`
- **Environment:** Windows 11, Python 3.12 (`.venv`), `pytest` without `--noconftest`.

## Reproduction
Run from the repository root on Windows with `PYTHONPATH` set to the parent directory:
```powershell
$env:PYTHONPATH=(Split-Path -Parent (Get-Location))
.venv\Scripts\python.exe -m pytest tests/unit/test_unit_tests_never_reach_the_network.py -q
```
All 25 tests error at setup.

## Symptom
```text
tests\unit\conftest.py:35: in _block_non_loopback_connections
    network_block.install(monkeypatch)
tests\unit\network_block.py:98: AttributeError
E   AttributeError: type object 'socket' has no attribute 'sendmsg'
```
Expected: unit tests run on Windows with `conftest.py` and the network guard active for all socket operations Windows provides.

## Root cause
`socket.socket.sendmsg` is POSIX-only and does not exist on Windows. At `9d3c7e348`, `tests/unit/network_block.py:98,146` accessed and monkeypatched `socket.socket.sendmsg` unconditionally, and `tests/unit/test_unit_tests_never_reach_the_network.py:115` called `sock.sendmsg(...)` without checking platform support.

## Fix
- `tests/unit/network_block.py`: read `real_sendmsg = getattr(socket.socket, "sendmsg", None)` and only patch `socket.socket.sendmsg` when `real_sendmsg is not None`.
- `tests/unit/test_unit_tests_never_reach_the_network.py`: mark `test_an_addressed_sendmsg_to_a_non_loopback_address_is_refused` with `@pytest.mark.skipif(not hasattr(socket.socket, "sendmsg"), reason="socket.socket.sendmsg is POSIX-only (not available on Windows)")`.

## Regression test
- `tests/unit/test_unit_tests_never_reach_the_network.py` runs without `--noconftest` on Windows (24 passed, 1 skipped on Windows; 25 passed on POSIX/Linux).

## Verification
Verified locally on Windows without `--noconftest` after the fix (see PR).
