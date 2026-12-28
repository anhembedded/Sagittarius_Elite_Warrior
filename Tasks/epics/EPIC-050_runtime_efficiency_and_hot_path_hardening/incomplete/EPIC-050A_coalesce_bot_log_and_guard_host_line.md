# EPIC-050A — Coalesce `BotLogPanel` renders and guard `HostLineBar` no-op refreshes

**Status:** 🔵 Backlog
**Task type:** Execution
**Reasoning demand:** Low — both fixes are local, deterministic UI optimizations with clear existing tests.
**Readiness:** Ready — all seven DoR gates satisfied at commit `e1031b44c`.
**Source:** Owner request (2026-12-29): *"Check thêm phần UI nữa đi."* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "Check the UI part too." / "Create one epic task for everything you discovered."
**Risk:** 🟢 — UI rendering only; no trading, wire, or persistence changes.
**Complexity:** S — bounded edits across `remote_bot_log_feed.py`, `bots_view_model.py`, `bot_activity_panels.py`, and `host_line_bar.py`.
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
At commit `e1031b44c`, two Bots/VPS UI hot paths perform redundant widget work on normal operation:
1. `RemoteBotLogFeed._answered()` emits one `line` signal per log line in a chunk, each calling `BotsViewModel.append_log_line()`, which emits `log_changed`, causing `BotLogPanel._show_log()` to re-filter `self._log` and call `self.setPlainText(...)` + `moveCursor(End)` once per line (100 rebuilds for a 100-line chunk, resetting scroll position even if the user scrolled up).
2. `HostLineBar.draw_line()` runs every `REFRESH_MS = 1000` and unconditionally calls `NoticeBar.show_notice()` (re-painting label tone palette, reloading standard icon pixmap, setting accessible name and text) and emits `line_drawn` (calling two lambdas in `vps_backend.py`) even when `(kind, line.text, line.ok)` did not change.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Burst log chunks rebuild the entire `BotLogPanel` text document once per line and yank scroll to bottom. | `RemoteBotLogFeed._answered` emits inside a `for` loop without a batch method; `BotLogPanel._show_log` always calls `setPlainText` and `moveCursor(End)`. |
| PRB-2 | `HostLineBar` repaints and re-emits `line_drawn` every 1 s even while host status text and severity are identical. | `HostLineBar.draw_line()` lacks a previous-state comparison before calling `show_notice` and `line_drawn.emit`. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/bots/ui/bots_screen/remote_bot_log_feed.py` | `RemoteBotLogFeed._answered` (`#L112-L120`) | Authoritative | `e1031b44c` |
| `src/modules/bots/ui/bots_screen/bots_view_model.py` | `BotsViewModel.append_log_line`, `selected_log` (`#L259-L283`) | Authoritative | `e1031b44c` |
| `src/modules/bots/ui/bots_screen/bot_activity_panels.py` | `BotLogPanel._show_log` (`#L135-L150`) | Authoritative | `e1031b44c` |
| `src/modules/bots/ui/bots_screen/host_line_bar.py` | `HostLineBar.draw_line` (`#L44-L50`) | Authoritative | `e1031b44c` |
| `src/modules/bots/ui/bots_screen/vps_backend.py` | `follow_host_line` (`#L126-L135`) | Reference | `e1031b44c` |

### 1.4 Scope
- **In scope:** Batch-append support for `RemoteBotLogFeed` -> `BotsViewModel` -> `BotLogPanel`; scroll preservation when scrollbar is not at bottom; change guard in `HostLineBar.draw_line()`; focused unit tests.
- **Out of scope:** Changing `POLL_MS = 2000`, `REFRESH_MS = 1000`, `LOG_LIMIT`, or `NoticeBar` internals.
- **Invariants to preserve:** Keep `append_log_line(str)` working for single-line callers; keep `line_drawn` emitted on first draw and whenever `kind`, `line.text`, or `line.ok` changes; keep `QPalette`-based tones (no `setStyleSheet`).

## 2. Acceptance criteria
- [ ] 1. Delivering a chunk of 100 lines from `RemoteBotLogFeed._answered` emits `BotsViewModel.log_changed` exactly once (not 100 times).
- [ ] 2. `BotLogPanel._show_log` preserves vertical scrollbar position when the user is scrolled up (not at bottom), and stays pinned to bottom when already at bottom or on initial display.
- [ ] 3. Calling `HostLineBar.draw_line()` twice with identical `(ok, text)` calls `show_notice()` and emits `line_drawn` only once; changing either `ok` or `text` triggers both again.
- [ ] 4. Existing Bots UI unit tests pass unchanged, plus `ruff check` and `ruff format --check`.

