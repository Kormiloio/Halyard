"""Voyage, achievement, friends and Wake calendar panels."""

from __future__ import annotations

from contextlib import suppress
from pathlib import Path

from halyard.ai_log import AiSession
from halyard.dashboard_ui.common import _e, _stbl
from halyard.reports import (
    DashboardState,
)

_MORSE_TABLE: dict[str, str] = {
    "A": "·—",
    "B": "—···",
    "C": "—·—·",
    "D": "—··",
    "E": "·",
    "F": "··—·",
    "G": "——·",
    "H": "····",
    "I": "··",
    "J": "·———",
    "K": "—·—",
    "L": "·—··",
    "M": "——",
    "N": "—·",
    "O": "———",
    "P": "·——·",
    "Q": "——·—",
    "R": "·—·",
    "S": "···",
    "T": "—",
    "U": "··—",
    "V": "···—",
    "W": "·——",
    "X": "—··—",
    "Y": "—·——",
    "Z": "——··",
}


def _morse(text: str) -> str:
    """Encode text as Morse — symbols spaced within letters, double-space between letters."""
    return "  ".join(
        " ".join(_MORSE_TABLE[c] for c in w.upper() if c in _MORSE_TABLE) for w in text.split()
    )


def _proof_score(sessions: list[AiSession]) -> tuple[int, str]:
    """Return (score 0-100, css_class) representing client-ready confidence.

    Score = attribution_rate * 60% + token_capture_rate * 40%.
    css_class is one of: proof-healthy (>=80), proof-warn (60-79), proof-low (<60),
    proof-neutral (no sessions).
    """
    total = len(sessions)
    if total == 0:
        return 0, "proof-neutral"
    attributed = sum(1 for s in sessions if s.project)
    with_tokens = sum(1 for s in sessions if s.tokens_available)
    score = round((attributed / total * 0.6 + with_tokens / total * 0.4) * 100)
    if score >= 80:
        return score, "proof-healthy"
    if score >= 60:
        return score, "proof-warn"
    return score, "proof-low"


def _infer_voyage_stage(sessions: list[AiSession]) -> tuple[str, str, bool]:
    """Return (stage_label, icon, is_auto) inferred from all-time session history."""
    total = len(sessions)
    if total == 0:
        return "At anchor", "⚓", False
    attributed = sum(1 for s in sessions if s.project)
    attr_rate = attributed / total
    has_merged_pr = any(s.pr_state == "merged" for s in sessions if s.pr_state)
    has_pr = any(s.pr_ref for s in sessions)
    if total >= 50 and attr_rate >= 0.80 and has_merged_pr:
        return "Flying Colors", "⛵", True
    if total >= 30 and attr_rate >= 0.70 and has_pr:
        return "Rounding the Mark", "⛵", True
    if total >= 10 and attr_rate >= 0.50:
        return "Making Headway", "⛵", True
    return "Anchors Aweigh", "⚓", True


