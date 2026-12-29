"""Inventory, spend, time and attribution tables."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from halyard.ai_log import AiSession
from halyard.budget import BudgetStatus
from halyard.dashboard_ui.common import _e, _panel_macros, _stbl
from halyard.ledger import LedgerSummary
from halyard.reports import (
    CostBucket,
    TimeBucket,
    format_minutes,
)
from halyard.trust import COST_BASIS_LABELS
from halyard.usage import (
    ToolUsageBucket,
    compact_number,
)


def _bar_cell(pct: int, label: str) -> str:
    """Pre-rendered share-bar cell body shared by the model/tool tables."""
    return (
        "<div class='bar-cell'>"
        f"<div class='bar-wrap'><div class='bar' style='width:{pct}%'></div></div>"
        f"<span>{_e(label)}</span></div>"
    )


def _model_table(buckets: Iterable[CostBucket]) -> str:
    bucket_list = list(buckets)
    if not bucket_list:
        return '<p class="empty">No model data yet.</p>'
    # v5.43: Share is input+output token share, not cost share. Cost was the
    # wrong denominator for a panel titled Mix — it answers "where did the
    # money go", drops local and unpriced models out of the comparison, and
    # before v5.41 made every row read 0% because every cost was $0.00.
    # Every session has a token count, so no row leaves this denominator.
    total_work = sum(b.work_tokens for b in bucket_list)
    rows = []
    for bucket in bucket_list:
        pct = int((bucket.work_tokens / total_work) * 100) if total_work else 0
        pct_label = f"{pct}%" if pct > 0 or bucket.work_tokens == 0 else "<1%"
        # The cost cell has three states, and only one of them is a number.
        # v5.41: unpriced — no published rate, so spend is unknown.
        # v5.43: credits — real work billed to a subscription, not the API.
        #        `sum_spend` counts only billing == "api", so this bucket
        #        sums to 0.00; printing that beside 17.4M tokens reads as
        #        free. Share is unaffected: tokens are known either way.
        if not bucket.priced:
            cost_html = (
                '<span class="muted" title="No published rate for this model; '
                'tokens are captured, spend is not priced.">n/a</span>'
            )
        elif bucket.local:
            # A local zero is a measurement, not a gap (v5.41).
            cost_html = (
                '<span title="On-device model — genuinely $0.00, not a missing rate.">$0.00</span>'
            )
        elif not bucket.api_billed and bucket.work_tokens:
            cost_html = (
                '<span class="muted" title="Billed to a subscription or credit '
                "pool, not the API — tokens are counted, dollars are not API "
                'spend.">credits</span>'
            )
        else:
            cost_html = f"${bucket.cost_usd:.2f}"
        rows.append(
            [
                {"html": _e(bucket.label)},
                {"cls": "num", "html": str(bucket.sessions)},
                {"cls": "num", "html": _e(compact_number(bucket.work_tokens))},
                {"cls": "num", "html": cost_html},
                {"html": _bar_cell(pct, pct_label)},
            ]
        )
    return str(
        _panel_macros().data_table(
            "models",
            "t,n,n,n,n",
            ["Model", "Sessions", "Tokens", "Cost", "Share"],
            rows,
        )
    )


def _tool_table(buckets: Iterable[ToolUsageBucket]) -> str:
    bucket_list = list(buckets)
    if not bucket_list:
        return '<p class="empty">No tool data yet.</p>'
    total_sessions = sum(b.sessions for b in bucket_list) or 1
    rows = []
    for bucket in bucket_list:
        pct = int((bucket.sessions / total_sessions) * 100)
        pct_label = f"{pct}%" if pct > 0 or bucket.sessions == 0 else "<1%"
        tok_label = compact_number(bucket.tokens) if bucket.tokens else "—"
        # A "$0.00" cell reads as free work. Tools that report no spend at
        # all get an explicit n/a instead (see ToolUsageBucket.spend_tracked).
        cost_html = (
            f"${bucket.cost_usd:.2f}"
            if bucket.spend_tracked
            else '<span class="muted" title="Tool reports no tokens or cost; '
            'time is captured, spend is not tracked.">n/a</span>'
        )
        rows.append(
            [
                {"html": _e(bucket.tool)},
                {"cls": "num", "html": str(bucket.sessions)},
                {"cls": "num", "html": _e(tok_label)},
                {"cls": "num", "html": cost_html},
                {"html": _bar_cell(pct, pct_label)},
            ]
        )
    return str(
        _panel_macros().data_table(
            "tools",
            "t,n,n,n,n",
            ["Tool", "Sessions", "Tokens", "Cost", "Share"],
            rows,
        )
    )


def _surface_panel(buckets: Iterable[ToolUsageBucket]) -> str:
    return (
        '<article class="panel span-4" data-panel="surface">'
        '<div class="panel-head">'
        "<div>"
        '<p class="eyebrow">Capture</p>'
        "<h2>Surfaces</h2>"
        "</div>"
        "</div>"
        f"{_tool_table(buckets)}"
        "</article>"
    )


def _collisions_panel(collisions: Iterable[object]) -> str:
    """v5.0: per-branch duplicate-effort overlaps with a magnitude bar."""
    from halyard.reports import BranchCollision

    items = [c for c in collisions if isinstance(c, BranchCollision)]
    if not items:
        return '<p class="empty">No overlapping AI effort detected.</p>'

    now = datetime.now()
    max_count = max(c.count for c in items)
    rows = []
    for c in items:
        pct = round(100 * c.count / max_count) if max_count else 0
        mins = int((now - c.latest_end).total_seconds() // 60)
        when = f"{mins}m ago" if mins > 0 else "just now"
        proj = f"{_e(c.project)} · " if c.project else ""
        branch_cell = (
            f"{proj}<strong>{_e(c.branch)}</strong>"
            f"<div class='bar-wrap'><div class='bar bar-collision' "
            f"style='width:{pct}%'></div></div>"
        )
        rows.append(
            [
                {"html": branch_cell},
                {"cls": "num", "html": str(c.count)},
                {"html": _e(", ".join(c.tools))},
                {"cls": "num", "html": _e(when)},
            ]
        )
    return str(
        _panel_macros().data_table(
            "collisions", "t,n,t,n", ["Branch", "Overlaps", "Tools", "Last"], rows
        )
    )


def _bucket_table(buckets: Iterable[CostBucket], label: str) -> str:
    rows = []
    for bucket in buckets:
        rows.append(
            [
                {"html": _e(bucket.label)},
                {"cls": "num", "html": str(bucket.sessions)},
                {"cls": "num", "html": f"${bucket.cost_usd:.2f}"},
            ]
        )
    if not rows:
        return f'<p class="empty">No {label.lower()} data yet.</p>'
    return str(
        _panel_macros().data_table(f"bucket-{label}", "t,n,n", [label, "Sessions", "Cost"], rows)
    )


def _budget_panel(statuses: list[BudgetStatus]) -> str:
    if not statuses:
        return (
            '<p class="empty">No budgets configured.<br>'
            "Run <code>halyard set-budget</code> to add limits.</p>"
        )
    items = []
    for s in statuses:
        month_cls = _budget_class(s.month_spend, s.month_limit)
        day_cls = _budget_class(s.today_spend, s.today_limit)
        bar_pct = _budget_pct(s.month_spend, s.month_limit)
        items.append(
            f"<div class='budget-item'>"
            f"<div class='budget-item-head'>"
            f"<span class='budget-slug'>{_e(s.slug)}</span>"
            f"<span class='badge badge-{_e(month_cls)}'>{_e(month_cls)}</span>"
            f"</div>"
            f"<div class='bar-wrap'><div class='bar bar-{_e(month_cls)}'"
            f" style='width:{bar_pct}%'></div></div>"
            f"<div class='budget-nums'>"
            f"<span>Today <strong class='spend-{_e(day_cls)}'>"
            f"{_fmt_limit(s.today_spend, s.today_limit)}</strong></span>"
            f"<span>Month <strong class='spend-{_e(month_cls)}'>"
            f"{_fmt_limit(s.month_spend, s.month_limit)}</strong></span>"
            f"</div>"
            f"</div>"
        )
    return "<div class='budget-list'>" + "".join(items) + "</div>"


def _costs_panel(ledger: LedgerSummary, *, has_plans: bool) -> str:
    note = (
        ""
        if has_plans
        else '<p class="costs-note">Add <code>ai-plans.toml</code> to allocate plans.</p>'
    )
    rows = []
    for entry in ledger.entries:
        trust_cls = entry.trust.replace("_", "-")
        inferred_marker = (
            ' <span class="inferred-dot" title="Project inferred from timeclock">~</span>'
            if entry.has_inferred_attribution
            else ""
        )
        breakdown = "<br>".join(
            f"{_e(COST_BASIS_LABELS[basis])}"
            + (f" ${amount.usd:.4f}" if basis not in {"missing", "unallocated"} else "")
            + f" ({amount.sessions})"
            for basis, amount in entry.cost_by_basis.items()
        )
        rows.append(
            "<tr>"
            f"<td>{_e(entry.project)}{inferred_marker}</td>"
            f"<td class='num'>{entry.sessions}</td>"
            f"<td class='num'>${entry.direct_usd:.2f}</td>"
            f"<td class='num'>${entry.allocated_usd:.2f}</td>"
            f"<td class='num'><strong>${entry.total_usd:.2f}</strong></td>"
            f"<td><span class='trust trust-{_e(trust_cls)}'>{_e(entry.trust)}</span>"
            f"<br><small>{breakdown}</small></td>"
            "</tr>"
        )
    if not rows:
        return '<p class="empty">No sessions this period.</p>' + note

    footer = (
        f"<tfoot><tr>"
        f"<td><strong>Total</strong></td><td></td>"
        f"<td class='num'><strong>${ledger.total_direct_usd:.2f}</strong></td>"
        f"<td class='num'><strong>${ledger.total_allocated_usd:.2f}</strong></td>"
        f"<td class='num'><strong>${ledger.total_usd:.2f}</strong></td>"
        f"<td></td></tr></tfoot>"
    )
    return (
        _stbl("ledger-full" if has_plans else "ledger", "t,n,n,n,n,t")
        + "<thead><tr><th>Project</th><th>Sessions</th><th>Session amounts</th>"
        "<th>Allocated</th><th>Total</th><th>Cost basis</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody>"
        + footer
        + "</table>"
        + note
    )


def _unattributed_table(sessions: Iterable[AiSession]) -> str:
    rows = []
    for session in list(sessions)[-25:][::-1]:
        rows.append(
            [
                {
                    "sortval": int(session.end.timestamp()),
                    "html": _e(session.end.strftime("%Y-%m-%d %H:%M")),
                },
                {"html": _e(session.tool)},
                {"html": _e(session.model)},
                {"cls": "num", "html": f"{session.input_tokens:,} / {session.output_tokens:,}"},
                {"cls": "num", "html": f"${session.cost_usd:.4f}"},
            ]
        )
    if not rows:
        return '<p class="empty">All hands accounted for. Manifest clean.</p>'
    return str(
        _panel_macros().data_table(
            "sessions-adrift",
            "n,t,x,x,n",
            ["Time", "Tool", "Model", "In / Out", "Cost"],
            rows,
        )
    )


def _time_table(buckets: Iterable[TimeBucket]) -> str:
    rows = []
    for bucket in buckets:
        rows.append(
            [
                {"html": _e(bucket.label)},
                {
                    "cls": "num",
                    "sortval": bucket.minutes,
                    "html": _e(format_minutes(bucket.minutes)),
                },
            ]
        )
    if not rows:
        return (
            '<p class="empty">No human time recorded this month.<br>'
            "Run <code>halyard start &lt;project&gt;</code> to begin tracking.</p>"
        )
    return str(_panel_macros().data_table("timeclock", "t,n", ["Project", "Time"], rows))


def _budget_class(spend: float, limit: float | None) -> str:
    if limit is None or limit <= 0:
        return "ok"
    ratio = spend / limit
    if ratio > 1.0:
        return "over"
    if ratio >= 0.8:
        return "high"
    if ratio >= 0.5:
        return "warn"
    return "ok"


def _budget_pct(spend: float, limit: float | None) -> int:
    if limit is None or limit <= 0:
        return 0
    return min(100, int((spend / limit) * 100))


def _fmt_limit(spend: float, limit: float | None) -> str:
    if limit is None:
        return f"${spend:.2f} / —"
    return f"${spend:.2f} / ${limit:.2f}"