## 3a. Reuse
Checked `.claude/rules/capabilities.md` — no new widget or dialog is needed; reuses existing `NoticeBar`, `BotsViewModel`, and `BotLogPanel`.

## 4. Approach

### 4.1 Selected solution
- **Solution:** Add `BotsViewModel.append_log_lines(lines: Sequence[str])` (single `log_changed` emission if any line mentions `selected.bot_id`). On `RemoteBotLogFeed`, add `lines = Signal(object)`, connect `self.lines.connect(model.append_log_lines)` in `feed_model` (replacing `self.line.connect(model.append_log_line)` while keeping the `line` signal declared for `IBotLogFeed` compatibility; grep confirmed zero external subscribers to `RemoteBotLogFeed.line`), and emit `self.lines.emit(tuple(...))` once per chunk in `_answered`. In `BotLogPanel._show_log`, check `scrollbar.value() >= scrollbar.maximum()` before replacing text and preserve `value` when scrolled up. On `HostLineBar`, store `_last_drawn: tuple[NoticeKind, str, bool] | None` and return early when unchanged.
- **Rationale:** Smallest change eliminating both O(N) UI churn and 1 Hz redundant redraws.
- **Authority:** `ONBOARDING.md` §7 autonomous execution within approved epic scope.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | `bots_view_model.py` → `BotsViewModel` | Add `append_log_lines(lines)` emitting `log_changed` once per batch | Single signal per chunk |
| 2 | `remote_bot_log_feed.py` → `RemoteBotLogFeed` | Emit batch to model instead of N single-line `log_changed` triggers | 1 redraw per poll response |
| 3 | `bot_activity_panels.py` → `BotLogPanel._show_log` | Preserve scrollbar value when not at bottom before updating text | Scroll stays put while reading history |
| 4 | `host_line_bar.py` → `HostLineBar.draw_line` | Skip `show_notice` and `line_drawn.emit` when `(kind, line.text, line.ok) == self._last_drawn` | 0 no-op redraws |
| 5 | `tests/unit/modules/bots/ui/` | Add targeted unit tests for AC 1–3 | All assertions pass |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** Any existing test or caller depends on `RemoteBotLogFeed.line` emitting per-line side effects that break if switched; halt and document before altering public signal semantics.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `src/modules/bots/ui/bots_screen/bots_view_model.py` | Add `append_log_lines` batch slot |
| `src/modules/bots/ui/bots_screen/remote_bot_log_feed.py` | Deliver chunk as a batch to the model |
| `src/modules/bots/ui/bots_screen/bot_activity_panels.py` | Preserve scroll position unless already at bottom |
| `src/modules/bots/ui/bots_screen/host_line_bar.py` | Skip identical redraws and `line_drawn` emissions |
| `tests/unit/modules/bots/ui/bots_screen/...` | New regression tests for AC 1–3 |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `pytest tests/unit/modules/bots/ui/ -k "log_feed or log_panel or bot_log" -q` | unit | 100-line chunk triggers 1 `log_changed` | Not done | Not done |
| 2 | Same pytest run | unit | Scrolled-up offset preserved on update | Not done | Not done |
| 3 | `pytest tests/unit/modules/bots/ui/ -k "host_line" -q` | unit | Unchanged tick emits `line_drawn` once | Not done | Not done |
| 4 | `.venv\Scripts\ruff.exe check src/modules/bots/ui/bots_screen/bots_view_model.py src/modules/bots/ui/bots_screen/remote_bot_log_feed.py src/modules/bots/ui/bots_screen/bot_activity_panels.py src/modules/bots/ui/bots_screen/host_line_bar.py` and `ruff format --check` on the same files; `ci-local.ps1 -Full` on PR | fast / unit / rest | Exit 0, PASS, no regressions | Not done | Not done |

- **Review:** Independent full-rubric reviewer session at PR push (`ONBOARDING.md` §7).

## 7. Docs touched
none, because internal UI rendering optimizations do not alter module boundaries, user-visible contracts, or timing constants.

## Implementation notes (written when done)
Not started yet.
