"""Cost provenance from the original session rows to the reconciliation outputs."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from halyard.ai_log import AI_LOG_FILENAME, AiSession, append_session, parse_sessions, session_hash
from halyard.cli import app
from halyard.db import get_recent_branch_activity, sync_source
from halyard.evidence import verify_evidence_artifact
from halyard.trust import session_trust

runner = CliRunner()


def test_project_report_and_evidence_preserve_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "halyard.toml").write_text("[business]\nname = 'Example'\n", encoding="utf-8")
    start = datetime(2026, 5, 10, 9)
    legacy = AiSession(
        start=start,
        end=start + timedelta(minutes=10),
        tool="codex",
        model="gpt-4o",
        input_tokens=1000,
        output_tokens=500,
        cost_usd=0.0,
        billing="credits",
        project="example:app",
        branch="main",
        remote="github.com/example/app",
    )
    for session in (
        legacy,
        replace(legacy, cost_usd=2.0, cost_basis="captured"),
        replace(legacy, cost_usd=1.0),
        replace(legacy, cost_basis="manual"),
        replace(legacy, cost_basis="captured"),
        replace(legacy, model="unknown-test-model", credits=10.0),
        replace(legacy, model="local-test-model", billing="local"),
        replace(legacy, model="another-unknown-model", project="example:other"),
    ):
        append_session(tmp_path, session, direct=True)

    log = tmp_path / AI_LOG_FILENAME
    original = log.read_bytes()
    first = parse_sessions(tmp_path)[0]
    assert first._raw_hash == session_hash(legacy.to_log_line())
    assert first.cost_usd > 0
    assert first.cost_basis == "calculated"

    filters = ["--project", "example:app", "--month", "2026-05"]
    result = runner.invoke(app, ["report", "--ledger", "--json", "--json-sessions", *filters])
    assert result.exit_code == 0, result.output
    report = json.loads(result.output)
    by_basis = report["ledger"]["cost_by_basis"]
    assert by_basis == {
        "calculated": {"sessions": 1, "usd": first.cost_usd},
        "captured": {"sessions": 2, "usd": 2.0},
        "local": {"sessions": 1, "usd": 0.0},
        "manual": {"sessions": 1, "usd": 0.0},
        "missing": {"sessions": 1, "usd": 0.0},
        "unknown": {"sessions": 1, "usd": 1.0},
    }
    entry = report["ledger"]["entries"][0]
    assert entry["trust"] == "mixed"
    assert entry["sessions"] == len(report["sessions"]) == 7
    assert entry["total_usd"] == pytest.approx(sum(amount["usd"] for amount in by_basis.values()))
    assert report["sessions"][3]["cost_basis"] == "manual"
    assert report["sessions"][3]["cost_usd"] == 0.0
    assert report["sessions"][4]["cost_usd"] == 0.0

    result = runner.invoke(app, ["report", "--ledger", *filters])
    assert result.exit_code == 0, result.output
    assert "Pricing-table estimate" in result.output

    result = runner.invoke(app, ["evidence", "--json", *filters])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["cost"]["by_basis"] == by_basis

    result = runner.invoke(app, ["evidence", *filters])
    assert result.exit_code == 0, result.output
    assert f"| Pricing-table estimate | ${first.cost_usd:.4f} | 1 |" in result.output
    assert "| Tool-reported | $2.0000 | 2 |" in result.output
    assert "| Cost unavailable | — | 1 |" in result.output
    assert verify_evidence_artifact(result.output)
    assert log.read_bytes() == original


def test_record_session_preserves_an_explicit_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "halyard.toml").write_text("[business]\nname = 'Example'\n", encoding="utf-8")
    result = runner.invoke(
        app, ["record-session", "--model", "gpt-4o", "--input-tokens", "1000", "--cost", "0"]
    )
    assert result.exit_code == 0, result.output
    assert "cost_basis=manual" in (tmp_path / AI_LOG_FILENAME).read_text(encoding="utf-8")
    (session,) = parse_sessions(tmp_path)
    assert session.cost_usd == 0.0
    assert session_trust(session) == "manual"


def test_calculated_provenance_survives_branch_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("halyard.db._DB_PATH", tmp_path / "cache.db")
    start = datetime(2026, 5, 10, 9)
    collected = AiSession(
        start=start,
        end=start + timedelta(minutes=1),
        tool="codex",
        model="gpt-4o",
        input_tokens=1000,
        output_tokens=500,
        cost_usd=0.0,
        branch="main",
        remote="github.com/example/app",
    )
    append_session(tmp_path, collected, direct=True)
    sync_source(tmp_path)
    (cached,) = get_recent_branch_activity("github.com/example/app", "main")
    assert cached.cost_usd > 0
    assert session_trust(cached) == "calculated"