def _moat_panel(state: DashboardState) -> str:
    """The moat surface — project/client + $ + confidence + outcome.

    Views no single-tool dashboard can draw. Rendered ABOVE the
    commodity Usage Analytics panel (moat is primary; parity is the
    floor). Server-rendered, static, no JS.
    """
    from halyard.moat import cost_by_client, leakage, project_evidence

    sessions = state.all_sessions
    if not sessions:
        return ""

    evidence = project_evidence(sessions, state.project_dir)
    cbc = cost_by_client(sessions)
    by_proj_cost: dict[str, float] = {}
    for pt in cbc:
        by_proj_cost[pt.project] = by_proj_cost.get(pt.project, 0.0) + pt.cost_usd
    max_cost = max(by_proj_cost.values(), default=0.0) or 1.0

    cost_rows = "".join(
        (
            f'<tr><td class="model-name">{_e(proj)}</td>'
            f'<td class="num">${cost:,.2f}</td>'
            f'<td><div class="voyage-bar-outer">'
            f'<div class="voyage-bar-fill" style="width:{int(100 * cost / max_cost)}%">'
            f"</div></div></td></tr>"
        )
        for proj, cost in sorted(by_proj_cost.items(), key=lambda kv: -kv[1])
    )

    def evidence_time(minutes: int | None) -> str:
        return "—" if minutes is None else f"{minutes // 60}h{minutes % 60:02d}m"

    ev_rows = "".join(
        (
            f"<tr><td class='model-name'>{_e(e.project)}</td>"
            f"<td class='num'>{evidence_time(e.human_minutes)}</td>"
            f"<td class='num'>${e.ai_cost_usd:,.2f}</td>"
            f"<td class='num'>{e.sessions}</td>"
            f"<td class='num'>▲{e.shipped} ◐{e.in_flight} ✗{e.abandoned} ·{e.no_pr}</td>"
            f"<td><span class='pill'>{_e(e.confidence)}</span></td></tr>"
        )
        for e in evidence
    )

    leaks = leakage(Path.home() / ".halyard" / "unattributed.log")
    if leaks:
        leak_rows = "".join(
            (
                f"<tr><td class='model-name'>{_e(r.remote)}</td>"
                f"<td class='num'>{r.sessions}</td>"
                f"<td class='num'>${r.cost_usd:,.2f}</td>"
                f"<td><code>{_e(r.fix_command)}</code></td></tr>"
            )
            for r in leaks
        )
        leak_html = (
            "<h3 class='mini-head'>Leakage — adrift value, one command from recovered</h3>"
            + _stbl("leakage", "t,n,n,x", "usage-models-rows")
            + "<thead><tr>"
            "<th>Remote</th><th class='num'>Sessions</th><th class='num'>Cost</th>"
            "<th>Fix (proposed — not run)</th></tr></thead>"
            f"<tbody>{leak_rows}</tbody></table>"
        )
    else:
        leak_html = "<p class='mini-empty'>No adrift sessions — full attribution.</p>"

    return f"""
      <article class="panel span-12" data-panel="moat">
        <div class="panel-head">
          <div>
            <p class="eyebrow">Moat · what no single-tool dashboard can show</p>
            <h2>Project Evidence</h2>
          </div>
        </div>
        <h3 class="mini-head">Billable evidence · per client project</h3>
        {_stbl("billable-evidence", "t,x,n,n,x,x", "usage-models-rows")}<thead><tr>
          <th>Project</th><th class="num">Human</th><th class="num">AI&nbsp;cost</th>
          <th class="num">Sessions</th><th class="num">▲ship ◐open ✗closed ·none</th>
          <th>Attribution</th></tr></thead>
          <tbody>{ev_rows}</tbody></table>
        <h3 class="mini-head">Cost by client</h3>
        <table class="usage-models-rows"><tbody>{cost_rows}</tbody></table>
        {leak_html}
      </article>"""


