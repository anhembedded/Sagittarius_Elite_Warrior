# BUG-280 — `test_starring_emits_but_does_not_close` failed once on `gate (Unit)` with `RuntimeError: Signal source has been deleted` raised from the bots screen

- **Reported:** 2026-12-14 (the author session of PR #763 read the first `gate (Unit)` run's artifact log; the owner asked for it to be recorded)
- **Severity:** 🟡 P2 — a red `gate (Unit)` on a pull request that does not touch the code; it passed on one re-run, so it costs a re-run and trust in the gate, and it may recur on any PR. No order, position or money is touched.
- **Status:** Open
- **Board:** One unit test of the symbol picker (`test_starring_emits_but_does_not_close`) failed once in 20,664 with `Signal source has been deleted` from the bots screen's `set_facts`, a Qt widget deleted in an earlier test still receiving a signal; the cause is not established and the re-run was green.
- **Context:** Gate stability → `tests/unit/support/ui_kit/symbol_picker/` (the failing test) and `src/modules/bots/ui/bots_screen/` (`detail_effects.py` → `bots_view_model.py` `set_facts`, the code that raised)
- **Environment:** GitHub Actions `gate (Unit)`, run 49294091941 on head `6c5241f40d71007dd21962d603c5e1a901f8a71b` of PR #763 (a change to `deploy/linux/sew-key`, its tests and docs only). Offscreen Qt. Local reproduction not attempted.

## Reproduction
Observed once; not reproduced. First attempt of run 49294091941: `gate (Unit)` red with 1 failure out of 20,664. After `rerun-failed-jobs` on the same head, `gate (Unit)` passed 20,664 and `gate (Rest)` passed 1,035 (3 skipped). No code changed between the two attempts. Not yet established: whether it fails on `master-warrior` (the base had no `gate` run to compare at the time), how often, and which earlier test leaves the widget behind.

## Symptom
From the author's reading of the artifact log (not the console):
```
FAILED tests/unit/support/ui_kit/symbol_picker/test_symbol_picker_overlay.py::test_starring_emits_but_does_not_close
RuntimeError: Signal source has been deleted
  src/modules/bots/ui/bots_screen/detail_effects.py
  -> src/modules/bots/ui/bots_screen/bots_view_model.py  set_facts
```
Expected: a symbol-picker test is isolated from the bots screen; no Qt object from another test receives a signal in it.

## Root cause
Not yet established. What the log shows: the exception is raised in the bots screen's code (`BotsViewModel.set_facts`, called from `detail_effects.py`), not in the symbol picker; the failing test only provided the moment a pending Qt event was processed. Suspected, not verified: an earlier test in the same xdist worker leaves a bots-screen view model or widget with a live connection after its `QObject` was deleted, and the event loop run by `qtbot` in this test delivers it. This is the pattern `.claude/rules/pitfalls/ui.md` describes for Qt objects that outlive a test; read it before diagnosing.

## Fix
Pending.

## Regression test
Pending: a test, or a guard, that fails for a bots-screen object connected to a signal whose source is deleted, and the symbol-picker test passing with the bots-screen tests run before it in the same worker.

## Verification
Not run.

## Suggested next steps
Find the first run where it fails: search recent `gate (Unit)` artifact logs for `Signal source has been deleted`; run `tests/unit/modules/bots/ui/bots_screen` followed by `tests/unit/support/ui_kit/symbol_picker` in one process, repeated, with `-p no:randomly` and with the same worker split as CI; read how `detail_effects.py` connects to the view model and whether `shutdown()` or the widget's `destroyed` signal disconnects it (`pitfalls/ui.md`). Do not skip or retry the test (`ci-rule.md` §3).

## Second occurrence and a local reproduction (2026-12-20, the author of PR #800, head `8abf13b`)
- `gate (Unit)` failed once with the same exception, blamed on `tests/unit/support/charting/test_chart_card.py::test_chart_card_ohlc_lookup_for_crosshair` (worker gw1; the artifact `ci-local-logs-Unit`, `RuntimeError: Signal source has been deleted` from `detail_effects.py` `refresh` → `bots_view_model.py` `set_facts`). The change under review touched no test of the chart card or the symbol picker.
- **Reproduced on `master-warrior` at `d84a3f6`, with none of that PR's files:** one process running `tests/unit/shell tests/unit/architecture tests/unit/modules/bots/ui tests/unit/presentation` printed this exception 8 times and blamed arbitrary architecture tests (the failed ones in that run: four `tests/unit/architecture` guards). The victim is whichever test next spins the Qt loop; the leak is a callback (`refresh_detail`, a presenter's timer or relay) of a bots-screen presenter whose view model was deleted with its view. So the cause is in the order of the tests and the presenter's teardown, not in the victim. Root cause and fix still pending.

