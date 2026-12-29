"""Service management for the Halyard background dashboard service (The Bridge)."""

from __future__ import annotations

import os
import secrets
import stat
import tempfile
from contextlib import suppress
from pathlib import Path

from halyard.service_manager import get_provider

PLIST_LABEL = "io.kormilo.halyard"


def _token_path() -> Path:
    """Return the path to the per-install dashboard token file."""
    return Path.home() / ".halyard" / "dashboard.token"


def _is_valid_token(token: str) -> bool:
    return len(token) == 64 and all(c in "0123456789abcdef" for c in token)


def _ensure_halyard_dir() -> Path:
    """Create ``~/.halyard`` and tighten it to owner-only (0o700).

    v5.19/B2: a world-traversable parent enables a symlink pre-placement
    attack on the token path; 0o700 keeps the directory private to us.
    """
    d = _token_path().parent
    d.mkdir(parents=True, exist_ok=True)
    with suppress(OSError):  # best-effort; chmod is a near no-op on Windows
        d.chmod(0o700)
    return d


def _read_token_if_ours(path: Path) -> str | None:
    """Return a valid token from ``path`` iff it is a regular file owned by us
    and not group/other-accessible — else None so the caller recreates it.

    v5.19/B2: the previous code trusted ANY pre-existing 64-hex file, letting
    an attacker who can plant the file control the auth secret. We adopt a
    token only when ``st_uid == getuid()`` and tighten loose perms fail-closed
    (the corrective chmod is NOT suppressed).
    """
    try:
        st = path.lstat()  # lstat: never follow a planted symlink
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode):
        return None  # symlink / dir / fifo squatting on the path — don't trust
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        return None  # planted by another user — don't trust
    if st.st_mode & 0o077:
        os.chmod(path, 0o600)  # group/other can see it — tighten, fail closed
    try:
        token = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return token if _is_valid_token(token) else None


def _force_replace_token(path: Path, token: str) -> str:
    """Atomically install ``token`` at ``path`` over an untrusted occupant
    (e.g. a planted symlink/file). Temp is created 0o600 by mkstemp."""
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".dashboard.token.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(token)
        os.replace(tmp, path)  # atomic
    except OSError:
        with suppress(OSError):
            os.unlink(tmp)
        raise
    return token


def _load_or_create_token() -> str:
    """Publish a complete private credential, including during concurrent repair."""
    from halyard.ai_log import locked_file

    path = _token_path()
    _ensure_halyard_dir()
    # Dashboard refreshes can reuse a complete token on read-only storage.
    # Only initialization and repair require serialization and a second read.
    existing = _read_token_if_ours(path)
    if existing is not None:
        return existing
    with locked_file(path.with_suffix(".token.lock"), "a"):
        existing = _read_token_if_ours(path)
        if existing is not None:
            return existing
        return _force_replace_token(path, secrets.token_hex(32))


def install_service(project_dir: Path | None, port: int = 7432) -> str:
    """Install and start the service via the appropriate provider."""
    provider = get_provider(PLIST_LABEL)
    return provider.install(project_dir, port)


def uninstall_service() -> bool:
    """Unload and remove the service via the appropriate provider.

    Returns True if a service was actually removed, False if none was installed.
    """
    provider = get_provider(PLIST_LABEL)
    return provider.uninstall()


def service_status() -> tuple[bool, str]:
    """Return (is_running, message) via the appropriate provider."""
    provider = get_provider(PLIST_LABEL)
    return provider.status()


def dashboard_url(port: int | None = None) -> str:
    """Return an authenticated launch URL for the configured dashboard port."""
    if port is None:
        port = get_provider(PLIST_LABEL).get_port()
    token = _load_or_create_token()
    return f"http://localhost:{port}/?token={token}"
