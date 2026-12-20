# EPIC-047 — Tracking

- **Epic:** [README](README.md)
- **Status:** 🟡 In progress (7/14) — resumed 2026-10-26; 047H added 2026-10-27, in review; 047I (design) done 2026-12-19 (the owner chose OPT-A2); 047J (execution) merged (#772), the owner's real-host step pending
- **Target Completion:** 2026-12-19
- **Renders:** GitHub Markdown, VS Code Mermaid preview, or mermaid.live.

---

## 1. Schedule (Gantt)

```mermaid
gantt
    title EPIC-047 - a desktop tab for the bots on the VPS host
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m
    todayMarker stroke-width:2px,stroke:#d33,opacity:0.6

    section Spec
    Charter, Discover, De-risk, records   :done,    s1, 2026-10-24, 1d

    section Phase 0 - prerequisite
    EPIC-048A and 048B done               :crit,    p0, after s1, 14d
    Prerequisite met                      :milestone, m0, after p0, 0d

    section Phase 1 - wire and host
    PR 047A codec and handshake           :         p1, after m0, 4d
    PR 047B host facts file               :         p2, after m0, 4d

    section Phase 2 - the link
    PR 047C bridge                        :         p3, after p1, 5d
    PR 047D transport and profiles        :done,    p4, after p3, 6d
    PR 047H host serves market data       :active,  p8, after p3, 7d

    section Phase 3 - the tab
    PR 047E VPS Bots tab                  :done,    p5, after p4 p8, 8d
    PR 047F log lines                     :active,  p6, after p5, 3d
    047I design - the symbol list source   :done,    p9, after p5, 3d
    PR 047J New bot in the VPS tab        :active,  p10, after p9, 7d

    section Phase 3b - the host's read queue
    047K design - the queue view           :done,    q1, 2026-12-20, 1d
    PR 047L host publishes the queue      :done,    q2, after q1, 1d
    PR 047M Host reads panel              :done,    q3, after q2, 1d
    PR 047N asked round order             :         q4, after q2, 2d

    section Phase 4 - operation
    PR 047G runbook                       :done,    p7, after p4, 3d
    Epic exit check                       :milestone, m1, after p6, 0d
```

---

## 2. Sub-tasks & PR Matrix

| Id | Sub-task | Branch / PR | Risk | Status | Target / Merged |
| :--- | :--- | :--- | :-: | :--- | :--- |
| EPIC-047A | [Wire codec and version handshake](completed/EPIC-047A_the_wire_codec_and_the_version_handshake.md) | `claude/epic-047a-wire-codec` | 🟡 | ✅ Done (2026-10-26) | 2026-10-26 |
| EPIC-047B | [The host writes its in-memory facts](completed/EPIC-047B_the_host_writes_its_in_memory_facts_to_a_file.md) | `claude/epic-047b-host-facts-file` (#738) | 🔴 | ✅ Done (2026-10-27) | 2026-10-27 |
| EPIC-047C | [The bridge](completed/EPIC-047C_the_bridge_behind_a_forced_command.md) | `claude/epic-047c-bridge` (#739) | 🔴 | ✅ Done (2026-10-27) (VPS run pending) | 2026-11-19 |
| EPIC-047D | [Transport, profiles, Options page](completed/EPIC-047D_the_desktop_transport_profiles_and_the_options_page.md) | `claude/epic-047d-desktop-transport` (#744) | 🟡 | ✅ Done (2026-10-27) (owner measurements pending) | 2026-10-27 |
| EPIC-047H | [The host serves market data and refreshed facts](incomplete/EPIC-047H_the_host_serves_market_data_and_refreshed_facts_to_the_bridge.md) | `claude/epic-047h-host-market-data` | 🔴 | 🟡 In review (assumptions A1–A10 verified first; VPS measurements are the owner's) | 2026-10-27 |
| EPIC-047E | [The VPS Bots tab](completed/EPIC-047E_the_vps_bots_tab.md) | `claude/epic-047e-add-to-vps` (PR 3c of 3; #749, #750, #753, #757 merged) | 🔴 | ✅ Done (2026-11-02) (owner steps on the real VPS pending) | 2026-12-08 |
| EPIC-047F | [Log lines in the tab](incomplete/EPIC-047F_the_bots_log_lines_in_the_tab.md) | `claude/epic-047f-bot-log-lines` | 🟢 | 🟡 In review (the VPS run is the owner's) | 2026-12-12 |
| EPIC-047G | [The runbook](completed/EPIC-047G_the_runbook_for_the_vps_link.md) | `claude/epic-047g-runbook-v2` | 🟢 | ✅ Done (2026-11-25) (owner runs pending) | 2026-11-25 |
| EPIC-047I | [Design: the symbol list source for New bot in the VPS tab](completed/EPIC-047I_a_bot_is_designed_in_the_vps_tab_from_the_hosts_own_facts.md) | `claude/epic-047i-design` (PR #770) and the owner's answer | 🟢 | ✅ Done (2026-12-19) | 2026-12-19 |
| EPIC-047J | [New bot in the VPS tab creates the bot on the host](incomplete/EPIC-047J_new_bot_in_the_vps_tab_creates_the_bot_on_the_host.md) | `claude/epic-047j-new-bot-in-vps-tab` (PR #772 merged) | 🟡 | 🟡 In progress — merged, the owner's real-host step pending | — |
| EPIC-047K | [Design: the VPS tab shows the host's refresh queue](completed/EPIC-047K_design_the_vps_tab_shows_the_hosts_refresh_queue.md) | `claude/vps-refresh-queue-view` | 🟢 | ✅ Done (2026-12-20) | 2026-12-20 |
| EPIC-047L | [The host publishes its refresh queue](completed/EPIC-047L_the_host_publishes_its_refresh_queue.md) | #792, #797 | 🟡 | ✅ Done (2026-12-20) | 2026-12-20 |
| EPIC-047M | [The VPS tab shows the host's refresh queue](completed/EPIC-047M_the_vps_tab_shows_the_hosts_refresh_queue.md) | #798, `claude/epic-047-queue-bookkeeping` | 🟢 | ✅ Done (2026-12-20) | 2026-12-20 |
| EPIC-047N | [An asked round reads what Connect needs first](incomplete/EPIC-047N_an_asked_round_reads_what_the_connect_step_needs_first.md) | not started | 🟡 | 🔵 Backlog (Draft) | |

---

## 3. Milestone & Status Log

| Date | Item | Event & Outcome |
| :--- | :--- | :--- |
| 2026-10-24 | Spec | Charter v0.5, Discover v0.2 and De-risk v0.3 moved here; two decision records and seven children written. |
| 2026-10-25 | Epic | Paused by the owner; nothing built. See the README's Resume section. |
| 2026-10-26 | EPIC-047A | The wire codec, a contract test per root (14 roots, 47 records, 230 fields) and the version handshake are built; the per-bot revision rule is a gate, and the revision's source is left to 047C (task notes). |
| 2026-10-26 | Epic | Resumed by the owner. 047A and 047B run in parallel (neither needs the other); 047C waits for both; EPIC-048B's second pull request is taken up when 047E needs it. |
| 2026-10-26 | EPIC-047B | Branch `claude/epic-047b-host-facts-file`: the host writes `state/host-facts.json` on a change and at a 15 s heartbeat, owner-only and atomically, from a worker thread; tested on the composed app over the fake exchange. In review. |
| 2026-10-27 | EPIC-047B | Merged (#738): the host's facts file. Done. |
| 2026-10-27 | Epic | The owner's rule that the VPS tab connects to nothing at Binance. Charter v0.6, a decision record (host fetches, bridge reads; recorder; bounded refresh; offline; guard) and child 047H; 047E depends on 047D and 047H. Documentation only. |
| 2026-10-27 | EPIC-047D | Merged (#744): the desktop transport on `asyncssh`, connection profiles and the VPS Link options page. Done; the Windows agent login and the real-link reconnect time are the owner's. |
| 2026-10-27 | EPIC-047H | Branch `claude/epic-047h-host-market-data`: assumptions A1–A10 verified first (testnet and code); the recorder, the refresh under a weight ceiling, `bot refresh-facts`, the bridge's read side and the candle call. In review; the VPS measurements wait for the owner. |
| 2026-11-25 | EPIC-047G | The runbook: `headless_runbook.md` §14, one ordered checklist and 16 owner checks (none run), a Learning page; found that `sew` has the `nologin` shell. Done. |
| 2026-12-19 | 047I | Design written (PR #770, round 2 PASS): four options scored, PRB-2 table, decision record `…the_vps_tab_lists_the_hosts_symbols`. Then the owner answered *"Chọn A2, trễ 24h"*: the record Accepted, 047I Done, 047J `Ready`. Documentation only. |
| 2026-12-19 | 047J | Implemented (34 `src/` files, estimated 17), verified locally, reviewed PASS and merged as PR #772 with a green full gate. The two architecture guards that failed on the first run (a fixture over 400 lines, the shell importing a `bots` adapter) were fixed. The owner's real-host step is runbook §14.6 row 18. |
| 2026-12-19 | Epic | The owner asked that the VPS tab create bots itself. Decision record 2026-12-19; children 047I (design) and 047J (execution) added as executable task contracts; documentation only, nothing built. |
| 2026-10-27 | EPIC-047C | Branch `claude/epic-047c-bridge`: the bridge (`sew-bridge`, `link_bridge_main`), its protocol and watchdog, the per-bot revision (own counter), `IHostFactsCodec.decode`, `IVenueKeyStates`, the request-id replay in `DirectoryHostControl`. Seven of nine criteria proved; the restricted key and the VPS import time are the owner's run. In review. |

---

## 4. Blockers & Dependencies

| Blocker / Dependency | Impacted Tasks | Resolution / Owner | Status |
| :--- | :--- | :--- | :--- |
| [EPIC-048](../EPIC-048_ui_reaches_the_application_through_its_doors/README.md) children A and B | every child | The guard holds for the Bots screen | 🟡 Open |
| Windows agent login untested (De-risk §3.8) | EPIC-047D | A run on the owner's machine with the key loaded into Pageant or the OpenSSH agent | 🟡 Open |
| A key restricted to the bridge in `sew`'s `authorized_keys` | EPIC-047C, 047G | The owner runs 047C's "Owner step" on the VPS (and 047G writes the permanent runbook) | 🟡 Open |
| Assumptions A1–A10 of the [2026-10-27 record](DECISION_2026-10-27_a_vps_bot_reaches_binance_only_through_the_vps.md) §6 (public streams cost no REST weight, the venue limits, the host's stream, per-read weight, the file-tail load, the exit reserve on the VPS) | EPIC-047H, 047E (market data, fresh facts) | Verified by 047H as far as testnet and the code allow (its "Step one"); the VPS rows (limits, stream log, `sew` read access, tail load, a day of headers) are the owner's run | 🟡 Open (owner) |
| 047C merged | EPIC-047H | 047H extends the bridge 047C builds | ✅ Met (#739) |
| The `asyncssh` dependency | EPIC-047D | Approved by the owner on 2026-10-27; merged in #744 | ✅ Met |
