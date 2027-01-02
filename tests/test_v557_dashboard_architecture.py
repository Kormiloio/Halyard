"""Dashboard contracts that cross HTTP, data, template and asset boundaries."""

from datetime import datetime

from freezegun import freeze_time

from halyard import dashboard, service
from halyard.ai_log import AI_LOG_FILENAME, HEADER, AiSession, append_session
from halyard.reports import build_dashboard_state


def _project(root):
    (root / "halyard.toml").write_text("[business]\n", encoding="utf-8")
    (root / "time.timeclock").write_text("; test\n", encoding="utf-8")
    (root / AI_LOG_FILENAME).write_text(HEADER, encoding="utf-8")
    return root


def test_scripts_inline_in_order_and_use_current_credential(tmp_path, monkeypatch):
    root = _project(tmp_path)
    for token, old in [("a" * 64, "b" * 64), ("b" * 64, "a" * 64)]:
        monkeypatch.setattr(service, "_load_or_create_token", lambda token=token: token)
        page = dashboard.render_dashboard(root)
        assert "<script src=" not in page
        assert page.count("<script>") == page.count("</script>") == 8
        assert "__HUB_EVENTS_URL__" not in page
        assert f"/v1/events?token={token}" in page and old not in page
        assert page.index("window.HalyardBootTables =") < page.index("new EventSource(")


@freeze_time("2026-05-15 12:00:00")
def test_report_windows_are_independent(tmp_path):
    from halyard.dashboard_ui.data import build_page_data

    root = _project(tmp_path)
    for start in (datetime(2026, 4, 5), datetime(2026, 5, 1), datetime(2026, 5, 14)):
        append_session(
            root,
            AiSession(
                start=start,
                end=start.replace(hour=1),
                tool="test",
                model="sample",
                project="demo:web",
                input_tokens=1,
                output_tokens=2,
                cost_usd=1,
            ),
            direct=True,
        )
    state = build_dashboard_state(root)
    data = build_page_data(state, usage_range="7d", wake_month="2026-04")
    assert len(data.inventory.sessions) == 3
    assert len(state.report.sessions) == 2
    assert data.usage.summary.sessions == 1
    assert [s.start for s in data.wake_sessions] == [datetime(2026, 4, 5)]
