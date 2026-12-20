Status: Current

# 009 — A queue between a producer and a consumer, with backpressure, and a view of it

**Teaches:** the producer-consumer queue, backpressure by a token-bucket-like budget, and why a queue you cannot see is a queue you cannot debug. **Decision:** [`DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md`](../../Tasks/epics/EPIC-047_vps_bots_tab/DECISION_2026-12-20_the_vps_tab_shows_the_hosts_refresh_queue.md) (`EPIC-047K`). The page explains; the record decides.

## 1. The problem
The owner created a bot in the VPS tab and watched it sit at "Not connected" for about two and a half minutes. Two things were in play: the host first refused the tab's request ("no such bot"), and then accepted it but read the exchange slowly. Nothing on screen said what the host was doing. The reads are a queue, and it lived only in one thread's memory.

## 2. Constraints
The tab may not talk to the exchange; the host may not spend more than 3 % of a venue's weight a minute (so the exit orders always have room); one worker reads at most one thing at a time; the bridge is a separate process that can only read files.

## 3. Solutions considered (for seeing the queue)
| Option | Good | Bad |
| :--- | :--- | :--- |
| Log lines | no new code path | not live, hard to read as a queue |
| A file the host writes, the tab reads | the same shape as four files already shipped; works with no desktop attached | a little latency (a poll), a typed contract to keep |
| Fold it into an existing file | one file less | a fast-moving fact rewrites a slow one's file |
| A new "ask" verb | on demand | the bridge is another process: it cannot reach the worker's memory, so it needs the file anyway |

## 4. The choice and why
The file. It mirrors what works (apply before you invent), keeps the bridge read-only and lets the owner `cat` the queue on the host.

## 5. How it works (a sketch)
```text
 tab ask ──▶ request() ─▶ pending ──┐        ┌─ budget: spent ≤ 3 % of the minute?
                                     ▼        │   no → wait (hold), others go on
 schedule ─────────────▶  worker: take the first ready job ─▶ read ─▶ pace (hold = cost/ceiling × 60 s)
                                     │
                                     └─▶ view (immutable copy) ─▶ publisher ─▶ refresh-queue.json ─▶ bridge ─▶ tab
```
The producers are the tab's asks and the schedule; the consumer is the single worker. The worker's own order function builds both the next job and the view, so the view cannot disagree with what happens.

## 6. Risks and failure modes
A race at the door (the check looked at a stale copy of the list: the fix); a priority inversion (cheap reads the Connect step needs wait behind dear ones it does not); duplicate work (re-asking a bot that is already queued); a view that drifts from the worker's order (two copies of one rule).

## 7. Limits
One worker and one budget per venue stop being enough when the bot count makes a round longer than its interval; then the work is sharded or the interval stretched, as the host already does.

## 8. Names to know
Producer-consumer, bounded buffer, backpressure, token bucket (the weight ledger is a sliding window), priority queue, head-of-line blocking, coalescing duplicate requests, idempotent request, observability, single-writer principle.

## 9. Interview questions
1. *What is backpressure and where is it here?* The consumer's budget pushes back on the producers: a read that does not fit waits, and the whole venue is held after each read.
2. *Why does ordering matter when the total work is the same?* Head-of-line blocking: the reads the user waits for were behind reads they did not need.
3. *Why a file instead of a shared structure?* The reader is another process, and a file survives either side restarting.
4. *How do you stop the view lying?* Build it from the same function that picks the next job and test that they agree.
5. *Race or logic error?* A check against a copy refreshed by another thread: a stale read, a race at the door.

## 10. Read more
Kleppmann, *Designing Data-Intensive Applications*, ch. 11 (streams, backpressure); Nygard, *Release It!* (back pressure, bulkheads).
