"""`D5` — diagnostic INFO log lines for newly known bots, asked rounds, and summary span."""

from __future__ import annotations

import logging

import pytest
from Sagittarius_Elite_Warrior.src.modules.operations.application.vps_refresh_report import (
    SUMMARY_EVERY_READS,
    RefreshReport,
)

from .vps_feed_world import (
    SimulatedClock,
    SimulatedSource,
    SimulatedVenue,
    drive,
    refresher_for,
)


def test_a_bot_added_after_startup_logs_vps_refresh_known_once(
    caplog: pytest.LogCaptureFixture,
) -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=1)
    refresher = refresher_for(source)

    with caplog.at_level(logging.INFO, logger="App.Operations.VpsRefresh"):
        drive(refresher, clock, 1)
        assert not any("[vps-refresh-known]" in r.message for r in caplog.records)

        source.at_rest.append("uc6bf3")
        drive(refresher, clock, 1)
        drive(refresher, clock, 1)

    known_lines = [
        r.message for r in caplog.records if "[vps-refresh-known]" in r.message
    ]
    assert len(known_lines) == 1
    assert "uc6bf3" in known_lines[0]


def test_an_asked_round_logs_vps_refresh_asked_with_costs_and_wait(
    caplog: pytest.LogCaptureFixture,
) -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=1)
    refresher = refresher_for(source)
    drive(refresher, clock, 1)

    with caplog.at_level(logging.INFO, logger="App.Operations.VpsRefresh"):
        refresher.request("bot000")
        drive(refresher, clock, 200)

    asked_lines = [
        r.message for r in caplog.records if "[vps-refresh-asked]" in r.message
    ]
    assert len(asked_lines) == 1
    line = asked_lines[0]
    assert "bot000" in line
    assert "facts" in line and "measured" in line
    assert "candles" in line and "planned" in line
    assert "planner" in line
    assert "fills" in line
    assert "waited" in line and "ceiling" in line
    assert "done" in line


def test_a_failed_facts_read_logs_stopped_and_clears_trace(
    caplog: pytest.LogCaptureFixture,
) -> None:
    clock = SimulatedClock()
    venue = SimulatedVenue(clock)
    source = SimulatedSource(venue, bots=1)
    source.failing["bot000"] = True
    refresher = refresher_for(source)
    drive(refresher, clock, 1)

    with caplog.at_level(logging.INFO, logger="App.Operations.VpsRefresh"):
        refresher.request("bot000")
        drive(refresher, clock, 30)

    asked_lines = [
        r.message for r in caplog.records if "[vps-refresh-asked]" in r.message
    ]
    assert len(asked_lines) == 1
    assert "stopped: facts failed" in asked_lines[0]
    assert refresher._report._asked_traces == {}


def test_the_summary_line_reports_elapsed_seconds_and_resets_window(
    caplog: pytest.LogCaptureFixture,
) -> None:
    report = RefreshReport(ceiling_pct=3.0)

    with caplog.at_level(logging.INFO, logger="App.Operations.VpsRefresh"):
        for index in range(SUMMARY_EVERY_READS):
            report.spent(10, now_s=100.0 + index * 2.0)
        for index in range(SUMMARY_EVERY_READS):
            report.spent(5, now_s=300.0 + index * 1.0)

    summary = [
        r.message for r in caplog.records if "[vps-refresh-summary]" in r.message
    ]
    assert len(summary) == 2
    assert "50 reads" in summary[0] and "500 weight in 98 s" in summary[0]
    assert "50 reads" in summary[1] and "250 weight in 151 s" in summary[1]
