"""Leverage, review friction and outcomes panel."""

from __future__ import annotations

from datetime import datetime

from halyard import leverage
from halyard.ai_log import AiSession
from halyard.dashboard_ui.common import _e


def _leverage_panel(sessions: list[AiSession], now: datetime) -> str:
    """v3.0 Leverage — engineering-outcome rollup over the last 30 days.

    Shows the answer to "is the AI spend producing engineering leverage?"
    in solo-developer terms: of your AI sessions in the last 30 days,
    how many landed in merged PRs?
    """
    summary = leverage.summarize(sessions, now)
    total = summary.total
    if total == 0:
        return (
            "<div class='leverage-empty'>"
            "<p class='mini-empty'>No sessions in the last 30 days.</p>"
            "</div>"
        )

    merged = summary.merged
    open_ = summary.open_
    closed = summary.closed
    no_pr = summary.none
    unsynced = summary.unsynced

    leverage_pct = summary.pct
    # v5.42: an unmeasured panel takes no colour band. The bands are
    # low/mid/high, and styling "nobody has resolved these yet" as `low`
    # is what made "not checked" read as "failed".
    fill_class = (
        (
            "leverage-high"
            if leverage_pct >= 50
            else ("leverage-mid" if leverage_pct >= 20 else "leverage-low")
        )
        if summary.measured
        else "leverage-unmeasured"
    )

    rows = [
        ("Merged", merged, "leverage-merged"),
        ("Open", open_, "leverage-open"),
        ("Closed unmerged", closed, "leverage-closed"),
        ("No PR", no_pr, "leverage-nopr"),
        ("Not synced", unsynced, "leverage-unsynced"),
    ]
    row_html = "".join(
        "<div class='leverage-row'>"
        f"<span class='leverage-label {cls}'>{_e(label)}</span>"
        f"<strong>{count}</strong>"
        f"<small>{int(count * 100 / total)}%</small>"
        "</div>"
        for label, count, cls in rows
    )

    hint = ""
    if unsynced > 0:
        hint = (
            "<p class='leverage-hint'>"
            "Run <code>halyard outcome sync</code> to resolve unsynced sessions."
            "</p>"
        )

    # v3.1: one-line review-friction summary, only when data exists
    # (R6 — absent friction must render exactly as v3.0, no empty slot).
    friction = ""
    parts = []
    if summary.median_time_to_merge_s is not None:
        parts.append(
            f"median time-to-merge {leverage.humanize_seconds(summary.median_time_to_merge_s)}"
        )
    if summary.median_review_comments is not None:
        parts.append(f"median {summary.median_review_comments} review comments")
    if parts:
        friction = f"<p class='leverage-friction'>{_e(' · '.join(parts))}</p>"

    # v3.2: one-line struggle summary, only when tool-call data exists.
    # Rejections rendered via the shared R3 phrase — never a bare 0.
    struggle_html = ""
    st = leverage.summarize_struggle(sessions, now)
    if st.tool_error_total is not None:
        seg = f"{st.tool_error_total} tool errors"
        if st.tool_error_rate is not None:
            seg += f" ({st.tool_error_rate:.0%})"
        seg += " · " + leverage.render_rejection_phrase(st)
        struggle_html = f"<p class='leverage-struggle'>{_e(seg)}</p>"

    # v3.4: MCP capability line, only when ≥1 session has usage data.
    mcp_html = ""
    mcp = leverage.summarize_mcp(sessions, now)
    if mcp is not None:
        mcp_html = f"<p class='leverage-mcp'>{_e(leverage.render_mcp_phrase(mcp))}</p>"

    # v5.42: an unresolved window shows an em dash and says so, rather than
    # a percentage. "Nobody looked" and "nothing shipped" must not render
    # as the same grey 0%.
    if summary.measured:
        headline = f"{leverage_pct}%"
        caption = (
            f"<strong>{merged}</strong> of <strong>{summary.resolved}</strong> "
            "resolved sessions landed in merged PRs"
        )
    else:
        headline = "—"
        caption = (
            f"No outcome resolved yet for any of <strong>{total}</strong> "
            "sessions — this is not a score of zero"
        )

    return (
        "<div class='leverage-grid'>"
        "<div class='leverage-headline'>"
        f"<div class='leverage-pct {fill_class}'>{headline}</div>"
        f"<div class='leverage-caption'>{caption}</div>"
        f"{friction}"
        f"{struggle_html}"
        f"{mcp_html}"
        "</div>"
        f"<div class='leverage-rows'>{row_html}</div>"
        f"{hint}"
        "</div>"
    )
