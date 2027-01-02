"""Health indicators, timer metrics and session rows."""

from __future__ import annotations

from collections.abc import Iterable

from halyard.ai_log import AiSession
from halyard.dashboard_ui.common import _duration_str, _e, _panel_macros, _tool_icon
from halyard.reports import (
    DashboardState,
)


def _overall_health(state: DashboardState) -> str:
    statuses = {check.status for check in state.health}
    if "error" in statuses:
        return "error"
    if "warning" in statuses:
        return "warning"
    return "healthy"


def _failing_checks(health: object) -> list[object]:
    checks = health if isinstance(health, list) else []
    return [c for c in checks if getattr(c, "status", "") in ("warning", "error")]


def _health_pill_title(health: object) -> str:
    failing = _failing_checks(health)
    if not failing:
        return "All systems healthy"
    n = len(failing)
    noun = "check needs" if n == 1 else "checks need"
    return f"{n} {noun} attention — click for detail"


def _health_popup(health: object) -> str:
    failing = _failing_checks(health)
    if not failing:
        body = '<p class="health-popup-ok">✓ All systems healthy.</p>'
    else:
        rows = []
        for c in failing:
            status = _e(getattr(c, "status", ""))
            label = _e(getattr(c, "label", ""))
            detail = _e(getattr(c, "detail", ""))
            rows.append(
                f'<div class="health-popup-row">'
                f'<span class="dot dot-{status}"></span>'
                f"<div><strong>{label}</strong>"
                f'<p class="health-popup-detail">{detail}</p></div></div>'
            )
        rows.append(
            '<p class="health-popup-fix">For full diagnostics and how to '
            "fix each item, run <code>halyard doctor</code> in your terminal.</p>"
        )
        body = "".join(rows)
    return f"""
    <div id="health-popup" class="health-popup" hidden role="dialog" aria-label="System health">
      <div class="health-popup-backdrop" data-health-close></div>
      <div class="health-popup-card">
        <div class="health-popup-head">
          <strong>System Health</strong>
          <button type="button" class="health-popup-x" data-health-close
            aria-label="Close">✕</button>
        </div>
        <div class="health-popup-body">{body}</div>
      </div>
    </div>"""


def _metric(label: str, value: str, detail: str, tone: str, panel_id: str) -> str:
    return f"""
      <article class="metric metric-{tone}" data-panel="{panel_id}" data-hub-fragment="{panel_id}">
        <span>{_e(label)}</span>
        <strong>{_e(value)}</strong>
        <small>{_e(detail)}</small>
      </article>
    """


def _timer_metric(active_timer: object, collision: object = None) -> str:
    from halyard.reports import ActiveTimer, TimerCollision

    timer = active_timer if isinstance(active_timer, ActiveTimer) else None
    coll = collision if isinstance(collision, TimerCollision) else None
    collision_html = ""
    if coll:
        m = coll.seconds_ago // 60
        time_str = f"{m}m ago" if m > 0 else "just now"
        collision_html = f"""
            <div class="collision-alert">
                <span>⚠️ Collision</span>
                <small>Branch '{_e(coll.branch)}' busy ({_e(coll.tool)}) {time_str}</small>
            </div>
            """

    if timer:
        controls = (
            f'<form class="timer-form" method="post" action="/api/stop">'
            f'<button class="btn btn-stop" type="submit">&#9632; Stop {_e(timer.slug)}</button>'
            f"</form>"
        )
        value = _e(timer.slug)
        detail = _e(f"{timer.elapsed_label} elapsed")
    else:
        controls = (
            '<form class="timer-form" method="post" action="/api/start">'
            '<input class="timer-input" name="project" placeholder="client/project" required>'
            '<button class="btn btn-start" type="submit">&#9654; Start</button>'
            "</form>"
        )
        value = "⚓  at anchor"
        detail = ""

    return f"""
      <article class="metric metric-focus" data-panel="timer" data-hub-fragment="timer">
        <span>Active Project</span>
        <strong>{value}</strong>
        <small>{detail}</small>
        {collision_html}
        {controls}
      </article>
    """


