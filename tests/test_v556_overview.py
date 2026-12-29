"""Scope, billing and whole-chart regressions for the Overview."""

import re
from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from halyard.ai_log import AiSession
from halyard.dashboard import _overview_panels
from halyard.usage import build_usage_analytics

NOW = datetime(2026, 5, 15, 12)


def _row(i, age=0):
    day = NOW - timedelta(days=age)
    return AiSession(
        start=day,
        end=day,
        tool="test",
        model=f"m{i}",
        project=f"test:p{i}",
        input_tokens=10,
        output_tokens=10,
        cache_read=80,
        cost_usd=1,
    )


def _render(sessions, window="7d"):
    usage = build_usage_analytics(sessions, range_key=window, now=NOW)
    return _overview_panels(SimpleNamespace(all_sessions=sessions), usage)


def test_selected_period_project_cost_and_outcomes():
    rows = [
        replace(_row(1, 60), pr_ref="repo#1", pr_state="closed"),
        replace(_row(2, 2), pr_ref="repo#2", pr_state="open"),
        replace(_row(2), pr_ref="repo#2", pr_state="merged"),
        replace(_row(2), billing="credits", cost_usd=50),
        replace(_row(3), billing="credits", cost_usd=30),
    ]
    html = _render(rows)
    assert "test:p1" not in html and "test:p3" not in html
    assert "test:p2" in html and "cb-val'>$2.00" in html
    assert "shipped 1" in html and "open 0" in html and "closed 0" in html
    assert "no PR 2" in html
    all_time = _render(rows, "all")
    assert "test:p1" in all_time and "closed 1" in all_time
    assert "Tokens over time · 61d" in all_time


def test_both_donuts_include_the_entire_tail():
    html = _render([_row(i) for i in range(8)])
    assert html.count("lg-label'>Other</span>") == 2
    assert "Other</span><span class='lg-val'>$2.00" in html
    assert "Other</span><span class='lg-val'>200" in html
    arcs = re.findall(r"stroke-dasharray='([\d.]+) ([\d.]+)'", html)
    shares = [float(a) / (float(a) + float(b)) for a, b in arcs]
    assert shares == pytest.approx(([0.125] * 6 + [0.25]) * 2, abs=0.0001)


def test_no_empty_other_segment():
    assert "lg-label'>Other" not in _render([_row(i) for i in range(6)])


def test_refresh_uses_existing_private_token_without_write_lock(tmp_path, monkeypatch):
    from halyard import service
    from halyard.dashboard import _refresh_script

    token_file = tmp_path / "dashboard.token"
    token_file.write_text("a" * 64)
    token_file.chmod(0o600)
    monkeypatch.setattr(service, "_token_path", lambda: token_file)

    def deny_lock(*args):
        pytest.fail("Rendering with a valid token should not require a write lock")

    monkeypatch.setattr("halyard.ai_log.locked_file", deny_lock)
    assert "token=" + "a" * 64 in _refresh_script()
