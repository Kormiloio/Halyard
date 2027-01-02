"""Launch the local dashboard and embedded Hub."""

from __future__ import annotations

import errno
import socket
import sys
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path

# Preserve existing import paths while panel implementations live in dashboard_ui.
from halyard.dashboard_http import DASHBOARD_PORT as DASHBOARD_PORT
from halyard.dashboard_http import _handler_for as _handler_for
from halyard.dashboard_ui.assets import _refresh_script as _refresh_script
from halyard.dashboard_ui.common import _TEMPLATE_DIR as _TEMPLATE_DIR
from halyard.dashboard_ui.common import _dashboard_template as _dashboard_template
from halyard.dashboard_ui.common import _stbl as _stbl
from halyard.dashboard_ui.data import UsageRangeOpt as UsageRangeOpt
from halyard.dashboard_ui.data import UsageTabOpt as UsageTabOpt
from halyard.dashboard_ui.health import _session_sev as _session_sev
from halyard.dashboard_ui.outcomes import _leverage_panel as _leverage_panel
from halyard.dashboard_ui.overview import _overview_panels as _overview_panels
from halyard.dashboard_ui.overview import _svg_area as _svg_area
from halyard.dashboard_ui.overview import _svg_donut as _svg_donut
from halyard.dashboard_ui.overview import _svg_stacked_bar as _svg_stacked_bar
from halyard.dashboard_ui.page import render_dashboard as render_dashboard
from halyard.dashboard_ui.tables import _model_table as _model_table
from halyard.dashboard_ui.voyage import _friends_panel as _friends_panel
from halyard.dashboard_ui.voyage import _proof_score as _proof_score


class DashboardError(RuntimeError):
    """The dashboard server could not start (e.g. the port is taken).

    Carries an actionable, user-facing message so the CLI can surface a
    clean error instead of a raw socket traceback.
    """


def run_dashboard(
    project_dir: Path | None, *, port: int = DASHBOARD_PORT, open_browser: bool = False
) -> str:
    """Start the dashboard server and block until interrupted."""
    host = "127.0.0.1"
    # Bind to the loopback IP, but show the friendlier `localhost`
    # hostname (the Host-header allowlist already accepts both).
    display_host = "localhost"
    resolved = _resolve_port(port)
    try:
        server = ThreadingHTTPServer((host, resolved), _handler_for(project_dir))
    except OSError as exc:
        # Windows raises WSAEACCES (WinError 10013) → PermissionError(EACCES)
        # when a 2nd process tries to bind a port the first one already holds —
        # treat it the same as POSIX's EADDRINUSE.
        if exc.errno in (errno.EADDRINUSE, errno.EACCES):
            raise DashboardError(
                f"port {resolved} is already in use. If a Halyard dashboard owns it, "
                f"run 'halyard service url --port {resolved}' and open the "
                f"authenticated link. To stop a Halyard login service, run "
                f"'halyard service uninstall' (killing its process makes it "
                f"restart). Otherwise stop the listener, or run "
                f"'halyard dashboard --port <N>'."
            ) from exc
        raise

    from halyard.service import _load_or_create_token

    token = _load_or_create_token()
    base_url = f"http://{display_host}:{server.server_port}/"
    auth_url = f"{base_url}?token={token}"
    # Installed services capture stdout in logs. Only show a credential on a TTY.
    if sys.stdout.isatty():
        print(f"Halyard · The Bridge: {auth_url}")
    else:
        print(f"Halyard · The Bridge: run halyard service url --port {server.server_port}")
    print("Press Ctrl-C to stop.")

    if open_browser:
        # v5.19/B3: hand the token to the browser via the launch URL, not via
        # an unconditional Set-Cookie on every GET. The server only returns the
        # auth cookie to a request that already presents the token, so a
        # co-located user who GETs the page cannot harvest it.
        webbrowser.open(auth_url)

    # v4.0: Halyard Hub. The Hub acts as a central telemetry broker and
    # exclusive writer for the ledger. It includes the OTLP/HTTP receiver
    # (v3.12) and the direct-ingest endpoint (v4.0).
    # Bind the configured port so the embedded Hub and hub_client agree. NOTE:
    # the OTLP/HTTP default is 4318; if HALYARD_HUB_PORT moves the Hub off 4318,
    # external OTLP emitters (e.g. VS Code) must be pointed at the new port too.
    from halyard.hub_client import hub_port
    from halyard.hub_server import HubServer

    hub: HubServer | None = HubServer(project_dir, port=hub_port())
    try:
        if hub is not None:
            hub.start()
    except OSError:
        hub = None  # best-effort: don't crash if port is taken

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if hub is not None:
            hub.stop()

    return auth_url


def _resolve_port(port: int) -> int:
    if port:
        return port
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
