"""Overview charts and KPI panels."""

from __future__ import annotations

import math
from collections.abc import Iterable

from halyard.dashboard_ui.analytics import _activity_heatmap
from halyard.dashboard_ui.common import _e, _hour_label
from halyard.reports import (
    DashboardState,
)
from halyard.usage import (
    UsageAnalytics,
    compact_number,
    overview_breakdown,
)

# --------------------------------------------------------------------------- #
# v5.7: inline-SVG chart helpers (offline-first; no JS charting dependency)
# --------------------------------------------------------------------------- #
_CHART_PALETTE = (
    "#4fd1c5",
    "#63b3ed",
    "#b794f4",
    "#f6ad55",
    "#fc8181",
    "#68d391",
    "#76e4f7",
    "#f687b3",
    "#a0aec0",
)


def _svg_donut(
    segments: list[tuple[str, float, str]],
    *,
    size: int = 180,
    thick: int = 30,
    center_top: str = "",
    center_sub: str = "",
) -> str:
    """A donut chart as inline SVG. ``segments`` = (label, value, color)."""
    r = (size - thick) / 2
    cx = cy = size / 2
    circ = 2 * math.pi * r
    total = sum(v for _, v, _ in segments) or 1.0
    arcs = []
    offset = 0.0
    for _label, value, color in segments:
        dash = (value / total) * circ
        arcs.append(
            f"<circle cx='{cx}' cy='{cy}' r='{r:.1f}' fill='none' "
            f"stroke='{_e(color)}' stroke-width='{thick}' "
            f"stroke-dasharray='{dash:.2f} {circ - dash:.2f}' "
            f"stroke-dashoffset='{-offset:.2f}' transform='rotate(-90 {cx} {cy})' />"
        )
        offset += dash
    return (
        f"<svg viewBox='0 0 {size} {size}' width='{size}' height='{size}' "
        f"class='svg-donut' role='img'>{''.join(arcs)}"
        f"<text x='{cx}' y='{cy - 2}' text-anchor='middle'"
        f" class='donut-top'>{_e(center_top)}</text>"
        f"<text x='{cx}' y='{cy + 16}' text-anchor='middle'"
        f" class='donut-sub'>{_e(center_sub)}</text>"
        "</svg>"
    )


def _svg_area(
    values: list[float],
    *,
    w: int = 600,
    h: int = 160,
    color: str = "#4fd1c5",
    fill: str = "rgba(79,209,197,.16)",
) -> str:
    """An area+line trend chart as inline SVG."""
    if not values:
        return "<p class='empty'>no data</p>"
    n = len(values)
    mx = max(values) or 1.0
    pad = 6
    iw, ih = w - pad * 2, h - pad * 2
    pts: list[tuple[float, float]] = []
    for i, v in enumerate(values):
        x = pad + (iw * (i / (n - 1)) if n > 1 else iw / 2)
        y = pad + ih - (v / mx) * ih
        pts.append((x, y))
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = (
        f"M{pts[0][0]:.1f} {h - pad:.1f} L"
        + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        + f" L{pts[-1][0]:.1f} {h - pad:.1f} Z"
    )
    return (
        f"<svg viewBox='0 0 {w} {h}' width='100%' height='{h}' "
        f"preserveAspectRatio='none' class='svg-area'>"
        f"<path d='{area}' fill='{fill}'/>"
        f"<path d='{line}' fill='none' stroke='{_e(color)}' stroke-width='2'/></svg>"
    )


def _svg_stacked_bar(parts: list[tuple[str, int, str]]) -> str:
    """A single part-to-whole horizontal bar + legend as inline SVG/HTML."""
    total = sum(v for _, v, _ in parts) or 1
    segs = "".join(
        f"<span class='sb-seg' title='{_e(lbl)}: {v}' "
        f"style='width:{100 * v / total:.1f}%;background:{_e(c)}'></span>"
        for lbl, v, c in parts
        if v
    )
    keys = "".join(
        f"<span class='sb-key'><span class='dot' style='background:{_e(c)}'></span>"
        f"{_e(lbl)} {v}</span>"
        for lbl, v, c in parts
    )
    return f"<div class='sbar'>{segs}</div><div class='sb-legend'>{keys}</div>"


def _chart_legend(segments: list[tuple[str, float, str]], fmt: object) -> str:
    rows = "".join(
        f"<li><span class='dot' style='background:{_e(c)}'></span>"
        f"<span class='lg-label'>{_e(lbl)}</span>"
        f"<span class='lg-val'>{_e(fmt(v))}</span></li>"  # type: ignore[operator]
        for lbl, v, c in segments
    )
    return f"<ul class='chart-legend'>{rows}</ul>"


