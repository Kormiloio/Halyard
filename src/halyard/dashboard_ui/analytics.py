"""Usage controls, per-model charts and activity heatmap."""

from __future__ import annotations

from halyard.dashboard_ui.common import _e, _hour_label, _stbl
from halyard.dashboard_ui.data import UsageRangeOpt, UsageTabOpt
from halyard.usage import (
    DailyUsageBucket,
    ModelUsageBucket,
    UsageAnalytics,
    compact_number,
)

# ---------------------------------------------------------------------------
# v2.23 Usage Analytics: range + tab segmented controls and models tab
# ---------------------------------------------------------------------------

# 8-colour stable palette for per-model bars. Tuned to be readable on both
# the dark and light themes; the last entry is "Other" / fallback.
_MODEL_PALETTE = [
    "#5cd28b",  # green
    "#5b9cf3",  # blue
    "#f3bf5b",  # gold
    "#d2675c",  # red
    "#b07cf3",  # purple
    "#5fd7d2",  # teal
    "#f389b0",  # pink
    "#b09060",  # tan / Other
]
_PALETTE_OTHER = _MODEL_PALETTE[-1]
_PALETTE_BUCKETS = _MODEL_PALETTE[:-1]


def _color_for_model(model: str, index_in_top: int | None) -> str:
    """Stable colour per model.

    Top-N models receive their position-indexed colour (so order is
    deterministic per render). Models outside the top-N share the
    "Other" fallback.
    """
    if index_in_top is None or index_in_top >= len(_PALETTE_BUCKETS):
        return _PALETTE_OTHER
    return _PALETTE_BUCKETS[index_in_top]


def _dash_href(
    *,
    usage_range: UsageRangeOpt,
    usage_tab: UsageTabOpt,
    wake_month: str | None = None,
) -> str:
    """Build a ``?range=…&tab=…[&month=YYYY-MM]`` href that preserves panel state."""
    from urllib.parse import urlencode

    params: list[tuple[str, str]] = [("range", usage_range), ("tab", usage_tab)]
    if wake_month:
        params.append(("month", wake_month))
    return "?" + urlencode(params)


def _range_control(
    current: UsageRangeOpt, tab: UsageTabOpt, *, wake_month: str | None = None
) -> str:
    """Render a three-button segmented control for the Usage range window."""
    opts: list[tuple[UsageRangeOpt, str]] = [("7d", "7d"), ("30d", "30d"), ("all", "All")]
    parts = []
    for key, label in opts:
        cls = "pill pill-segment"
        if key == current:
            cls += " pill-active"
        href = _dash_href(usage_range=key, usage_tab=tab, wake_month=wake_month)
        parts.append(f"<a class='{cls}' href='{href}'>{_e(label)}</a>")
    return "<div class='segment-group' role='group' aria-label='Range'>" + "".join(parts) + "</div>"


def _tab_control(
    current: UsageTabOpt, usage_range: UsageRangeOpt, *, wake_month: str | None = None
) -> str:
    """Render an Overview/Models segmented control."""
    opts: list[tuple[UsageTabOpt, str]] = [("overview", "Overview"), ("models", "Models")]
    parts = []
    for key, label in opts:
        cls = "pill pill-segment"
        if key == current:
            cls += " pill-active"
        href = _dash_href(usage_range=usage_range, usage_tab=key, wake_month=wake_month)
        parts.append(f"<a class='{cls}' href='{href}'>{_e(label)}</a>")
    return "<div class='segment-group' role='group' aria-label='Tab'>" + "".join(parts) + "</div>"


def _usage_models_panel(usage: UsageAnalytics) -> str:
    """Models tab: daily stacked-bar chart + extended model table."""
    days = usage.daily
    if not days or usage.summary.total_tokens <= 0:
        return (
            "<div class='usage-models-tab'>"
            "<p class='mini-empty'>No token data in the selected range.</p>"
            "</div>"
        )

    # Establish per-model colour and rank by total tokens.
    by_model = usage.by_model
    model_index = {m.model: i for i, m in enumerate(by_model[: len(_PALETTE_BUCKETS)])}

    chart_html = _daily_model_chart(usage, model_index)
    legend_html = _model_legend(by_model, model_index)
    table_html = _model_breakdown_table(by_model, model_index)

    return (
        "<div class='usage-models-tab'>"
        f"<div class='usage-models-chart'>{chart_html}</div>"
        f"{legend_html}"
        f"<div class='usage-models-table'>{table_html}</div>"
        "</div>"
    )


