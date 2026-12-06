"""SQLite read-model cache for Halyard plain-text logs.

The plain-text files remain the source of truth. This module provides a
derived cache for faster queries. It is safe to delete cache.db at any time
and rebuild with `halyard db sync`.
"""

from __future__ import annotations

import hashlib
import sqlite3
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from halyard.ai_log import AiSession


class DbError(RuntimeError):
    """The SQLite cache cannot be opened/migrated and needs a manual reset.

    A catchable exception (not ``SystemExit``) so library/programmatic
    consumers and tests can handle it; the CLI maps it to a clean
    message + exit 1 at the entry point.
    """


_DB_PATH = Path.home() / ".halyard" / "cache.db"

# Schema version this code expects. Bump whenever a migration is added.
_CURRENT_VERSION = 8

# Initial schema for a fresh database — always reflects _CURRENT_VERSION.
_CREATE_SCHEMA_V1 = """
CREATE TABLE IF NOT EXISTS sessions (
    id                  TEXT PRIMARY KEY,
    project             TEXT,
    tool                TEXT NOT NULL,
    model               TEXT NOT NULL,
    started_at          TEXT NOT NULL,
    ended_at            TEXT NOT NULL,
    input_tok           INTEGER NOT NULL DEFAULT 0,
    output_tok          INTEGER NOT NULL DEFAULT 0,
    cache_read          INTEGER,
    cache_write         INTEGER,
    cost_usd            REAL NOT NULL DEFAULT 0,
    tool_calls          INTEGER,
    tool_errors         INTEGER,
    source_file         TEXT NOT NULL,
    branch              TEXT,
    commit_count        INTEGER,
    code_added          INTEGER,
    code_removed        INTEGER,
    pr_ref              TEXT,
    pr_state            TEXT,
    outcome_resolved_at TEXT,
    mcp_servers_used    INTEGER,
    mcp_server_names    TEXT,
    remote              TEXT,
    cost_basis          TEXT
);

CREATE TABLE IF NOT EXISTS timeclock (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project     TEXT NOT NULL,
    started_at  TEXT NOT NULL,
    ended_at    TEXT,
    source_file TEXT NOT NULL,
    UNIQUE(source_file, started_at, project)
);

CREATE TABLE IF NOT EXISTS sync_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    synced_at   TEXT NOT NULL,
    files_read  INTEGER NOT NULL,
    rows_added  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS outcomes (
    session_id            TEXT PRIMARY KEY,
    pr_ref                TEXT,
    pr_state              TEXT,
    resolved_at           TEXT,
    review_comment_count  INTEGER,
    review_round_trips    INTEGER,
    time_to_merge_seconds INTEGER,
    review_decision       TEXT
);

CREATE TABLE IF NOT EXISTS pr_cache (
    cache_key   TEXT PRIMARY KEY,
    payload     TEXT,
    fetched_at  TEXT
);
"""

# Each tuple is (from_version, sql_or_sentinel).
# Use the sentinel "REQUIRES_RESET" to tell users to run `halyard db reset`.
_MIGRATIONS: list[tuple[int, str]] = [
    # v0 → v1: establishes the migration framework; no schema change needed.
    (0, "-- no-op"),
    # v1 → v2: session IDs changed from sha256(raw_line) to content-addressed hash.
    #           Existing rows have stale IDs; user must reset the cache.
    (1, "REQUIRES_RESET"),
    # v2 → v3: v2.24 outcome metadata — new columns on sessions, outcomes + pr_cache tables.
    (
        2,
        """
ALTER TABLE sessions ADD COLUMN branch TEXT;
ALTER TABLE sessions ADD COLUMN commit_count INTEGER;
ALTER TABLE sessions ADD COLUMN code_removed INTEGER;
ALTER TABLE sessions ADD COLUMN pr_ref TEXT;
ALTER TABLE sessions ADD COLUMN pr_state TEXT;
ALTER TABLE sessions ADD COLUMN outcome_resolved_at TEXT;

CREATE TABLE IF NOT EXISTS outcomes (
    session_id  TEXT PRIMARY KEY,
    pr_ref      TEXT,
    pr_state    TEXT,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS pr_cache (
    cache_key   TEXT PRIMARY KEY,
    payload     TEXT,
    fetched_at  TEXT
);
""",
    ),
    # v3 → v4: add code_added column (was in AiSession but omitted from the v3 migration).
    (3, "ALTER TABLE sessions ADD COLUMN code_added INTEGER;"),
    # v4 → v5: v3.1 review-friction signals — additive columns on outcomes.
    (
        4,
        """
ALTER TABLE outcomes ADD COLUMN review_comment_count INTEGER;
ALTER TABLE outcomes ADD COLUMN review_round_trips INTEGER;
ALTER TABLE outcomes ADD COLUMN time_to_merge_seconds INTEGER;
ALTER TABLE outcomes ADD COLUMN review_decision TEXT;
""",
    ),
    # v5 → v6: v3.4 MCP-usage inventory — additive columns on sessions.
    (
        5,
        """
ALTER TABLE sessions ADD COLUMN mcp_servers_used INTEGER;
ALTER TABLE sessions ADD COLUMN mcp_server_names TEXT;
""",
    ),
    # v6 → v7: v5.0 Duplicate-Effort detection — remote repository tracking.
    (
        6,
        "ALTER TABLE sessions ADD COLUMN remote TEXT;",
    ),
    (7, "ALTER TABLE sessions ADD COLUMN cost_basis TEXT;"),
]


