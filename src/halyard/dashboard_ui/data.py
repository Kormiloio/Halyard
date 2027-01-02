"""Resolve reporting windows independently of presentation and HTTP."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from halyard.ai_log import AiSession
from halyard.ai_plans import read_ai_plans
from halyard.budget import BudgetStatus, budget_status
from halyard.ledger import LedgerSummary, build_ledger
from halyard.reports import (
    AiReport,
    DashboardState,
    build_ai_report,
    parse_timeclock,
)
from halyard.trust import aggregate_trust, session_trust
from halyard.usage import (
    UsageAnalytics,
    UsageRangeKey,
    build_usage_analytics,
)

UsageRangeOpt = UsageRangeKey
UsageTabOpt = Literal["overview", "models"]


@dataclass(frozen=True)
class PageData:
    usage: UsageAnalytics
    inventory: AiReport
    budgets: list[BudgetStatus]
    ledger: LedgerSummary
    has_plans: bool
    api_cost_basis: str
    wake_period: datetime
    wake_sessions: list[AiSession]
    is_current_wake: bool


def build_page_data(
    state: DashboardState, *, usage_range: UsageRangeOpt, wake_month: str | None
) -> PageData:
    """Keep the selected range, calendar spend, inventory and Wake independent."""
    report = state.report
    usage = build_usage_analytics(state.all_sessions, range_key=usage_range, now=state.generated_at)

    # Inventory includes projects outside the calendar month used for spend.
    inventory = build_ai_report(state.project_dir, all_time=True, sessions=state.all_sessions)

    # Budget data
    budgets = budget_status()

    # Ledger / trust data
    plans = read_ai_plans(state.project_dir)
    tc_entries = parse_timeclock(state.project_dir / "time.timeclock")
    now = state.generated_at
    ledger = build_ledger(report.sessions, plans, tc_entries, year=now.year, month=now.month)
    api_cost_basis = aggregate_trust(
        session_trust(s) for s in report.sessions if s.billing == "api" and s.cost_usd > 0
    )
    wake_period = _resolve_wake_period(wake_month, now)
    is_current_wake = (wake_period.year, wake_period.month) == (now.year, now.month)
    wake_sessions = (
        report.sessions
        if is_current_wake
        else [
            s
            for s in state.all_sessions
            if s.start.year == wake_period.year and s.start.month == wake_period.month
        ]
    )
    return PageData(
        usage=usage,
        inventory=inventory,
        budgets=budgets,
        ledger=ledger,
        has_plans=bool(plans),
        api_cost_basis=api_cost_basis,
        wake_period=wake_period,
        wake_sessions=wake_sessions,
        is_current_wake=is_current_wake,
    )


def _resolve_wake_period(raw: str | None, now: datetime) -> datetime:
    """Parse ``YYYY-MM``; fall back to ``now``'s month on bad / future input."""
    if not raw:
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    try:
        year_s, month_s = raw.split("-", 1)
        year = int(year_s)
        month = int(month_s)
        if not (1 <= month <= 12):
            raise ValueError
        candidate = datetime(year, month, 1)
    except (ValueError, TypeError):
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    current = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if candidate > current:
        return current
    return candidate
