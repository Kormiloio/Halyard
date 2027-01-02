"""Loopback dashboard request authentication, routing and response handling."""

from __future__ import annotations

import hmac
from contextlib import suppress
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from halyard.ai_log import AiSession
from halyard.dashboard_ui.data import UsageRangeOpt, UsageTabOpt
from halyard.dashboard_ui.page import render_dashboard

DASHBOARD_PORT = 7432


def _handler_for(
    project_dir: Path | None, token: str | None = None
) -> type[BaseHTTPRequestHandler]:
    from halyard.service import _load_or_create_token

    _token: str = token if token is not None else _load_or_create_token()

    # GET renders `project_dir` (None ⇒ aggregate every real project).
    # POST timer/voyage actions need a concrete dir: the current
    # project, else the hub, else cwd.
    def _action_dir() -> Path:
        if project_dir is not None:
            return project_dir
        from halyard.ai_log import find_project_dir
        from halyard.hub import find_hub

        return find_project_dir() or find_hub() or Path.cwd()

    class DashboardHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            server_port = self.server.server_port  # type: ignore[attr-defined]
            host = self.headers.get("Host", "")
            if host not in {f"127.0.0.1:{server_port}", f"localhost:{server_port}"}:
                self.send_error(HTTPStatus.BAD_REQUEST, "invalid Host header")
                return
            # v5.19/B3-page: require the token to render the page itself. The
            # full dashboard HTML embeds ledger contents (costs, projects,
            # branches, session metadata, home-directory paths) and on a
            # shared host any co-located user could `curl /` for it. The
            # browser arrives via the launch URL `?token=`, which authorises
            # this request and earns the Set-Cookie for subsequent loads.
            if not self._request_token_valid():
                self._send_unauthorized()
                return
            self._send_dashboard(include_body=True)

        def do_HEAD(self) -> None:
            server_port = self.server.server_port  # type: ignore[attr-defined]
            host = self.headers.get("Host", "")
            if host not in {f"127.0.0.1:{server_port}", f"localhost:{server_port}"}:
                self.send_error(HTTPStatus.BAD_REQUEST, "invalid Host header")
                return
            if not self._request_token_valid():
                self._send_unauthorized(include_body=False)
                return
            self._send_dashboard(include_body=False)

        def do_POST(self) -> None:
            from urllib.parse import parse_qs

            server_port = self.server.server_port  # type: ignore[attr-defined]

            # 2.3: Validate Host header — must be 127.0.0.1:<port> or localhost:<port>
            host = self.headers.get("Host", "")
            if host not in {f"127.0.0.1:{server_port}", f"localhost:{server_port}"}:
                self._send_json_error(HTTPStatus.BAD_REQUEST, "invalid Host header")
                return

            # 2.4 (H-1): CSRF guard — reject cross-origin POSTs.
            # Browsers always send Origin on cross-site form POSTs.
            # Curl/CLI calls with no Origin header are still permitted.
            origin = self.headers.get("Origin", "")
            referer = self.headers.get("Referer", "")
            allowed_origin = f"http://127.0.0.1:{server_port}"
            if origin and origin not in {allowed_origin, f"http://localhost:{server_port}"}:
                self._send_json_error(HTTPStatus.FORBIDDEN, "cross-origin POST not allowed")
                return
            if (
                not origin
                and referer
                and not referer.startswith(f"http://127.0.0.1:{server_port}/")
                and not referer.startswith(f"http://localhost:{server_port}/")
            ):
                # Validate Referer prefix when Origin is absent
                self._send_json_error(HTTPStatus.FORBIDDEN, "cross-origin POST not allowed")
                return

            # 2.7: Cap Content-Length to prevent large-body DoS
            raw_cl = self.headers.get("Content-Length", "0")
            try:
                content_length = int(raw_cl)
            except ValueError:
                content_length = 0
            if content_length > 8192:
                self._send_json_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "body too large")
                return

            # 2.5: Validate token via Cookie or X-Halyard-Token header
            submitted_token = self._extract_token()
            if not hmac.compare_digest(submitted_token, _token):
                self._send_json_error(HTTPStatus.UNAUTHORIZED, "missing or invalid token")
                return

            length = content_length
            body = self.rfile.read(length).decode(errors="replace") if length else ""
            params = {k: v[0] for k, v in parse_qs(body).items()}

            if self.path == "/api/start":
                slug = params.get("project", "").strip()
                from halyard.slug import is_valid_timer_slug

                if is_valid_timer_slug(slug):
                    # v2.17 task 5.5: delegate to shared start_timer; ignores
                    # TimerAlreadyRunning (dashboard silently no-ops on duplicate start)
                    from halyard.orchestration import (
                        HubStateError,
                        TimerAlreadyRunning,
                        start_timer,
                    )

                    account = slug.replace("/", ":", 1)
                    with suppress(TimerAlreadyRunning, HubStateError):
                        start_timer(_action_dir(), account)

            elif self.path == "/api/stop":
                # v2.17 task 5.5: delegate to shared stop_timer
                from halyard.orchestration import stop_timer

                stop_timer(_action_dir())
                self.send_response(HTTPStatus.FOUND)
                self.send_header("Location", "/?stopped=1")
                self.end_headers()
                return

            elif self.path == "/api/voyage-refresh":
                from halyard.ai_log import parse_sessions
                from halyard.voyages import check_auto_complete

                _adir = _action_dir()
                all_sessions = parse_sessions(_adir)
                sessions_by_project: dict[str, list[AiSession]] = {}
                for s in all_sessions:
                    if s.project:
                        sessions_by_project.setdefault(s.project, []).append(s)
                check_auto_complete(_adir, sessions_by_project)

            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/")
            self.end_headers()

        def _send_dashboard(self, *, include_body: bool) -> None:
            from urllib.parse import parse_qs, urlparse

            parsed = urlparse(self.path)
            if parsed.path not in {"/", "/index.html"}:
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            qs = parse_qs(parsed.query)
            raw_range = (qs.get("range") or ["30d"])[0]
            raw_tab = (qs.get("tab") or ["overview"])[0]
            raw_month = (qs.get("month") or [""])[0] or None
            usage_range: UsageRangeOpt = (
                raw_range if raw_range in ("7d", "30d", "all") else "30d"  # type: ignore[assignment]
            )
            usage_tab: UsageTabOpt = (
                raw_tab if raw_tab in ("overview", "models") else "overview"  # type: ignore[assignment]
            )
            body = render_dashboard(
                project_dir,
                usage_range=usage_range,
                usage_tab=usage_tab,
                wake_month=raw_month,
            ).encode()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            # v5.19/B3: only set the token cookie for a request that ALREADY
            # presents the token (launch-URL ?token=, header, or an existing
            # cookie). Previously every GET got the cookie, so any local user
            # could `curl` the page and harvest the token — which post-B4
            # grants full write access. HttpOnly blocks JS; SameSite=Strict
            # blocks CSRF.
            if self._request_token_valid():
                self.send_header(
                    "Set-Cookie",
                    f"halyard_token={_token}; Path=/; HttpOnly; SameSite=Strict",
                )
            self.end_headers()
            if include_body:
                self.wfile.write(body)

        def _extract_token(self) -> str:
            """Return the submitted token from Cookie or X-Halyard-Token header."""
            x_token = self.headers.get("X-Halyard-Token", "")
            if x_token:
                return x_token
            cookie_header = self.headers.get("Cookie", "")
            for part in cookie_header.split(";"):
                part = part.strip()
                if part.startswith("halyard_token="):
                    return part[len("halyard_token=") :]
            return ""

        def _request_token_valid(self) -> bool:
            """v5.19/B3: True if the request carries the valid token via header,
            cookie, or the launch-URL ``?token=`` param. Constant-time compare."""
            from urllib.parse import parse_qs, urlparse

            # A browser can retain a cookie from an earlier dashboard token.
            # An explicit launch URL must replace that stale cookie, otherwise
            # `halyard service url` still returns 401 until cookies are cleared.
            vals = parse_qs(urlparse(self.path).query).get("token")
            submitted = vals[0] if vals else self._extract_token()
            return bool(submitted) and hmac.compare_digest(submitted, _token)

        def _send_unauthorized(self, *, include_body: bool = True) -> None:
            """v5.19/B3-page: terse 401 with a hint to use the launch URL.
            Plain text so curl users get an actionable error; no token leak."""
            port = getattr(self.server, "server_port", DASHBOARD_PORT)
            body = (
                "401 Unauthorized\n\n"
                "The Halyard dashboard requires the local token. For an existing "
                f"dashboard, run `halyard service url --port {port}` "
                "and open the full authenticated URL. For a new dashboard, use "
                "`halyard dashboard --open`. A plain localhost URL cannot "
                "authenticate you.\n"
            ).encode()
            self.send_response(HTTPStatus.UNAUTHORIZED)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if include_body:
                self.wfile.write(body)

        def _send_json_error(self, status: HTTPStatus, reason: str) -> None:
            """Send a terse JSON error body with the given HTTP status."""
            import json as _json

            body = _json.dumps({"error": reason}).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    return DashboardHandler