@dataclass
class SyncResult:
    sessions_added: int
    timeclock_added: int
    files_read: int
    synced_at: datetime


def db_path() -> Path:
    return _DB_PATH


def _apply_migration(conn: sqlite3.Connection, sql: str) -> None:
    """Apply a (possibly multi-statement) migration idempotently.

    ``executescript`` aborts at the first failing statement. If a prior
    run died part-way through a multi-ALTER migration, re-running it
    hits "duplicate column name" on an already-applied ALTER and
    ``executescript`` would stop there — leaving the *remaining*
    columns unapplied while ``user_version`` still gets bumped, so the
    schema is permanently incomplete.

    Apply each statement independently instead, tolerating
    already-applied errors per statement so a partially-applied
    migration fully self-heals on the next run regardless of where the
    prior crash occurred.
    """
    for raw in sql.split(";"):
        stmt = raw.strip()
        if not stmt or stmt.startswith("--"):
            continue
        try:
            conn.execute(stmt)
        except sqlite3.OperationalError as exc:
            msg = str(exc).lower()
            already_applied = "duplicate column name" in msg or "already exists" in msg
            if not already_applied:
                conn.rollback()
                conn.close()
                raise


def get_db() -> sqlite3.Connection:
    """Open (and migrate if needed) the cache database.

    On a fresh database, creates the schema at _CURRENT_VERSION.
    On an existing database, runs any pending migrations in order.
    Raises DbError if the database requires a manual reset.
    """
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    # The cache is opened concurrently by the dashboard (watchfiles),
    # the launchd/login service, and ad-hoc CLI runs. Without these a
    # concurrent writer surfaces as an uncaught OperationalError
    # ("database is locked") — not a DbError, so main() wouldn't catch
    # it. WAL is cross-process durable; the file stays a rebuildable
    # cache. Best-effort: a read-only/locked FS must not break startup.
    with suppress(sqlite3.OperationalError):
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA journal_mode=WAL")

    version: int = conn.execute("PRAGMA user_version").fetchone()[0]

    if version == 0:
        # Check if tables exist (old pre-migration database vs. fresh install).
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "sessions" not in tables:
            # Fresh database — create schema directly at current version.
            conn.executescript(_CREATE_SCHEMA_V1)
            conn.execute(f"PRAGMA user_version = {_CURRENT_VERSION}")
            conn.commit()
            return conn
        # Else: old database without version tracking — treat as v0.

    if version > _CURRENT_VERSION:
        conn.close()
        raise DbError(
            f"Cache database is version {version} but this Halyard installation "
            f"only understands up to version {_CURRENT_VERSION}. "
            "Upgrade Halyard or run `halyard db reset`."
        )

    # Run pending migrations.
    for from_version, sql in _MIGRATIONS:
        if version <= from_version:
            if sql == "REQUIRES_RESET":
                conn.close()
                raise DbError(
                    "Cache schema changed in v2.18 (session IDs are now content-addressed). "
                    "Run `halyard db reset` then `halyard db sync` to rebuild the cache. "
                    "No plain-text data is lost."
                )
            if sql.strip() and sql.strip() != "-- no-op":
                _apply_migration(conn, sql)
            conn.execute(f"PRAGMA user_version = {from_version + 1}")
            conn.commit()
            version = from_version + 1

    return conn


