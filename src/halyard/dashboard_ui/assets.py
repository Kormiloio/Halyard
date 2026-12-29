"""Inline packaged browser assets without caching per-user credentials."""

from __future__ import annotations

from functools import cache, lru_cache

from halyard.dashboard_ui.common import _TEMPLATE_DIR

_SCRIPT_ORDER = (
    "scroll-preserve",
    "layout",
    "health-popup",
    "celebration",
    "easter-egg",
    "table-sort",
    "tabs",
)


@cache
def _script(name: str) -> str:
    source = (_TEMPLATE_DIR / "dashboard" / f"{name}.js").read_text(encoding="utf-8")
    return f"<script>\n{source}</script>"


def _refresh_script() -> str:
    """Partial in-place refresh (v5.6) — replaces the old full-page
    ``<meta refresh>``.

    A 10s timer plus Hub SSE events fetch the page and swap only the
    ``#metrics`` and ``#grid`` regions' contents, then re-run the table-sort
    and layout re-apply hooks so column sort, saved panel order, and collapse
    state survive the swap. No navigation, so scroll and focus are preserved.
    Fail-safe: any error leaves the server-rendered dashboard intact, and with
    JS disabled the page still renders fully on load (it just doesn't
    auto-update).
    """
    import json
    from urllib.parse import urlencode

    from halyard.hub_client import hub_url
    from halyard.service import _load_or_create_token

    # v5.19/B4: the hub's /v1/events now requires auth, but EventSource cannot
    # set request headers — pass the token as a query param. The dashboard page
    # is itself auth-gated (B3), so only the legitimate user receives this URL.
    _qs = urlencode({"token": _load_or_create_token()})
    events_url = json.dumps(f"{hub_url()}/v1/events?{_qs}")
    return _script("refresh").replace("__HUB_EVENTS_URL__", events_url)


def inline_scripts() -> str:
    """Register layout and table handlers before starting partial refreshes."""
    return "".join(_script(name) for name in _SCRIPT_ORDER) + _refresh_script()


@lru_cache(maxsize=1)
def _load_css() -> str:
    """Return the dashboard stylesheet, read once from the templates dir."""
    return (_TEMPLATE_DIR / "dashboard.css").read_text(encoding="utf-8")