def _voyage_panel(state: DashboardState) -> str:
    """Current Voyage panel — the live work state shown at the top of The Bridge."""
    from datetime import datetime as _dt

    report = state.report
    timer = state.active_timer

    if timer is not None:
        eyebrow = "Current Voyage · Making Way"
        title = _e(timer.slug)
        timer_start: _dt | None = None
        if timer.started:
            with suppress(ValueError):
                timer_start = _dt.strptime(timer.started, "%Y-%m-%d %H:%M:%S")
        watch = [s for s in report.sessions if timer_start and s.start >= timer_start]
        total = len(watch)
        attributed = sum(1 for s in watch if s.project)
        watch_cost = sum(s.cost_usd for s in watch)
        adrift = total - attributed
        score, score_cls = _proof_score(watch)
        score_display = "—" if total == 0 else str(score)
        bar_pct = min(100, int(timer.elapsed_minutes / 90 * 100))
        manifest_label = f"{attributed}/{total} in manifest" if total else "no sessions yet"
        score_label = (
            "not underway"
            if total == 0
            else "client-ready"
            if score >= 80
            else "review needed"
            if score >= 60
            else "gaps present"
        )
        adrift_col = (
            f'<div class="voyage-col voyage-col-warn">'
            f'<span class="voyage-label">Adrift</span>'
            f'<span class="voyage-value proof-low">{adrift}</span>'
            f'<span class="voyage-sub">· · · — — — · · ·</span></div>'
            if adrift > 0
            else ""
        )
        from halyard.attribution import format_attribution_mix

        attr_col = (
            f'<div class="voyage-col">'
            f'<span class="voyage-label">Attribution</span>'
            f'<span class="voyage-value" style="font-size:0.8rem">'
            f"{_e(format_attribution_mix(watch))}</span>"
            f'<span class="voyage-sub">timer &gt; mapped &gt; toml &gt; auto</span></div>'
            if total
            else ""
        )
        bar = f'<div class="voyage-bar-fill" style="width:{bar_pct}%"></div>'
        body = f"""
        <div class="voyage-bar-outer">{bar}</div>
        <div class="voyage-grid">
          <div class="voyage-col">
            <span class="voyage-label">Elapsed</span>
            <span class="voyage-value">{_e(timer.elapsed_label)}</span>
          </div>
          <div class="voyage-col">
            <span class="voyage-label">Sessions · this watch</span>
            <span class="voyage-value">{total}</span>
            <span class="voyage-sub">{_e(manifest_label)}</span>
          </div>
          <div class="voyage-col">
            <span class="voyage-label">Proof Score</span>
            <span class="voyage-value"><span class="{_e(score_cls)}">{score_display}%</span></span>
            <span class="voyage-sub">{_e(score_label)}</span>
          </div>
          <div class="voyage-col">
            <span class="voyage-label">Cost · this watch</span>
            <span class="voyage-value">${watch_cost:.4f}</span>
          </div>
          {attr_col}
          {adrift_col}
        </div>"""
    else:
        stage_label, stage_icon, is_auto = _infer_voyage_stage(state.all_sessions)
        eyebrow = "Current Voyage · auto" if is_auto else "Current Voyage · Web Dashboard"
        title = f"{stage_icon}  {stage_label}"
        sessions = report.sessions
        total = len(sessions)
        all_total = len(state.all_sessions)
        attributed_all = sum(1 for s in state.all_sessions if s.project)
        score, score_cls = _proof_score(sessions)
        score_display = "—" if total == 0 else str(score)
        score_label = (
            "not underway"
            if total == 0
            else "client-ready"
            if score >= 80
            else "review needed"
            if score >= 60
            else "gaps present"
        )
        attr_pct = round(attributed_all / all_total * 100) if all_total > 0 else 0
        with_tokens = sum(1 for s in sessions if s.tokens_available)
        token_pct = round(with_tokens / total * 100) if total > 0 else 0
        fix_prompt = (
            '<span class="voyage-sub proof-low">run halyard assign-unattributed</span>'
            if attr_pct < 100 and all_total > 0
            else ""
        )
        adrift = report.unattributed_count
        adrift_col = (
            f'<div class="voyage-col voyage-col-warn">'
            f'<span class="voyage-label">Adrift</span>'
            f'<span class="voyage-value proof-low">{adrift}</span>'
            f'<span class="voyage-sub">· · · — — — · · ·</span></div>'
            if adrift > 0
            else ""
        )
        body = f"""
        <div class="voyage-grid">
          <div class="voyage-col">
            <span class="voyage-label">Sessions · this month</span>
            <span class="voyage-value">{total}</span>
            <span class="voyage-sub">{all_total} all time</span>
          </div>
          <div class="voyage-col">
            <span class="voyage-label">Proof Score</span>
            <span class="voyage-value"><span class="{_e(score_cls)}">{score_display}%</span></span>
            <span class="voyage-sub">attr {attr_pct}% · tokens {token_pct}%</span>
            {fix_prompt}
          </div>
          <div class="voyage-col">
            <span class="voyage-label">Cost · this month</span>
            <span class="voyage-value">${report.total_cost:.2f}</span>
          </div>
          {adrift_col}
        </div>"""

    return f"""
      <article class="panel span-12" data-panel="voyage">
        <div class="panel-head">
          <div>
            <p class="eyebrow">{_e(eyebrow)}</p>
            <h2>{title}</h2>
          </div>
        </div>
        {body}
      </article>"""


