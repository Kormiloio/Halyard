"""The Overview headline names its window and excludes cache from work tokens."""

from datetime import datetime
from types import SimpleNamespace

from halyard.ai_log import AiSession
from halyard.dashboard import _overview_panels
from halyard.usage import build_usage_analytics

NOW = datetime(2026, 5, 15, 12)


def _session(day: datetime, fresh: int, output: int, cache: int) -> AiSession:
    return AiSession(
        start=day,
        end=day.replace(hour=day.hour + 1),
        tool="claude-code",
        model="claude-sonnet-4-6",
        input_tokens=fresh,
        output_tokens=output,
        cache_read=cache,
        cost_usd=0.0,
        project="acme:app",
    )


def test_at_a_glance_shows_range_and_work_tokens_without_cache() -> None:
    sessions = [
        _session(datetime(2026, 4, 1, 9), 80, 20, 30_000),
        _session(datetime(2026, 5, 7, 9), 200, 40, 10_000),
        _session(datetime(2026, 5, 14, 9), 100, 50, 20_000),
    ]
    state = SimpleNamespace(all_sessions=sessions)
    default_usage = build_usage_analytics(sessions, now=NOW)
    assert "At a glance · 30d" in _overview_panels(state, default_usage)

    for range_key, heading, work_tokens, total_tokens in (
        ("7d", "7d", 150, 20_150),
        ("30d", "30d", 390, 30_390),
        ("all", "All", 490, 60_490),
    ):
        usage = build_usage_analytics(sessions, range_key=range_key, now=NOW)
        html = _overview_panels(state, usage)
        assert f"At a glance · {heading}" in html
        assert f"<b>{work_tokens}</b> work tokens" in html
        assert usage.summary.total_tokens == total_tokens