def _chart_hbars(rows: list[tuple[str, float]], fmt: object, color: str = "#b794f4") -> str:
    mx = max((v for _, v in rows), default=0.0) or 1.0
    out = "".join(
        f"<div class='cbar'><span class='cb-label'>{_e(label)}</span>"
        f"<span class='cb-track'><span class='cb-fill' "
        f"style='width:{int(100 * value / mx)}%;background:{_e(color)}'></span></span>"
        f"<span class='cb-val'>{_e(fmt(value))}</span></div>"  # type: ignore[operator]
        for label, value in rows
    )
    return out or "<p class='empty'>no data</p>"


def _ov_usd(v: float) -> str:
    return f"${v:,.0f}" if v >= 100 else f"${v:.2f}"


def _donut_segments(values: Iterable[tuple[str, float]]) -> list[tuple[str, float, str]]:
    """Keep the full denominator while limiting the legend to six named models."""
    ranked = sorted(((name, v) for name, v in values if v > 0), key=lambda pair: -pair[1])
    segments = ranked[:6]
    if len(ranked) > 6:
        segments.append(("Other", math.fsum(value for _, value in ranked[6:])))
    return [(name, value, _CHART_PALETTE[i]) for i, (name, value) in enumerate(segments)]


def _overview_panels(state: DashboardState, usage: UsageAnalytics) -> str:
    """Render Overview charts for the selected usage window."""
    s = usage.summary
    cost_segs = _donut_segments((b.model, b.cost_usd) for b in usage.by_model)
    tok_segs = _donut_segments((b.model, b.tokens) for b in usage.by_model)
    breakdown = overview_breakdown(state.all_sessions, usage.range)
    daily_tokens = [float(d.tokens) for d in usage.daily]

    peak = "—" if s.peak_hour is None else _hour_label(s.peak_hour)
    work_tokens = s.total_input_tokens + s.total_output_tokens
    kpi_body = (
        "<div class='kpi-strip'>"
        f"<span><b>{_ov_usd(s.total_cost_usd)}</b> cost</span>"
        f"<span><b>{s.sessions:,}</b> sessions</span>"
        f"<span><b>{_e(compact_number(work_tokens))}</b> work tokens</span>"
        f"<span><b>{s.active_days}</b> active days</span>"
        f"<span><b>{_e(peak)}</b> peak hr</span>"
        "</div>"
    )
    cost_body = (
        "<div class='donut-wrap'>"
        + _svg_donut(cost_segs, center_top=_ov_usd(s.total_cost_usd), center_sub="total")
        + _chart_legend(cost_segs, _ov_usd)
        + "</div>"
    )
    mix_body = (
        "<div class='donut-wrap'>"
        + _svg_donut(tok_segs, size=150, thick=24)
        + _chart_legend(tok_segs, compact_number)
        + "</div>"
    )
    outcome_parts = [
        ("shipped", breakdown.shipped, "#68d391"),
        ("open", breakdown.open_prs, "#63b3ed"),
        ("closed", breakdown.closed, "#fc8181"),
        ("no PR", breakdown.without_pr, "#4a5568"),
    ]

    return (
        _panel_article(
            "ov-kpis",
            "Overview",
            f"At a glance · {_e(usage.range.label)}",
            kpi_body,
            span="span-12",
            cls="panel-compact",
        )
        + _panel_article("ov-cost", "Overview", "Where the money went", cost_body, span="span-6")
        + _panel_article("ov-models", "Overview", "Model mix · tokens", mix_body, span="span-6")
        + _panel_article(
            "ov-trend",
            "Overview",
            f"Tokens over time · {len(daily_tokens)}d",
            _svg_area(daily_tokens, h=170),
            span="span-12",
        )
        + _panel_article("ov-activity", "Overview", "Activity", _activity_heatmap(usage))
        + _panel_article(
            "ov-projects",
            "Overview",
            f"Top projects by API cost · {_e(usage.range.label)}",
            _chart_hbars(breakdown.projects, _ov_usd),
        )
        + _panel_article(
            "ov-outcomes",
            "Overview",
            f"Outcomes · {_e(usage.range.label)}",
            _svg_stacked_bar(outcome_parts),
        )
    )


def _panel_article(
    panel_id: str,
    eyebrow: str,
    title: str,
    body: str,
    *,
    span: str = "span-4",
    tab: str = "overview",
    cls: str = "",
) -> str:
    classes = f"panel {span}{(' ' + cls) if cls else ''}"
    return (
        f'<article class="{classes}" data-panel="{_e(panel_id)}" data-tab="{_e(tab)}">'
        '<div class="panel-head"><div>'
        f'<p class="eyebrow">{_e(eyebrow)}</p><h2>{_e(title)}</h2></div></div>'
        f"{body}</article>"
    )