def _sessions_table(sessions: Iterable[AiSession]) -> str:
    rows = []
    deduped = [s for s in sessions if s.end > s.start]
    # Always include the most recent session from each tool so e.g. Codex
    # is never buried by a flood of Claude Code sessions.
    latest_per_tool: dict[str, AiSession] = {}
    for s in deduped:
        if s.tool not in latest_per_tool or s.end > latest_per_tool[s.tool].end:
            latest_per_tool[s.tool] = s
    recent = deduped[-25:]
    recent_ids = {id(r) for r in recent}
    pinned_missing = [s for s in latest_per_tool.values() if id(s) not in recent_ids]
    combined = sorted(recent + pinned_missing, key=lambda s: s.end)[-25:]
    for session in combined[::-1]:
        css_key, emoji = _tool_icon(session.tool)
        dur = _duration_str(session.end - session.start)
        health = _health_badge(session)
        branch_tag = (
            f"<br><small class='muted'>{_e(session.branch)}</small>" if session.branch else ""
        )
        rows.append(
            [
                {"html": _e(session.end.strftime("%H:%M"))},
                {"html": f"<span class='tool-icon tool-{_e(css_key)}'>{emoji}</span>"},
                {"html": f"{_e(session.project or '(unattributed)')}{branch_tag}"},
                {"html": _e(session.model)},
                {"cls": "num", "html": _e(dur)},
                {
                    "cls": "num",
                    "sortval": session.input_tokens + session.output_tokens,
                    "html": f"{session.input_tokens:,} / {session.output_tokens:,}",
                },
                {"cls": "num", "html": f"${session.cost_usd:.4f}"},
                {"cls": "num", "sev": _session_sev(session), "html": health},
            ]
        )
    if not rows:
        return (
            '<p class="empty">No AI sessions captured this period.<br>'
            "Start Claude Code, Cursor, or Gemini CLI in this directory.</p>"
        )
    return str(
        _panel_macros().data_table(
            "recent-sessions",
            "m,x,x,x,x,n,n,s",
            ["Time", "Tool", "Project", "Model", "Dur", "In / Out", "Cost", "Health"],
            rows,
        )
    )


def _health_badge(session: AiSession) -> str:
    parts: list[str] = []
    if session.interaction_count is not None:
        parts.append(f"<span class='trust-captured'>{session.interaction_count}i</span>")
    elif session.interaction_data_available is False:
        parts.append("<span class='dim'>i n/a</span>")
    if session.files_touched_count is not None:
        parts.append(f"<span class='dim'>{session.files_touched_count}f</span>")
    if session.test_status:
        css = "trust-captured" if session.test_status == "pass" else "trust-unallocated"
        parts.append(f"<span class='{css}'>test:{_e(session.test_status)}</span>")
    if session.build_status:
        css = "trust-captured" if session.build_status == "pass" else "trust-unallocated"
        parts.append(f"<span class='{css}'>build:{_e(session.build_status)}</span>")
    if session.tool_calls is not None:
        calls = session.tool_calls
        errors = session.tool_errors or 0
        if errors == 0:
            parts.append(f"<span class='trust-captured'>{calls}c 0e</span>")
        else:
            rate = errors / calls if calls else 1.0
            css = "trust-allocated" if rate < 0.25 else "trust-unallocated"
            parts.append(f"<span class='{css}'>{calls}c {errors}e</span>")
    added = session.code_added
    removed = session.code_removed
    if added is not None or removed is not None:
        a, r = added or 0, removed or 0
        if a or r:
            parts.append(f"<span class='dim'>+{a}/-{r}</span>")
    if session.commit_count:
        parts.append(f"<span class='dim'>{session.commit_count}↑</span>")
    if not parts:
        if session.tokens_available:
            parts.append("<span class='trust-captured'>✓</span>")
        else:
            parts.append("<span class='dim'>~est</span>")
    return " ".join(parts)


def _session_sev(session: AiSession) -> int:
    """Severity rank for sorting the Health column (v2.73): 0 ok,
    1 warn, 2 error — never the glyph text."""
    if (
        (session.tool_errors or 0) > 0
        or session.test_status == "fail"
        or session.build_status == "fail"
    ):
        return 2
    if not session.tokens_available or session.interaction_data_available is False:
        return 1
    return 0


def _health_row(label: str, status: str, detail: str) -> str:
    return (
        f'<div class="health-row"><span class="dot dot-{_e(status)}"></span>'
        f"<div><strong>{_e(label)}</strong><small>{_e(detail)}</small></div></div>"
    )