def sync_all() -> SyncResult:
    """Sync all known project and hub log files into the cache.

    Discovery order (per v2.18 spec):
    1. ~/.halyard/projects registry
    2. find_hub() if not already covered
    3. find_project_dir() (CWD walk-up) if not already covered
    """
    from halyard.ai_log import AI_LOG_FILENAME, find_project_dir
    from halyard.hub import find_hub
    from halyard.registry import read_registry, stale_paths

    sources: set[Path] = set()

    for p in read_registry():
        sources.add(p)

    hub_dir = find_hub()
    if hub_dir:
        sources.add(hub_dir)

    project_dir = find_project_dir()
    if project_dir:
        sources.add(project_dir)

    stale = stale_paths()
    if stale:
        from rich.console import Console as _Console

        _Console().print(
            "[yellow]Warning:[/] " + str(len(stale)) + " registered project(s) no longer found."
            " Run [bold]halyard projects list[/] to review."
        )

    conn = get_db()
    sessions_added = timeclock_added = files_read = 0

    try:
        for source in sorted(sources):
            log_path = source / AI_LOG_FILENAME
            if log_path.exists():
                files_read += 1
                sessions_added += _sync_sessions(conn, log_path)

            tc_path = source / "time.timeclock"
            if tc_path.exists():
                files_read += 1
                timeclock_added += _sync_timeclock(conn, tc_path)

        now = datetime.now()
        conn.execute(
            "INSERT INTO sync_log (synced_at, files_read, rows_added) VALUES (?, ?, ?)",
            (now.isoformat(), files_read, sessions_added + timeclock_added),
        )
        conn.commit()
    finally:
        conn.close()

    return SyncResult(
        sessions_added=sessions_added,
        timeclock_added=timeclock_added,
        files_read=files_read,
        synced_at=datetime.now(),
    )


def sync_source(project_dir: Path) -> SyncResult:
    """Sync a single source's log + timeclock into the cache.

    Unlike ``sync_all`` (which discovers sources via the registry, hub, and
    CWD), this targets one known directory. The Hub uses it to sync exactly
    the directory it just wrote to, so freshly ingested sessions land in the
    cache without depending on global discovery.
    """
    from halyard.ai_log import AI_LOG_FILENAME

    conn = get_db()
    sessions_added = timeclock_added = files_read = 0

    try:
        log_path = project_dir / AI_LOG_FILENAME
        if log_path.exists():
            files_read += 1
            sessions_added += _sync_sessions(conn, log_path)

        tc_path = project_dir / "time.timeclock"
        if tc_path.exists():
            files_read += 1
            timeclock_added += _sync_timeclock(conn, tc_path)

        conn.execute(
            "INSERT INTO sync_log (synced_at, files_read, rows_added) VALUES (?, ?, ?)",
            (datetime.now().isoformat(), files_read, sessions_added + timeclock_added),
        )
        conn.commit()
    finally:
        conn.close()

    return SyncResult(
        sessions_added=sessions_added,
        timeclock_added=timeclock_added,
        files_read=files_read,
        synced_at=datetime.now(),
    )


def last_sync() -> dict[str, object] | None:
    """Return the most recent sync_log row as a dict, or None if never synced."""
    if not _DB_PATH.exists():
        return None
    # A status read must never demand a cache reset: if the schema is
    # at a REQUIRES_RESET boundary, report "unknown" (None) instead of
    # raising DbError out of e.g. `halyard doctor`.
    try:
        conn = get_db()
    except DbError:
        return None
    try:
        row = conn.execute("SELECT * FROM sync_log ORDER BY id DESC LIMIT 1").fetchone()
        return dict(row) if row else None
    except sqlite3.OperationalError:
        return None
    finally:
        with suppress(Exception):
            conn.close()


def reset() -> None:
    """Delete the cache database."""
    if _DB_PATH.exists():
        _DB_PATH.unlink()


def _session_id(
    start: str, end: str, tool: str, model: str, input_tok: int, output_tok: int
) -> str:
    """Content-addressed session ID — stable across attribution amendments.

    Hashes only the immutable identity fields so that `a` amendment records
    (which change project/branch/etc.) never produce a duplicate cache row.
    """
    key = f"{start}|{end}|{tool}|{model}|{input_tok}|{output_tok}"
    return hashlib.sha256(key.encode()).hexdigest()


