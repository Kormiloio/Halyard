"""Compose dashboard panel fragments into the Jinja page shell."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from halyard.dashboard_ui.analytics import (
    _dash_href,
    _range_control,
    _tab_control,
    _usage_models_panel,
    _usage_panel,
)
from halyard.dashboard_ui.assets import _load_css, inline_scripts
from halyard.dashboard_ui.common import _dashboard_template, _e, _latest_label, _panel_status_pill
from halyard.dashboard_ui.data import PageData, UsageRangeOpt, UsageTabOpt, build_page_data
from halyard.dashboard_ui.health import (
    _health_pill_title,
    _health_popup,
    _health_row,
    _metric,
    _overall_health,
    _sessions_table,
    _timer_metric,
)
from halyard.dashboard_ui.outcomes import _leverage_panel
from halyard.dashboard_ui.overview import _overview_panels
from halyard.dashboard_ui.tables import (
    _bucket_table,
    _budget_class,
    _budget_panel,
    _collisions_panel,
    _costs_panel,
    _model_table,
    _surface_panel,
    _time_table,
    _tool_table,
    _unattributed_table,
)
from halyard.dashboard_ui.voyage import (
    _captains_quarters_panel,
    _friends_panel,
    _moat_panel,
    _morse,
    _trail_heatmap_html,
    _voyage_panel,
)
from halyard.reports import (
    DashboardState,
    build_dashboard_state,
    format_minutes,
)
from halyard.trust import COST_BASIS_LABELS, aggregate_trust


def render_dashboard(
    project_dir: Path | None = None,
    *,
    usage_range: UsageRangeOpt = "30d",
    usage_tab: UsageTabOpt = "overview",
    wake_month: str | None = None,
) -> str:
    """Render the dashboard HTML for tests and the HTTP handler.

    ``project_dir is None`` → aggregate every real registered project
    log + hub (the default for ``halyard dashboard``). An explicit path
    scopes to that single project.

    ``usage_range`` controls the Usage Analytics window (7d/30d/all).
    ``usage_tab`` selects between the Overview panel and the per-day-by-
    model breakdown panel.

    ``wake_month`` is a ``YYYY-MM`` string scoping only the Wake panel.
    Invalid or future values fall back to the current month.
    """
    from halyard.reports import build_aggregate_dashboard_state

    state = (
        build_aggregate_dashboard_state()
        if project_dir is None
        else build_dashboard_state(project_dir)
    )
    return _render_state(
        state,
        usage_range=usage_range,
        usage_tab=usage_tab,
        wake_month_raw=wake_month,
    )


def _render_state(
    state: DashboardState,
    *,
    usage_range: UsageRangeOpt = "30d",
    usage_tab: UsageTabOpt = "overview",
    wake_month_raw: str | None = None,
) -> str:
    report = state.report
    human_time = state.human_time
    latest = state.latest_session
    health_level = _overall_health(state)
    now = state.generated_at
    data = build_page_data(state, usage_range=usage_range, wake_month=wake_month_raw)
    usage = data.usage
    inventory = data.inventory
    budgets = data.budgets
    ledger = data.ledger
    wake_param = None if data.is_current_wake else data.wake_period.strftime("%Y-%m")
    context = {
        **_status_pills(state, data),
        **_wake_context(data, now, usage_range, usage_tab),
        "css": _load_css(),
        "overview_panels": _overview_panels(state, usage),
        "title": (
            _e(f"All Projects · {state.aggregate_count}")
            if state.aggregate_count
            else _e(state.project_dir.name)
        ),
        "health_level": health_level,
        "health_pill_title": _e(_health_pill_title(state.health)),
        "health_level_title": _e(health_level.title()),
        "health_popup": _health_popup(state.health),
        "timer_metric": _timer_metric(state.active_timer, state.timer_collision),
        "metric_human": _metric(
            "Human Time",
            format_minutes(human_time.today_minutes or human_time.presence_minutes),
            "today"
            if human_time.today_minutes > 0
            else ("today · auto-detected" if human_time.presence_minutes > 0 else "today"),
            "normal",
            "human-time",
        ),
        "metric_sessions": _metric(
            "AI Sessions",
            str(len(report.sessions)),
            report.period_label,
            "normal",
            "ai-sessions",
        ),
        "metric_cost": _metric(
            "AI Cost",
            f"${report.total_cost:.2f}"
            if report.total_cost > 0
            else (
                f"~${ledger.total_allocated_usd:.2f}" if ledger.total_allocated_usd > 0 else "$0.00"
            ),
            COST_BASIS_LABELS.get(data.api_cost_basis, "Mixed cost bases")
            if report.total_cost > 0
            else (
                "allocated from plans"
                if ledger.total_allocated_usd > 0
                else "No positive API amount"
            ),
            "money",
            "ai-cost",
        ),
        "voyage_panel": _voyage_panel(state),
        "captains_panel": _captains_quarters_panel(state.project_dir, report.sessions),
        "friends_panel": _friends_panel(state.project_dir, inventory.sessions),
        "moat_panel": _moat_panel(state),
        "usage_h2": "Models" if usage_tab == "models" else "Overview",
        "range_control": _range_control(usage_range, usage_tab, wake_month=wake_param),
        "tab_control": _tab_control(usage_tab, usage_range, wake_month=wake_param),
        "active_days": _e(usage.summary.active_days),
        "usage_body": (
            _usage_panel(usage) if usage_tab == "overview" else _usage_models_panel(usage)
        ),
        "leverage_panel": _leverage_panel(state.all_sessions, state.generated_at),
        "tool_table": _tool_table(inventory.by_tool_usage),
        "morse_log": _morse("LOG"),
        "sessions_table": _sessions_table(report.sessions),
        "health_rows": "".join(
            _health_row(check.label, check.status, check.detail) for check in state.health
        ),
        "adrift_attention": _e("on" if report.unattributed_count else "off"),
        "unattributed_table": _unattributed_table(report.unattributed_sessions),
        "collisions_attention": _e("on" if state.collisions else "off"),
        "collisions_panel": _collisions_panel(state.collisions),
        "morse_time": _morse("TIME"),
        "time_table": _time_table(human_time.by_project),
        "bucket_table": _bucket_table(report.by_project, "Project"),
        "model_table": _model_table(inventory.by_model),
        "surface_panel": (_surface_panel(report.by_tool_surface) if report.by_tool_surface else ""),
        "budget_panel": _budget_panel(budgets),
        "period_label": _e(report.period_label),
        "costs_panel": _costs_panel(ledger, has_plans=data.has_plans),
        "latest_label": _latest_label(latest),
        "generated": _e(state.generated_at.strftime("%Y-%m-%d %H:%M:%S")),
        "scripts": inline_scripts(),
    }
    return _dashboard_template().render(**context)


def _shift_month(period: datetime, delta: int) -> datetime:
    """Return ``period`` shifted by ``delta`` months (+1 / -1)."""
    total = period.year * 12 + (period.month - 1) + delta
    return datetime(total // 12, (total % 12) + 1, 1)


def _status_pills(state: DashboardState, data: PageData) -> dict[str, str]:
    report = state.report
    budgets = data.budgets
    ledger = data.ledger
    human_time = state.human_time
    # --- per-panel status pills ---
    session_count = len(report.sessions)
    sessions_pill = (
        _panel_status_pill(f"{session_count} captured", "healthy")
        if session_count
        else _panel_status_pill("no captures yet", "muted")
    )

    unattr_count = report.unattributed_count
    unattr_pill = (
        _panel_status_pill(f"{unattr_count} adrift", "warning")
        if unattr_count
        else _panel_status_pill("manifest clean", "healthy")
    )

    time_state = "healthy" if human_time.month_minutes > 0 else "muted"
    time_pill = _panel_status_pill(
        format_minutes(human_time.month_minutes) + " this month", time_state
    )

    proj_count = len([b for b in report.by_project if b.label != "(unattributed)"])
    if session_count == 0:
        projects_pill = _panel_status_pill("no data", "muted")
    elif proj_count == 0:
        projects_pill = _panel_status_pill("all adrift", "warning")
    else:
        label = "project" if proj_count == 1 else "projects"
        projects_pill = _panel_status_pill(f"{proj_count} {label}", "healthy")

    model_count = len(list(report.by_model))
    models_pill = (
        _panel_status_pill(f"{model_count} model{'s' if model_count != 1 else ''}", "muted")
        if model_count
        else ""
    )

    collision_count = len(state.collisions)
    collisions_pill = (
        _panel_status_pill(
            f"{collision_count} branch{'es' if collision_count != 1 else ''}", "warning"
        )
        if collision_count
        else _panel_status_pill("no overlap", "healthy")
    )

    tool_count = len(list(report.by_tool))
    tools_pill = (
        _panel_status_pill(f"{tool_count} tool{'s' if tool_count != 1 else ''}", "muted")
        if tool_count
        else ""
    )

    budget_classes = [_budget_class(b.today_spend, b.today_limit) for b in budgets] + [
        _budget_class(b.month_spend, b.month_limit) for b in budgets
    ]
    if not budgets:
        budget_pill = _panel_status_pill("no limits set", "muted")
    elif "over" in budget_classes:
        budget_pill = _panel_status_pill("over limit", "error")
    elif "high" in budget_classes or "warn" in budget_classes:
        budget_pill = _panel_status_pill("near limit", "warning")
    else:
        budget_pill = _panel_status_pill("on track", "healthy")

    if session_count == 0:
        costs_trust_pill = _panel_status_pill("no sessions", "muted")
    else:
        basis = aggregate_trust(ledger.cost_by_basis)
        incomplete = sum(
            amount.sessions
            for label, amount in ledger.cost_by_basis.items()
            if label in {"missing", "unknown", "unallocated"}
        )
        if incomplete:
            costs_trust_pill = _panel_status_pill(f"{incomplete} to reconcile", "warning")
        else:
            costs_trust_pill = _panel_status_pill(
                COST_BASIS_LABELS.get(basis, "Mixed cost bases"), "healthy"
            )

    return {
        "tools_pill": tools_pill,
        "sessions_pill": sessions_pill,
        "unattr_pill": unattr_pill,
        "collisions_pill": collisions_pill,
        "time_pill": time_pill,
        "projects_pill": projects_pill,
        "models_pill": models_pill,
        "budget_pill": budget_pill,
        "costs_trust_pill": costs_trust_pill,
    }


def _wake_context(
    data: PageData, now: datetime, usage_range: UsageRangeOpt, usage_tab: UsageTabOpt
) -> dict[str, str]:
    wake_period = data.wake_period
    is_current_wake = data.is_current_wake
    wake_sessions = data.wake_sessions
    trail_month_sessions = [
        s
        for s in wake_sessions
        if s.start.date().year == wake_period.year and s.start.date().month == wake_period.month
    ]
    trail_active_days = len({s.start.date() for s in trail_month_sessions})
    trail_pill = _panel_status_pill(
        f"{trail_active_days} active day{'s' if trail_active_days != 1 else ''}",
        "muted" if trail_active_days else "warning",
    )

    # v5.18/B22: clamp the prev-month target at the bottom of the calendar.
    # _shift_month(datetime(1, 1, 1), -1) would build year 0 and raise
    # ValueError ("year 0 is out of range"), which previously took down the
    # whole render with an unhandled 500. Don't emit a prev link below the
    # earliest representable month.
    if (wake_period.year, wake_period.month) <= (datetime.min.year, 1):
        wake_prev_href = ""
    else:
        prev_param = _shift_month(wake_period, -1).strftime("%Y-%m")
        wake_prev_href = _dash_href(
            usage_range=usage_range, usage_tab=usage_tab, wake_month=prev_param
        )
    if is_current_wake:
        wake_next_href = ""
    else:
        next_period = _shift_month(wake_period, 1)
        next_param: str | None = next_period.strftime("%Y-%m")
        if (next_period.year, next_period.month) == (now.year, now.month):
            # Don't carry the param when next click lands on "current"; keeps URLs clean.
            next_param = None
        wake_next_href = _dash_href(
            usage_range=usage_range, usage_tab=usage_tab, wake_month=next_param
        )

    return {
        "morse_wake": _morse("WAKE"),
        "wake_month": _e(wake_period.strftime("%B %Y")),
        # Hrefs are not pre-escaped — Jinja autoescape encodes them once; an
        # extra _e() round produces `&amp;amp;` in the rendered output.
        "wake_prev_href": wake_prev_href,
        "wake_next_href": wake_next_href,
        "trail_pill": trail_pill,
        "trail_heatmap": _trail_heatmap_html(wake_sessions, wake_period),
    }
