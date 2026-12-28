# EPIC-050G — Evaluate read-only SQLite handle reuse in `ReadOnlyCandleShards`

**Status:** 🔵 Backlog
**Task type:** Design
**Reasoning demand:** Low — small single-file class (`119` lines); needs a brief measurement and WAL/lifecycle check before adding connection caching.
**Readiness:** Ready — Design task grounded in exact source lines at commit `e1031b44c`.
**Source:** Owner request (2026-12-29): *"vậy giờ bạn check xem xem . đón xem sẽ có cơ chết nào ko tối ưu, list ra , sau đó check tui nó thử"* / *"Bạn tạo 1 epic task cho tất cả những gì bạn descover được"* — "Check and predict what mechanisms might be suboptimal, list them, and verify them." / "Create one epic task for everything you discovered."
**Risk:** 🟢 — read-only bridge component (`mode=ro`); no writes or exchange access.
**Complexity:** S — single class `ReadOnlyCandleShards` (`119` lines).
**Epic:** [../README.md](../README.md)
**Depends on:** None

---

## 1. Context and problem

### 1.1 Context
At commit `e1031b44c`, `ReadOnlyCandleShards._rows()` (`readonly_candle_shards.py:101-110`) calls `sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=0.25)` and closes it immediately on every `candles` RPC from the desktop. On rapid left-panning (`load_older`) or frequent bot switching, every call pays SQLite open/schema/WAL-header overhead.

### 1.2 Problems (PRB-n)
| ID | Problem | Root cause or failure mode |
| :--- | :--- | :--- |
| PRB-1 | Every `candles` RPC opens and closes a new read-only SQLite connection. | `ReadOnlyCandleShards._rows()` uses `with closing(sqlite3.connect(...))` with no per-shard reuse. |

### 1.3 Required inputs
| Input | Section, symbol or lines | Role | Baseline |
| :--- | :--- | :--- | :--- |
| `src/modules/market_data/adapters/persistence/readonly_candle_shards.py` | `ReadOnlyCandleShards._rows` (`#L86-L119`) | Authoritative | `e1031b44c` |
| `src/shell/link_bridge_main.py` | `main` (`#L44-L62`) | Reference | `e1031b44c` |

### 1.4 Scope
- **In scope:** Measure `sqlite3.connect(?mode=ro)` overhead against a realistic shard, verify WAL checkpoint/rotation behavior if a handle stays open across calls in a single SSH bridge session, and conclude `keep as-is` vs `add bounded LRU cache with close()`.
- **Out of scope:** Changing `SqliteShardManager` writer configuration.
- **Invariants to preserve:** Strictly `mode=ro` (bridge must never create a shard or leave a write lock); handles must close cleanly on bridge exit and handle rotated/deleted shards without crashing.

## 2. Acceptance criteria
- [ ] 1. Measured open+query vs reused-handle query latency recorded on a local WAL shard.
- [ ] 2. Decision recorded (reuse vs keep open-per-call) in `Implementation notes` or a short decision record under `../decisions/`.
- [ ] 3. If reuse is chosen, a bounded follow-up Execution contract specifies cache cap, shard-deletion/inode handling, and `close()` on bridge shutdown.

## 3a. Reuse
None: evaluation task only.

## 4. Approach

### 4.1 Selected solution
Measure first, then decide: if open+query is negligible relative to SSH RPC RTT, keep open-per-call for simplicity and zero stale-fd risk; otherwise add a small per-process cache in `ReadOnlyCandleShards`.

### 4.2 Plan
| Step | Target (path and symbol) | Action | Expected result |
| :--- | :--- | :--- | :--- |
| 1 | Local scratch benchmark | Time 100 queries open-per-call vs reused `mode=ro` handle | Latency delta in ms |
| 2 | Verdict | Record `keep` or follow-up Execution contract | Clear outcome |

### 4.3 Conditional handling and stop conditions
- **Pre-authorised fallbacks:** None: any deviation is a stop condition.
- **Stop conditions:** If keeping a read-only handle open interferes with SQLite WAL truncation/checkpointing during tests, keep open-per-call.

## 5. Changes, per file
| File | Change |
| :--- | :--- |
| `Tasks/epics/EPIC-050_runtime_efficiency_and_hot_path_hardening/incomplete/EPIC-050G_evaluate_readonly_candle_shard_connection_reuse.md` | Record benchmark and verdict |

## 6. Verification
| AC | Check | Tier | Expected result | Evidence | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1–3 | Manual review of benchmark output + `check_skill_prompt_references.py` | docs | Clear evidence-backed verdict | Not done | Not done |

- **Review:** None required for evaluation-only doc update unless code is added.

## 7. Docs touched
none, unless reuse changes bridge resource lifecycle (then update `Docs/MODULES/market_data/`).

## Implementation notes (written when done)
Not started yet.
