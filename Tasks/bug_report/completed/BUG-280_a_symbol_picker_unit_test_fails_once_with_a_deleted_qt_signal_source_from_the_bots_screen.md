# BUG-280 — `test_starring_emits_but_does_not_close` failed once on `gate (Unit)` with `RuntimeError: Signal source has been deleted` raised from the bots screen

- **Reported:** 2026-12-14 (the author session of PR #763 read the first `gate (Unit)` run's artifact log; the owner asked for it to be recorded)
- **Severity:** 🟡 P2 — a red `gate (Unit)` on a pull request that does not touch the code; it passed on one re-run, so it costs a re-run and trust in the gate, and it may recur on any PR. No order, position or money is touched.
- **Status:** Fixed (2026-12-21, PR #806, merge commit `9d3c7e348`)
- **Board:** Fixed in PR #806 (`9d3c7e348`): `FencedReads` outlived `BotsView`/`BotsViewModel` without disconnecting subscribers and `open_screen` never wired `view.destroyed` to `presenter.shutdown()`; guarded `BotsPresenter._on_read_answered` and `_refresh_detail` with `self._closed`, made `FencedReads.drop_all()` idempotent and disconnect `answered`/`failed`, guarded deleted paint sources in `ChartFpsMeter.dispose()`, and wired `view.destroyed -> presenter.shutdown` in `open_screen`.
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
`FencedReads` (`UiThreadRelay`) has no Qt parent and outlives `BotsView`/`BotsViewModel`. In unit tests, `bots_screen_fixtures.open_screen` never connected `view.destroyed` to `presenter.shutdown()`. In addition, `BotsPresenter._on_read_answered` and `_refresh_detail` did not check `self._closed`, and sibling subscribers on `self._reads.answered`/`self._reads.failed` (`BotVenues`, `BotsFailures`, `ExchangeCheck`, `PlanRiskCheck`, `RunFactsCheck`) remained connected after `shutdown()`. Any queued read answer or timer firing after `view`/`model` deletion raised `RuntimeError: Signal source has been deleted` inside whichever unrelated test next spun the Qt event loop (observed on PRs #763, #800, and #805). Sequence diagrams live on PR #806.

## Fix
Merged in PR #806 (`9d3c7e348`):
- `src/modules/bots/ui/bots_screen/bots_presenter.py`: guarded `_on_read_answered` and `_refresh_detail` with `self._closed` (initialized before the `_refresh_detail` lambda; file remains at 400 lines).
- `src/modules/bots/ui/bots_screen/fenced_reads.py`: made `FencedReads.drop_all()` idempotent (`if self._dropped: return`) and disconnected both `self.answered` and `self.failed` (`with suppress(RuntimeError, TypeError)`).
- `src/support/charting/chart_card/fps_meter.py`: guarded `source.removeEventFilter(self)` with `with suppress(RuntimeError)` so `view.destroyed -> presenter.shutdown() -> self._charts.close()` does not fail when Qt deletes child paint-source widgets before emitting `view.destroyed`.
- `tests/unit/modules/bots/ui/bots_screen/bots_screen_fixtures.py`: connected `view.destroyed.connect(presenter.shutdown)` in `open_screen`.

## Regression test
- `tests/unit/modules/bots/ui/bots_screen/test_bots_presenter_teardown.py`: tests read answer and `_refresh_detail` after `shutdown()`, and `test_destroying_view_shuts_down_presenter_and_disconnects_reads` verifies `view.destroyed -> presenter.shutdown` disconnects `LIST`, `VENUES`, and `failed(FILLS)`.
- `tests/unit/support/charting/test_fps_meter.py`: `test_dispose_ignores_a_deleted_paint_source`.

## Verification
- GitHub Actions run `50820888159` on PR #806 head `e7ae7ef20211fd4caa63a3ef2069d0f3add44dbc`: `gate (Unit)` (`RESULT: PASS`, `FAILED_STEPS: none`), `gate (Rest)` (`RESULT: PASS`, `FAILED_STEPS: none`), `ci-local.ps1 -Full` (`SUCCESS`), `commit-lint` (`SUCCESS`), `CodeQL` (`SUCCESS`).
- Independent review Rounds 1–3 completed with `Verdict: PASS` on PR #806 (`#issuecomment-7915212160`).

## Suggested next steps
Find the first run where it fails: search recent `gate (Unit)` artifact logs for `Signal source has been deleted`; run `tests/unit/modules/bots/ui/bots_screen` followed by `tests/unit/support/ui_kit/symbol_picker` in one process, repeated, with `-p no:randomly` and with the same worker split as CI; read how `detail_effects.py` connects to the view model and whether `shutdown()` or the widget's `destroyed` signal disconnects it (`pitfalls/ui.md`). Do not skip or retry the test (`ci-rule.md` §3).

## Second occurrence and a local reproduction (2026-12-20, the author of PR #800, head `8abf13b`)
- `gate (Unit)` failed once with the same exception, blamed on `tests/unit/support/charting/test_chart_card.py::test_chart_card_ohlc_lookup_for_crosshair` (worker gw1; the artifact `ci-local-logs-Unit`, `RuntimeError: Signal source has been deleted` from `detail_effects.py` `refresh` → `bots_view_model.py` `set_facts`). The change under review touched no test of the chart card or the symbol picker.
- **Reproduced on `master-warrior` at `d84a3f6`, with none of that PR's files:** one process running `tests/unit/shell tests/unit/architecture tests/unit/modules/bots/ui tests/unit/presentation` printed this exception 8 times and blamed arbitrary architecture tests (the failed ones in that run: four `tests/unit/architecture` guards). The victim is whichever test next spins the Qt loop; the leak is a callback (`refresh_detail`, a presenter's timer or relay) of a bots-screen presenter whose view model was deleted with its view. So the cause is in the order of the tests and the presenter's teardown, not in the victim. Root cause and fix still pending.