def _captains_quarters_panel(project_dir: Path, sessions: list[AiSession]) -> str:
    from halyard.achievements import RANKS, ServiceRecord, build_service_record

    record: ServiceRecord = build_service_record(project_dir, sessions)
    rank = record.rank

    # Rank progress bar
    if record.next_rank:
        earned = record.attributed_sessions
        target = record.next_rank.sessions_required
        pct = min(100, round(100 * earned / max(target, 1)))
        next_label = _e(record.next_rank.name)
        progress_html = f"""
          <div class="cq-progress-outer">
            <div class="cq-progress-fill" style="width:{pct}%"></div>
          </div>
          <p class="cq-sub">{earned} / {target} attributed sessions → {next_label}</p>"""
    else:
        progress_html = '<p class="cq-sub" style="color:var(--amber)">✦ Highest rank achieved</p>'

    # Rank row
    rank_html = f"""
      <div class="cq-rank">
        <span class="cq-rank-icon">{_e(rank.icon)}</span>
        <div>
          <p class="cq-rank-name">{_e(rank.name)}</p>
          <p class="cq-rank-flavor">{_e(rank.flavor)}</p>
        </div>
      </div>
      {progress_html}"""

    # Stripes
    stripe_count = min(4, record.watch_streak // 7)
    stripes = "▐" * stripe_count if stripe_count else "—"
    gold = ' <span style="color:var(--amber)">✦ gold</span>' if record.gold_stripe_earned else ""
    streak_label = f"{record.watch_streak}-day streak · {record.clean_watches} clean watches"
    stripes_html = f"""
      <div class="cq-stripes">
        <span class="cq-stripe-bar">{_e(stripes)}{gold}</span>
        <span class="cq-sub">{streak_label}</span>
      </div>"""

    # Passport
    passport_items = "".join(
        f'<li class="cq-stamp" title="{_e(s.tool)}">'
        f'<span class="cq-stamp-icon">{_e(s.icon)}</span>'
        f'<span class="cq-stamp-name">{_e(s.name)}</span>'
        f"</li>"
        for s in record.passport
    )
    passport_html = (
        f'<ul class="cq-stamps">{passport_items}</ul>'
        if passport_items
        else '<p class="cq-sub cq-empty">No ports of call yet.</p>'
    )

    # Medals
    medal_items = "".join(
        f'<li class="cq-medal" title="{_e(m.detail)}">'
        f'<span class="cq-medal-icon">{_e(m.icon)}</span>'
        f'<span class="cq-medal-name">{_e(m.name)}</span>'
        f'<span class="cq-medal-desc">{_e(m.description)}</span>'
        f"</li>"
        for m in record.earned_medals
    )
    medals_html = (
        f'<ul class="cq-medals">{medal_items}</ul>'
        if medal_items
        else '<p class="cq-sub cq-empty">No medals yet — '
        "complete watches to start earning honors.</p>"
    )

    # Rank ladder (mini)
    ladder_items = ""
    for r in RANKS[1:]:
        active = "cq-ladder-active" if r.level == rank.level else ""
        ladder_items += (
            f'<li class="cq-ladder-item {active}">{_e(r.icon)} <span>{_e(r.short)}</span></li>'
        )
    ladder_html = f'<ol class="cq-ladder">{ladder_items}</ol>'

    proof_cls = (
        "proof-healthy"
        if record.proof_score >= 80
        else ("proof-warn" if record.proof_score >= 60 else "proof-low")
    )
    proof_html = f'<span class="{proof_cls}">{record.proof_score}%</span>'

    return f"""
      <article class="panel span-12" data-panel="captains-quarters">
        <div class="panel-head">
          <div>
            <p class="eyebrow">⚓ Captain's Quarters</p>
            <h2>Service Record</h2>
          </div>
          <div class="pill-group">
            <span class="pill">{_e(rank.icon)} {_e(rank.name)}</span>
            <span class="pill">Proof {proof_html}</span>
          </div>
        </div>
        <div class="cq-body">
          <div class="cq-main">
            {rank_html}
            {stripes_html}
          </div>
          <div class="cq-passport-col">
            <p class="cq-section-label">Passport · Ports of Call</p>
            {passport_html}
          </div>
          <div class="cq-medals-col">
            <p class="cq-section-label">Medals</p>
            {medals_html}
          </div>
          <div class="cq-ladder-col">
            <p class="cq-section-label">All Ranks</p>
            {ladder_html}
          </div>
        </div>
      </article>"""


def _friends_panel(project_dir: Path, sessions: list[AiSession]) -> str:
    """Friends of the Sea — voyage stage cards for every tracked project."""
    from halyard.voyages import STAGE_LABELS, build_voyage_summaries

    sessions_by_project: dict[str, list[AiSession]] = {}
    for s in sessions:
        if s.project:
            sessions_by_project.setdefault(s.project, []).append(s)

    summaries = build_voyage_summaries(project_dir, sessions_by_project)

    if not summaries:
        return ""

    cards = ""
    for v in summaries:
        label = STAGE_LABELS.get(v.stage, v.stage)
        if v.stage == "moored":
            creature = _e(v.creature or "🦭")
            # v5.44: moored is `sessions >= target`, and the target defaults
            # to 20 when no voyages.toml exists. An observed project sat at
            # 107 sessions — 535% of a target nobody set — and read as
            # "finished" while being actively worked on. Active cards
            # already show their denominator; this was the one state whose
            # cause was least obvious and the only one hiding the numbers
            # that explain it. `halyard voyage set <slug> --sessions <n>`.
            count = f"{v.session_count} / {v.target_sessions}"
            trait = _e(v.creature_trait or "")
            trait = f"{trait} · {count}" if trait else count
            cards += f"""
            <div class="friend-card friend-moored">
              <span class="friend-creature">{creature}</span>
              <span class="friend-slug">{_e(v.slug)}</span>
              <span class="friend-stage">{_e(label)}</span>
              <span class="friend-trait">{trait}</span>
            </div>"""
        else:
            pct = v.progress_pct
            stage_cls = f"friend-stage-{_e(v.stage)}"
            cards += f"""
            <div class="friend-card friend-active">
              <span class="friend-slug">{_e(v.slug)}</span>
              <span class="friend-stage {stage_cls}">{_e(label)}</span>
              <div class="friend-progress-outer">
                <div class="friend-progress-fill" style="width:{pct}%"></div>
              </div>
              <span class="friend-count">{v.session_count} / {v.target_sessions}</span>
            </div>"""

    refresh_button = (
        '<button class="btn btn-sm" type="submit" title="Check for auto-completion">'
        "⚓ Refresh</button>"
    )
    moored_count = sum(1 for v in summaries if v.stage == "moored")
    return f"""
      <article class="panel span-12" data-panel="friends">
        <div class="panel-head">
          <div>
            <p class="eyebrow">⛵ Friends of the Sea</p>
            <h2>Voyage Roster</h2>
          </div>
          <div class="pill-group">
            <span class="pill">{len(summaries)} project{"s" if len(summaries) != 1 else ""}</span>
            <span class="pill">{moored_count} moored</span>
            <form method="post" action="/api/voyage-refresh" style="display:inline">
              {refresh_button}
            </form>
          </div>
        </div>
        <div class="friends-grid">{cards}
        </div>
      </article>"""


def _trail_heatmap_html(sessions: list[AiSession], period: object) -> str:
    import calendar
    from collections import defaultdict
    from datetime import date, datetime

    p = period if isinstance(period, datetime) else datetime.now()
    year, month = p.year, p.month
    today = datetime.now().date()

    day_total: dict[date, int] = defaultdict(int)
    day_attr: dict[date, int] = defaultdict(int)
    for s in sessions:
        d = s.start.date()
        if d.year == year and d.month == month:
            day_total[d] += 1
            if s.project:
                day_attr[d] += 1

    weeks = calendar.monthcalendar(year, month)
    header = (
        "<div class='trail-cal-header'>"
        + "".join(f"<span>{day}</span>" for day in ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"])
        + "</div>"
    )

    rows_html = []
    for week in weeks:
        cells = []
        for day_num in week:
            if day_num == 0:
                cells.append("<span class='trail-cell trail-empty'></span>")
            else:
                d = date(year, month, day_num)
                total = day_total[d]
                attr = day_attr[d]
                noun = "session" if total == 1 else "sessions"
                title = f"{d.isoformat()}: {total} {noun}, {attr} attributed"
                if d > today:
                    cls = "trail-future"
                elif total == 0:
                    cls = "trail-none"
                elif attr == 0:
                    cls = "trail-unattr"
                elif attr < total:
                    cls = "trail-partial"
                else:
                    cls = "trail-full"
                cells.append(
                    f"<span class='trail-cell {_e(cls)}' title='{_e(title)}'>"
                    f"<span class='trail-dn'>{day_num}</span>"
                    f"</span>"
                )
        rows_html.append("<div class='trail-cal-row'>" + "".join(cells) + "</div>")

    legend = (
        "<div class='trail-legend'>"
        "<span class='trail-cell trail-none'></span><span>becalmed</span>"
        "<span class='trail-cell trail-unattr'></span><span>adrift</span>"
        "<span class='trail-cell trail-partial'></span><span>making way</span>"
        "<span class='trail-cell trail-full'></span><span>full sail</span>"
        "</div>"
    )
    return "<div class='trail-cal'>" + header + "".join(rows_html) + "</div>" + legend