def _daily_model_chart(usage: UsageAnalytics, model_index: dict[str, int]) -> str:
    """Render an SVG stacked bar chart: x = day, y = in+out tokens, stack = model.

    v2.64: uses the *real* per-day per-model input/output split now
    retained in ``DailyUsageBucket.model_io`` (multi-model aware) — no
    longer the window-wide proportional approximation. Each segment is
    that model's actual in+out for that day and the tooltip states the
    true number.
    """
    days = usage.daily

    def _day_io(d: DailyUsageBucket) -> int:
        return sum(i + o for i, o in d.model_io.values())

    max_tokens = max((_day_io(d) for d in days), default=0)
    if max_tokens <= 0:
        return "<p class='mini-empty'>No token data.</p>"

    bars = []
    width = 720
    height = 160
    pad_left = 40
    pad_bottom = 24
    chart_w = width - pad_left - 12
    chart_h = height - pad_bottom - 8
    bar_w = max(2, chart_w / max(1, len(days)))

    # Y axis lines
    y_lines = []
    for frac, label in [
        (0, "0"),
        (0.5, compact_number(int(max_tokens * 0.5))),
        (1.0, compact_number(max_tokens)),
    ]:
        y = chart_h - frac * chart_h + 8
        y_lines.append(
            f"<line x1='{pad_left}' y1='{y}' x2='{pad_left + chart_w}' y2='{y}' "
            f"stroke='rgba(255,255,255,0.06)' stroke-width='1'/>"
            f"<text x='{pad_left - 6}' y='{y + 3}' fill='rgba(255,255,255,0.5)' "
            f"font-size='10' text-anchor='end'>{_e(label)}</text>"
        )

    for i, day in enumerate(days):
        x = pad_left + i * bar_w
        day_io = _day_io(day)
        if day_io <= 0:
            continue
        # Stack segments per model using REAL per-day per-model in+out.
        # Rank order follows by_model so colours are stable across days.
        running_top = 0.0
        bar_total_h = (day_io / max_tokens) * chart_h
        ranked = [m.model for m in usage.by_model if m.model in day.model_io]
        ranked += [m for m in day.model_io if m not in ranked]
        for model in ranked:
            m_in, m_out = day.model_io[model]
            seg_val = m_in + m_out
            if seg_val <= 0:
                continue
            seg_h = (seg_val / day_io) * bar_total_h
            color = _color_for_model(model, model_index.get(model))
            y = chart_h - bar_total_h + running_top + 8
            bars.append(
                f"<rect x='{x}' y='{y}' width='{max(1, bar_w - 1)}' height='{seg_h:.2f}' "
                f"fill='{color}' opacity='0.9'>"
                f"<title>{_e(day.day.isoformat())} · {_e(model)} · "
                f"{compact_number(seg_val)} tok "
                f"(in {compact_number(m_in)} · out {compact_number(m_out)})</title>"
                f"</rect>"
            )
            running_top += seg_h

    # X axis: first, middle, last day label
    x_labels = []
    if days:
        labels_idx = sorted({0, len(days) // 2, len(days) - 1})
        for i in labels_idx:
            x = pad_left + i * bar_w + bar_w / 2
            x_labels.append(
                f"<text x='{x:.2f}' y='{height - 6}' fill='rgba(255,255,255,0.5)' "
                f"font-size='10' text-anchor='middle'>{_e(days[i].day.strftime('%b %d'))}</text>"
            )

    svg = (
        f"<svg viewBox='0 0 {width} {height}' role='img' "
        f"aria-label='Daily token volume by model'>"
        + "".join(y_lines)
        + "".join(bars)
        + "".join(x_labels)
        + "</svg>"
    )
    return svg


def _model_legend(by_model: list[ModelUsageBucket], model_index: dict[str, int]) -> str:
    if not by_model:
        return ""
    items = []
    for m in by_model[: len(_PALETTE_BUCKETS)]:
        color = _color_for_model(m.model, model_index.get(m.model))
        share = round(m.token_share * 100)
        items.append(
            f"<span class='legend-item'><span class='legend-swatch' "
            f"style='background:{color}'></span>{_e(m.model)} "
            f"<small>in {_e(compact_number(m.input_tokens))} · "
            f"out {_e(compact_number(m.output_tokens))} · {share}%</small></span>"
        )
    if len(by_model) > len(_PALETTE_BUCKETS):
        items.append(
            f"<span class='legend-item'><span class='legend-swatch' "
            f"style='background:{_PALETTE_OTHER}'></span>Other</span>"
        )
    return "<div class='usage-models-legend'>" + "".join(items) + "</div>"


def _model_breakdown_table(by_model: list[ModelUsageBucket], model_index: dict[str, int]) -> str:
    if not by_model:
        return "<p class='mini-empty'>No model usage.</p>"
    rows = []
    for m in by_model:
        color = _color_for_model(m.model, model_index.get(m.model))
        pct = int(m.token_share * 100)
        rows.append(
            "<tr>"
            f"<td><span class='legend-swatch' style='background:{color}'></span>"
            f"<span class='model-name'>{_e(m.model)}</span></td>"
            f"<td class='num'>{m.sessions:,}</td>"
            f"<td class='num'>{compact_number(m.tokens)}</td>"
            f"<td class='num'>{pct}%</td>"
            f"<td class='num'>${m.cost_usd:.4f}</td>"
            "</tr>"
        )
    return (
        _stbl("usage-models", "t,n,n,n,n", "usage-models-rows")
        + "<thead><tr><th>Model</th><th class='num'>Sessions</th>"
        "<th class='num'>Tokens</th><th class='num'>Share</th>"
        "<th class='num'>Cost</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table>"
    )


def _usage_panel(usage: UsageAnalytics) -> str:
    summary = usage.summary
    peak = "—" if summary.peak_hour is None else _hour_label(summary.peak_hour)
    favorite = summary.favorite_model or "—"
    warnings = []
    if summary.unattributed_sessions:
        warnings.append(f"{summary.unattributed_sessions} unattributed")
    if summary.token_data_missing_sessions:
        warnings.append(f"{summary.token_data_missing_sessions} missing tokens")
    warning_html = (
        "<div class='usage-warnings'>"
        + "".join(f"<span class='pill pill-warning'>{_e(w)}</span>" for w in warnings)
        + "</div>"
        if warnings
        else ""
    )

    msg_detail = (
        f"{summary.message_data_missing_sessions} missing"
        if summary.message_data_missing_sessions
        else "user + assistant"
    )
    stats = [
        ("Sessions", f"{summary.sessions:,}", "captured"),
        ("Messages", compact_number(summary.total_messages), msg_detail),
        ("Tokens", compact_number(summary.total_tokens), "in + out + cache"),
        ("Active days", f"{summary.active_days}", "in range"),
        ("Current streak", f"{summary.current_streak_days}d", "consecutive"),
        ("Longest streak", f"{summary.longest_streak_days}d", "in range"),
        ("Peak hour", peak, "session starts"),
        ("Favorite model", favorite, "by token volume"),
        ("Cost", f"${summary.total_cost_usd:.2f}", "API session amounts"),
    ]
    stat_html = "".join(
        "<div class='usage-stat'>"
        f"<span>{_e(label)}</span><strong>{_e(value)}</strong><small>{_e(detail)}</small>"
        "</div>"
        for label, value, detail in stats
    )
    return (
        "<div class='usage-grid'>"
        f"<div class='usage-stats'>{stat_html}</div>"
        f"<div class='usage-activity'><strong>Activity</strong>{_activity_heatmap(usage)}</div>"
        f"<div class='usage-models'><strong>Models</strong>{_usage_model_rows(usage)}</div>"
        f"<div class='usage-tools'><strong>Tools</strong>{_usage_tool_rows(usage)}</div>"
        f"{warning_html}"
        f"{_usage_flavour_line(usage)}"
        "</div>"
    )


def _usage_flavour_line(usage: UsageAnalytics) -> str:
    """A single, deliberately non-authoritative fun comparison.

    Dashboard-only (this function is never called from report/invoice
    renderers — those are the trust-bearing surfaces). Clearly labelled
    so it can never be mistaken for a billable figure.
    """
    total = usage.summary.total_tokens
    if total <= 0:
        return ""
    # ~750 words/page, ~1.3 tokens/word ≈ 1,000 tokens/page; a novel ≈ 100k tokens.
    novels = total / 100_000
    if novels >= 0.1:
        approx = f"≈ {novels:.1f} novels' worth of text"
    else:
        approx = f"≈ {int(total / 1000):,} pages' worth of text"
    return (
        "<p class='usage-flavour'><small>"
        f"for fun · not billable — {_e(approx)} flowed through your tools"
        "</small></p>"
    )


def _activity_heatmap(usage: UsageAnalytics) -> str:
    # Range-aware: usage.daily is already bounded to the selected
    # 7d/30d/all window by build_usage_analytics — render all of it
    # (contribution-graph style) rather than a hardcoded 30.
    days = usage.daily
    max_tokens = max((day.tokens for day in days), default=0)
    cells = []
    for day in days:
        level = _activity_level(day.tokens, day.sessions, max_tokens)
        title = (
            f"{day.day.isoformat()}: {day.sessions} sessions, "
            f"{day.tokens:,} tokens, ${day.cost_usd:.4f}"
        )
        missing = " usage-cell-missing" if day.has_missing_token_data and day.tokens == 0 else ""
        cells.append(
            f"<span class='usage-cell usage-l{level}{missing}' title='{_e(title)}' "
            f"aria-label='{_e(title)}'></span>"
        )
    legend = (
        "<div class='usage-heatmap-legend'><small>less</small>"
        + "".join(f"<span class='usage-cell usage-l{lvl}'></span>" for lvl in range(5))
        + "<small>more</small></div>"
    )
    return "<div class='usage-heatmap'>" + "".join(cells) + "</div>" + legend


def _activity_level(tokens: int, sessions: int, max_tokens: int) -> int:
    if tokens <= 0 and sessions <= 0:
        return 0
    if max_tokens <= 0:
        return 1
    ratio = tokens / max_tokens
    if ratio >= 0.75:
        return 4
    if ratio >= 0.4:
        return 3
    if ratio >= 0.15:
        return 2
    return 1


def _usage_model_rows(usage: UsageAnalytics) -> str:
    if not usage.by_model:
        return "<p class='mini-empty'>No model usage.</p>"
    rows = []
    for bucket in usage.by_model[:5]:
        pct = int(bucket.token_share * 100)
        rows.append(
            "<div class='usage-row'>"
            f"<span>{_e(bucket.model)}</span>"
            f"<div class='bar-wrap'><div class='bar' style='width:{pct}%'></div></div>"
            f"<small>{_e(compact_number(bucket.tokens))} · {pct}%</small>"
            "</div>"
        )
    return "<div class='usage-list'>" + "".join(rows) + "</div>"


def _usage_tool_rows(usage: UsageAnalytics) -> str:
    if not usage.by_tool:
        return "<p class='mini-empty'>No tool usage.</p>"
    rows = []
    for bucket in usage.by_tool:
        pct = int(bucket.session_share * 100)
        tok_label = f" · {compact_number(bucket.tokens)}tok" if bucket.tokens else ""
        rows.append(
            "<div class='usage-row'>"
            f"<span>{_e(bucket.tool)}</span>"
            f"<div class='bar-wrap'><div class='bar bar-ok' style='width:{pct}%'></div></div>"
            f"<small>{bucket.sessions}{tok_label} · {pct}%</small>"
            "</div>"
        )
    return "<div class='usage-list'>" + "".join(rows) + "</div>"