def _sync_sessions(conn: sqlite3.Connection, log_path: Path) -> int:
    # Use parse_sessions (not _parse_line) so amendment records are folded in.
    # INSERT OR REPLACE ensures re-syncing after an amendment updates the cache row.
    from halyard.ai_log import parse_sessions
    from halyard.trust import session_trust

    upserted = 0
    source = str(log_path.resolve())
    sessions = parse_sessions(log_path.parent)

    for session in sessions:
        sid = _session_id(
            session.start.isoformat(),
            session.end.isoformat(),
            session.tool,
            session.model,
            session.input_tokens,
            session.output_tokens,
        )

        is_new = conn.execute("SELECT 1 FROM sessions WHERE id = ?", (sid,)).fetchone() is None

        conn.execute(
            """
            INSERT OR REPLACE INTO sessions
               (id, project, tool, model, started_at, ended_at,
                input_tok, output_tok, cache_read, cache_write,
                cost_usd, tool_calls, tool_errors, source_file,
                branch, commit_count, code_added, code_removed,
                pr_ref, pr_state, outcome_resolved_at,
                mcp_servers_used, mcp_server_names, remote, cost_basis)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                session.project,
                session.tool,
                session.model,
                session.start.isoformat(),
                session.end.isoformat(),
                session.input_tokens,
                session.output_tokens,
                session.cache_read,
                session.cache_write,
                session.cost_usd,
                session.tool_calls,
                session.tool_errors,
                source,
                session.branch,
                session.commit_count,
                session.code_added,
                session.code_removed,
                session.pr_ref,
                session.pr_state,
                session.outcome_resolved_at,
                session.mcp_servers_used,
                # v5.17/B14: mcp_server_names is already a CSV string (str|None).
                # A prior ",".join() iterated it character-by-character, corrupting
                # "filesystem,github" into "f,i,l,e,...". Write the CSV through as-is.
                session.mcp_server_names or "",
                session.remote,
                session_trust(session),
            ),
        )

        if is_new:
            upserted += 1

    return upserted


def _sync_timeclock(conn: sqlite3.Connection, tc_path: Path) -> int:
    """Sync only closed timeclock entries (open entries are excluded)."""
    added = 0
    source = str(tc_path.resolve())

    for start, end, account in _parse_closed_timeclock(tc_path):
        # Pre-check existence: INSERT OR REPLACE always reports rowcount=1
        # (it deletes+inserts), so without this a resync of unchanged
        # entries would overcount "added". Mirrors the sessions path.
        is_new = (
            conn.execute(
                "SELECT 1 FROM timeclock WHERE source_file = ? AND started_at = ? AND project = ?",
                (source, start.isoformat(), account),
            ).fetchone()
            is None
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO timeclock
                (project, started_at, ended_at, source_file)
            VALUES (?, ?, ?, ?)
            """,
            (account, start.isoformat(), end.isoformat(), source),
        )
        if is_new:
            added += 1

    return added


def _parse_closed_timeclock(tc_path: Path) -> list[tuple[datetime, datetime, str]]:
    """Parse only completed i/o pairs from a timeclock file."""
    entries: list[tuple[datetime, datetime, str]] = []
    open_entry: tuple[datetime, str] | None = None

    for raw_line in tc_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        marker, day, time_part = parts[0], parts[1], parts[2]
        try:
            ts = datetime.strptime(f"{day} {time_part}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        if marker == "i" and len(parts) >= 4:
            open_entry = (ts, parts[3])
        elif marker == "o" and open_entry is not None:
            start, account = open_entry
            entries.append((start, ts, account))
            open_entry = None

    return entries


def get_recent_branch_activity(
    remote: str,
    branch: str,
    *,
    limit: int = 10,
) -> list[AiSession]:
    """Return recent sessions on a specific remote/branch from the cache."""
    from halyard.ai_log import AiSession

    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT project, tool, model, started_at, ended_at,
                   input_tok, output_tok, cache_read, cache_write,
                   cost_usd, cost_basis, tool_calls, tool_errors,
                   branch, remote, mcp_servers_used, mcp_server_names
            FROM sessions
            WHERE remote = ? AND branch = ?
            ORDER BY ended_at DESC
            LIMIT ?
            """,
            (remote, branch, limit),
        ).fetchall()

        out = []
        for r in rows:
            out.append(
                AiSession(
                    start=datetime.fromisoformat(r["started_at"]),
                    end=datetime.fromisoformat(r["ended_at"]),
                    tool=r["tool"],
                    model=r["model"],
                    input_tokens=r["input_tok"],
                    output_tokens=r["output_tok"],
                    cost_usd=r["cost_usd"],
                    cost_basis=r["cost_basis"],
                    project=r["project"],
                    cache_read=r["cache_read"],
                    cache_write=r["cache_write"],
                    tool_calls=r["tool_calls"],
                    tool_errors=r["tool_errors"],
                    branch=r["branch"],
                    remote=r["remote"],
                    mcp_servers_used=r["mcp_servers_used"],
                    mcp_server_names=r["mcp_server_names"],
                )
            )
        return out
    finally:
        conn.close()
