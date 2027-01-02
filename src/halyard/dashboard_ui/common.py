"""Shared template environment, escaping, table markup and labels."""

from __future__ import annotations

import html
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from halyard.ai_log import AiSession

if TYPE_CHECKING:
    from jinja2 import Environment, Template


_TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"


@lru_cache(maxsize=1)
def _env() -> Environment:
    """Return the shared, cached Jinja2 environment for dashboard templates.

    autoescape is on (HTML output); every injected fragment is already
    escaped via ``_e`` or is server-rendered HTML, so templates mark each
    with ``|safe``. Page chrome lives in ``templates/dashboard.html.j2`` and
    reusable panel markup in ``templates/panels/`` — this module composes the
    fragments and supplies pre-computed values.
    """
    from jinja2 import Environment, FileSystemLoader

    return Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), autoescape=True)


@lru_cache(maxsize=1)
def _dashboard_template() -> Template:
    """Return the cached page-shell template."""
    return _env().get_template("dashboard.html.j2")


@lru_cache(maxsize=1)
def _panel_macros() -> Any:
    """Return the imported macro module from ``panels/_macros.html.j2``.

    Calling ``_panel_macros().data_table(...)`` renders a macro to a string
    so Python builders can keep their formatting logic while the table/row
    markup lives in the template.
    """
    return _env().get_template("panels/_macros.html.j2").module


def _latest_label(session: AiSession | None) -> str:
    if session is None:
        return "none"
    return _e(f"{session.tool} {session.model} at {session.end.strftime('%H:%M')}")


def _tool_icon(tool: str) -> tuple[str, str]:
    """Return (css_key, emoji) for the tool badge."""
    t = tool.lower()
    if "claude" in t:
        return "C", "🤖"
    if "cursor" in t:
        return "X", "🖱️"
    if "vscode" in t or "vs-code" in t or "visual-studio-code" in t:
        return "V", "🧩"
    if "gemini" in t:
        return "G", "♊"
    if "codex" in t:
        return "O", "📦"
    return "A", "🔧"


def _hour_label(hour: int) -> str:
    suffix = "AM" if hour < 12 else "PM"
    hour_12 = hour % 12 or 12
    return f"{hour_12} {suffix}"


def _duration_str(delta: timedelta) -> str:
    seconds = max(0, int(delta.total_seconds()))
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h{minutes:02d}m"
    if minutes:
        return f"{minutes}m"
    return f"{secs}s"


def _e(value: object) -> str:
    return html.escape(str(value))


def _stbl(key: str, cols: str, cls: str = "") -> str:
    """Open tag for a client-sortable table (v2.73).

    ``cols`` is one code per column, in order:
    ``t`` text · ``n`` numeric · ``m`` time(HH:MM) · ``s`` severity
    (cell carries ``data-sev``) · ``x`` not sortable. The sorter reads
    these; the no-JS render is unchanged (additive attributes only).
    ``key`` is a stable slug so saved sort survives layout changes.
    """
    cls_attr = f" class='{_e(cls)}'" if cls else ""
    return f"<table{cls_attr} data-sortable data-sort-key='{_e(key)}' data-cols='{_e(cols)}'>"


def _panel_status_pill(text: str, state: str) -> str:
    return f"<span class='pill pill-{_e(state)}'>{_e(text)}</span>"
