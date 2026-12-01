"""Interactive and multi-step CLI workflows."""

from __future__ import annotations

import contextlib
import re
import subprocess
import tomllib
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console

import halyard.reports as _reports_mod
from halyard.ai_log import (
    AI_LOG_FILENAME,
    AiSession,
    _log_error,
    append_session,
    assign_unattributed_sessions,
    atomic_unlink,
    backfill_window,
    confirm_session_attributions,
    find_project_dir,
    locked_file,
    unattributed_log_path,
)
from halyard.hub import find_hub, set_hub
from halyard.reports import ActiveTimer

console = Console()


# ---------------------------------------------------------------------------
# v2.17 Section 5: Shared timer functions
# ---------------------------------------------------------------------------


class TimerAlreadyRunning(Exception):  # noqa: N818
    """Raised by start_timer when a timer is already active."""

    def __init__(self, slug: str) -> None:
        super().__init__(f"Timer already running for {slug!r}. Stop it first.")
        self.slug = slug


class HubStateError(RuntimeError):
    """Raised when the Hub is reachable but rejects a state-mutating call.

    Distinct from the Hub being down (which falls back to a local write): a live
    Hub is the single authority for timer state, so we surface the error instead
    of writing divergent local state behind its back.
    """


@dataclass(frozen=True)
class StopResult:
    """Return value of stop_timer."""

    was_running: bool
    slug: str | None = None
    elapsed_seconds: float | None = None
    backfill_count: int = 0


def write_active_timer(timeclock: Path, slug: str, started: str) -> None:
    """Write the active-timer state file atomically (tmp → rename).

    This helper is shared by start_timer and the CLI/dashboard start paths so
    the write pattern is never duplicated. Goes through
    :func:`halyard.state_integrity.write_trusted_state` so a hash sidecar
    is refreshed in lockstep when integrity mode is enabled.
    """
    from halyard.state_integrity import current_mode, write_trusted_state

    content = f"timeclock={timeclock}\nslug={slug}\nstarted={started}\n"
    # The active-timer file is global, but its integrity is governed by
    # the project that owns the timeclock. Resolve that mode explicitly
    # (current_mode() with no project_dir is always "off"), so a project
    # with state_integrity enabled actually gets a sidecar written —
    # which read_active_timer then verifies.
    mode = current_mode(timeclock.parent)
    write_trusted_state(_reports_mod._HALYARD_ACTIVE, content, mode=mode)


def start_timer(project_dir: Path, slug: str, *, direct: bool = False) -> ActiveTimer:
    """Start the timeclock for *slug* and write the active-timer state file.

    Raises TimerAlreadyRunning if a timer is already active.
    Writes the clock-in entry to ``project_dir/time.timeclock`` under flock.
    Writes the active-timer state file atomically via write_active_timer().

    The TimerAlreadyRunning check and the clock-in write are performed inside
    the timeclock flock so concurrent start_timer calls are serialised: only
    the first acquires the lock when no timer is active; the rest find the
    active file already present and raise TimerAlreadyRunning.
    """
    if not direct:
        hub_timer = _try_start_timer_via_hub(project_dir, slug)
        if hub_timer is not None:
            return hub_timer
        # The hub returned an unknown outcome, not a refusal (a refusal is a
        # 409, handled above). It commits before it responds, so "no answer"
        # may mean the timer is already running because of *this* call.
        adopted = _adopt_timer_committed_by_hub(slug)
        if adopted is not None:
            return adopted
    return _start_timer_local(project_dir, slug)


def _adopt_timer_committed_by_hub(slug: str) -> ActiveTimer | None:
    """Recover a hub-started timer whose response was lost in transit.

    ``hub_server._handle_timer_action`` writes the clock-in entry and
    ``~/.halyard/active`` *before* it sends its response, so a dropped
    connection (``ConnectionAbortedError`` out of ``_respond_json``) leaves a
    committed timer behind while ``hub_client._request`` returns ``None`` —
    the same ``None`` it returns when the hub was never reachable at all.
    Falling straight through to ``_start_timer_local`` then finds the state
    the hub just wrote and raises ``TimerAlreadyRunning``, telling the user
    their successful start failed and advising them to stop the work they
    just began.

    Ask the hub what it actually did, on a fresh connection. Adopt only when
    the hub is reachable *and* names our slug *and* the on-disk record
    agrees; if the hub does not answer we return None and the caller falls
    through unchanged, so a stale active file from a crashed run still
    raises TimerAlreadyRunning rather than being silently adopted.
    """
    from halyard.hub_client import read_state

    state = read_state()
    if not state or state.get("project") != slug:
        return None

    # Report the timer's real age, not a reset clock — a wrong start time is
    # harder to notice than a wrong error message, and it feeds billing.
    active = _reports_mod.read_active_timer(prefer_hub=False)
    if active is None or active.slug != slug:
        return None
    return active


def _start_timer_local(project_dir: Path, slug: str) -> ActiveTimer:
    timeclock = project_dir / "time.timeclock"
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with locked_file(timeclock, "a") as f:
        # Re-check inside the lock so two concurrent callers cannot both pass
        # the "no active timer" check and both write a clock-in entry.
        active = _reports_mod.read_active_timer(prefer_hub=False)
        if active is not None:
            raise TimerAlreadyRunning(active.slug)

        f.write(f"i {ts} {slug}\n")
        # Atomic active-timer state file written while holding the lock
        write_active_timer(timeclock, slug, ts)

    return ActiveTimer(slug=slug, timeclock=timeclock, started=ts, elapsed_minutes=0)


def stop_timer(project_dir: Path, *, direct: bool = False) -> StopResult:
    """Stop the active timer and invoke backfill_window.

    Writes the clock-out entry to the timeclock under flock.
    Removes ~/.halyard/active (missing_ok=True).
    Invokes backfill_window on the window just closed.
    Returns StopResult(was_running=False) if no timer was active.
    """
    if not direct:
        hub_result = _try_stop_timer_via_hub(project_dir)
        if hub_result is not None:
            return hub_result
    return _stop_timer_local(project_dir)


def _stop_timer_local(project_dir: Path) -> StopResult:
    active = _reports_mod.read_active_timer(prefer_hub=False)
    if active is None:
        return StopResult(was_running=False)

    timeclock = active.timeclock
    if timeclock is None or not timeclock.exists():
        # Active file is stale — clean it up
        atomic_unlink(_reports_mod._HALYARD_ACTIVE)
        return StopResult(was_running=False)

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    slug = active.slug

    # Clock-out under exclusive lock.
    # After acquiring the lock, re-check that the active file still exists —
    # a concurrent stop_timer may have already written the clock-out and
    # removed it.  If so, return early to avoid a duplicate ``o`` line.
    # v2.17 task 5.6: unlink(missing_ok=True) is done inside the lock so the
    # check-then-unlink is atomic with respect to other lock holders.
    wrote_clockout = False
    with locked_file(timeclock, "a") as f:
        if _reports_mod._HALYARD_ACTIVE.exists():
            f.write(f"o {ts}\n")
            # v2.17 task 5.6: unlink active-timer file inside the lock
            atomic_unlink(_reports_mod._HALYARD_ACTIVE)
            wrote_clockout = True

    if not wrote_clockout:
        return StopResult(was_running=False)

    elapsed: float | None = None
    count = 0
    if active.started:
        try:
            start_dt = datetime.strptime(active.started, "%Y-%m-%d %H:%M:%S")
            end_dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
            elapsed = (end_dt - start_dt).total_seconds()
            count = backfill_window(timeclock.parent, start_dt, end_dt, slug)
        except Exception as e:
            _log_error("backfill_window failed in stop_timer", e)
            console.print(
                f"[yellow]Warning:[/] attribution backfill skipped "
                f"({type(e).__name__}). See ~/.halyard/halyard.log."
            )

    return StopResult(was_running=True, slug=slug, elapsed_seconds=elapsed, backfill_count=count)


def _try_start_timer_via_hub(project_dir: Path, slug: str) -> ActiveTimer | None:
    from halyard.hub_client import start_timer as hub_start_timer

    result = hub_start_timer(project_dir, slug)
    if result is None:
        return None
    if result.get("error") == "already_running":
        project = result.get("project")
        raise TimerAlreadyRunning(str(project or slug))
    if "_hub_error" in result:
        # Hub is up but rejected the start; surface it rather than starting a
        # divergent local timer the Hub doesn't know about.
        raise HubStateError(f"Hub rejected timer start: {_hub_error_detail(result)}")

    started_raw = result.get("started_at")
    started = _started_label(started_raw) if isinstance(started_raw, str) else None
    timeclock_raw = result.get("timeclock")
    timeclock = Path(timeclock_raw) if isinstance(timeclock_raw, str) and timeclock_raw else None
    return ActiveTimer(slug=slug, timeclock=timeclock, started=started, elapsed_minutes=0)


def _try_stop_timer_via_hub(project_dir: Path) -> StopResult | None:
    from halyard.hub_client import stop_timer as hub_stop_timer

    result = hub_stop_timer(project_dir)
    if result is None:
        return None
    if "_hub_error" in result:
        # Hub is up but rejected the stop; degrade to a no-op (report nothing
        # was stopped) instead of writing a local clock-out behind its back.
        from halyard.ai_log import _log_error

        _log_error(
            "hub stop_timer rejected; skipping local fallback",
            HubStateError(f"Hub rejected timer stop: {_hub_error_detail(result)}"),
        )
        return StopResult(was_running=False)
    return StopResult(
        was_running=bool(result.get("was_running")),
        slug=result.get("project") if isinstance(result.get("project"), str) else None,
        elapsed_seconds=(
            float(result["elapsed_seconds"]) if result.get("elapsed_seconds") is not None else None
        ),
        backfill_count=int(result.get("backfill_count") or 0),
    )


def _hub_error_detail(result: dict[str, object]) -> str:
    detail = result.get("detail")
    if isinstance(detail, str) and detail:
        return detail
    return f"HTTP {result.get('_hub_error')}"


def _started_label(value: str) -> str | None:
    with contextlib.suppress(ValueError):
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M:%S")
    return None


# ---------------------------------------------------------------------------
# Default file contents written by `halyard init`
# ---------------------------------------------------------------------------

_HALYARD_TOML_TEMPLATE = """\
[business]
name = "{business_name}"
currency = "USD"
default_due_days = 30

[invoicing]
counter = 0
prefix = "{{{{year}}}}-{{{{month:02d}}}}-{{{{client_slug}}}}"
"""

_CLIENTS_TOML = """\
# Add your clients here — one [[client]] block per client.
#
# [[client]]
# slug = "acme"            # required; lowercase letters, digits, hyphens
# name = "Acme Corp"       # required; display name on invoices
# hourly_rate = 150        # required; numeric, in the project currency
# email = "ap@acme.com"    # optional
# address = \"\"\"           # optional; multi-line OK
# 123 Main St
# Anytown, ST 12345
# \"\"\"
"""

_PROJECTS_TOML = """\
# Add your projects here — one [[project]] block per project.
#
# [[project]]
# slug = "auth-migration"   # required; scoped under the client
# client_slug = "acme"      # required; must match a slug in clients.toml
# name = "Auth migration"   # required; display name on invoices
# hourly_rate = 175         # optional; overrides the client rate for this project
"""

_TIMECLOCK = """\
; Halyard timeclock — hledger-compatible
; i YYYY-MM-DD HH:MM:SS client:project  optional comment
; o YYYY-MM-DD HH:MM:SS
"""

_AI_SESSIONS_LOG = """\
; Halyard AI session log — spec: https://halyard.dev/spec/ai-sessions/v1
; s <start> <end> <tool> <model> <input_tok> <output_tok> <cost_usd> [key=value ...]
"""

_AI_PLANS_TOML = """\
# AI Plans — configure how Halyard tracks AI subscription and seat costs.
# Uncomment and fill in the blocks below for your active plans.
#
# [[plan]]
# slug = "claude-max"            # unique name for this plan
# tool = "claude-code"           # tool slug: claude-code, cursor, copilot, ...
# billing = "seat"               # seat | api | credits
# monthly_usd = 200              # cost per month in USD
# allocation = "active_minutes"  # active_minutes | session_count | manual
# starts_on = "2026-01-01"       # ISO date when plan began
#
# [[plan]]
# slug = "cursor-pro"
# tool = "cursor"
# billing = "credits"
# monthly_usd = 20
# included_credits = 500
# credit_to_usd = 0.04           # USD per credit (monthly_usd / included_credits)
# allocation = "credits"
# starts_on = "2026-01-01"
"""

_GITIGNORE = """\
# Halyard
.halyard/
.halyard-cache/
.DS_Store

# Uncomment the line below to keep generated PDFs out of version control.
# invoices/*.pdf
"""


def scaffold_project(target_dir: Path, hub: bool = False) -> None:
    """Create the full Halyard project layout in target_dir."""
    config_file = target_dir / "halyard.toml"

    if config_file.exists():
        console.print(
            "[bold red]Error:[/] [bold]halyard.toml[/] already exists here.\n"
            "Remove or move it before re-initializing."
        )
        raise typer.Exit(code=1)

    business_name = _detect_business_name()
    halyard_toml = _HALYARD_TOML_TEMPLATE.format(business_name=business_name)
    # Defense in depth: business_name derives from `git config user.name`,
    # which a cloned repo's local .git/config controls. The sanitizer
    # should already make injection impossible; this round-trip guarantees
    # it regardless — if the rendered TOML doesn't parse back to exactly
    # the sanitized name, fall back to the safe default.
    try:
        parsed = tomllib.loads(halyard_toml)
        ok = parsed.get("business", {}).get("name") == business_name
    except tomllib.TOMLDecodeError:
        ok = False
    if not ok:
        halyard_toml = _HALYARD_TOML_TEMPLATE.format(business_name=_DEFAULT_BUSINESS_NAME)
    config_file.write_text(halyard_toml, encoding="utf-8")
    (target_dir / "clients.toml").write_text(_CLIENTS_TOML, encoding="utf-8")
    (target_dir / "projects.toml").write_text(_PROJECTS_TOML, encoding="utf-8")
    (target_dir / "time.timeclock").write_text(_TIMECLOCK, encoding="utf-8")
    (target_dir / "ai-sessions.log").write_text(_AI_SESSIONS_LOG, encoding="utf-8")
    (target_dir / "ai-plans.toml").write_text(_AI_PLANS_TOML, encoding="utf-8")
    (target_dir / "invoices").mkdir(exist_ok=True)
    _ensure_gitignore(target_dir / ".gitignore")

    from halyard.registry import register_project

    register_project(target_dir)

    if hub:
        set_hub(target_dir)

    console.print("[bold green]Halyard project initialized.[/]\n")
    if hub:
        console.print("[bold cyan]Hub set.[/] Sessions from all tools will land here by default.")
        console.print()
    console.print("Next steps:")
    console.print("  1. Edit [bold]halyard.toml[/] — confirm your business name and currency.")
    console.print("  2. Edit [bold]clients.toml[/] — add your first client with an hourly rate.")
    console.print("\nTrack time: halyard start/stop   |   View AI spend: halyard report")
    console.print(
        "\n[dim]Tip: commit halyard.toml and clients.toml to git — rate and config changes "
        "are then fully auditable when reviewing past invoices.[/]"
    )


def interactive_assign_unattributed(
    explicit_project: str | None = None,
    project_dir: Path | None = None,
) -> None:
    """Interactive loop to assign or discard unattributed AI sessions."""
    # Resolve and validate once up front when a project is specified.
    resolved_dir: Path | None = project_dir or find_hub() or find_project_dir()
    if explicit_project is not None:
        if resolved_dir is None:
            console.print("[bold red]No hub or project found.[/] Run halyard hub set <path> first.")
            return
        if not _is_valid_project(explicit_project, resolved_dir):
            console.print(
                f"[bold red]Error:[/] Project '[bold]{explicit_project}[/]' not found "
                f"in {resolved_dir / 'projects.toml'}."
            )
            raise typer.Exit(code=1)

    global_log = unattributed_log_path()
    snapshot = global_log.read_text(encoding="utf-8").splitlines() if global_log.exists() else []
    if any(line.strip().startswith("s ") for line in snapshot):
        assigned = 0
        hubbed = 0
        discarded = 0
        skipped = 0
        # Collect processed line strings and rewrite the file ONCE at the end
        # under a lock. Rewriting per-iteration (outside any lock) would clobber
        # sessions a concurrent hook appended between the read and each write.
        to_drop: list[str] = []

        for line in snapshot:
            if not line.strip().startswith("s "):
                continue
            session = AiSession.from_log_line(line)
            if session is None:
                skipped += 1
                continue

            console.print(
                "\n[bold]Unattributed session[/]\n"
                f"  {session.start:%Y-%m-%d %H:%M} → {session.end:%H:%M}\n"
                f"  {session.tool} / {session.model}  ${session.cost_usd:.4f}\n"
                f"  tags: {', '.join(session.tags) if session.tags else '(none)'}"
            )

            choice = (
                "a"
                if explicit_project
                else typer.prompt("[a]ssign / [h]ub / [d]iscard / [s]kip", default="s")
                .strip()
                .lower()[:1]
            )

            if choice == "a":
                target_project = explicit_project or typer.prompt("Project slug").strip()
                target_dir = resolved_dir if explicit_project else find_hub() or find_project_dir()
                if target_dir is None:
                    console.print("[bold red]No current project or hub found.[/] Skipping session.")
                    skipped += 1
                    continue

                if not explicit_project and not _is_valid_project(target_project, target_dir):
                    console.print(
                        f"[bold red]Error:[/] Project '[bold]{target_project}[/]' not found "
                        f"in {target_dir / 'projects.toml'}."
                    )
                    skipped += 1
                    continue

                append_session(
                    target_dir,
                    replace(session, project=target_project, attr_method="manual"),
                )
                to_drop.append(line)
                assigned += 1
            elif choice == "h":
                hub_dir = find_hub()
                if hub_dir is None:
                    console.print("[bold red]No hub configured.[/] Skipping session.")
                    skipped += 1
                    continue
                append_session(hub_dir, session)
                to_drop.append(line)
                hubbed += 1
            elif choice == "d":
                if typer.confirm("Discard this session?", default=False):
                    to_drop.append(line)
                    discarded += 1
                else:
                    skipped += 1
            else:
                skipped += 1

        if to_drop:
            _remove_lines_atomic(global_log, to_drop)

        console.print(
            f"\n[bold green]Done.[/] {assigned} assigned, {hubbed} moved to hub, "
            f"{discarded} discarded, {skipped} skipped."
        )
        return

    project_dir = find_project_dir()
    if project_dir is None:
        console.print("[yellow]No unattributed sessions.[/]")
        return

    from halyard.reports import get_active_project

    target_project = explicit_project or get_active_project(project_dir)
    if not target_project:
        console.print(
            "[bold red]Error:[/] No project provided and no active timer. "
            "Use [bold]--project client:project[/]."
        )
        raise typer.Exit(code=1)

    if not _is_valid_project(target_project, project_dir):
        console.print(
            f"[bold red]Error:[/] Project '[bold]{target_project}[/]' not found "
            f"in {project_dir / 'projects.toml'}."
        )
        raise typer.Exit(code=1)

    changed = assign_unattributed_sessions(project_dir, target_project)
    if changed:
        console.print(
            f"[bold green]Assigned[/] {changed} unattributed session(s) to "
            f"[bold]{target_project}[/]."
        )
    else:
        console.print("[yellow]No unattributed sessions found.[/]")


def interactive_confirm_attribution(project_dir: Path) -> None:
    """Review and confirm AI sessions with project attribution inferred from timeclock overlap."""
    from halyard.ledger import infer_project_attribution
    from halyard.reports import parse_timeclock

    log_path = project_dir / AI_LOG_FILENAME
    if not log_path.exists():
        console.print("[yellow]No ai-sessions.log found in this project.[/]")
        return

    tc_entries = parse_timeclock(project_dir / "time.timeclock")
    if not tc_entries:
        console.print(
            "[yellow]No timeclock entries found.[/] Attribution inference requires "
            "time.timeclock data. Run [bold]halyard start[/] to begin tracking time."
        )
        return

    raw_lines = log_path.read_text(encoding="utf-8").splitlines()
    candidates: list[tuple[str, AiSession, str]] = []

    for raw_line in raw_lines:
        line = raw_line.rstrip()
        if not (line.startswith("s ") and " project=" not in line):
            continue
        session = AiSession.from_log_line(line)
        if session is None:
            continue
        inferred = infer_project_attribution(session, tc_entries)
        if inferred is not None:
            candidates.append((line, session, inferred))

    if not candidates:
        console.print("[green]No unattributed sessions with inferred attribution found.[/]")
        return

    console.print(f"\n[bold]{len(candidates)} session(s) with inferred attribution[/]\n")

    confirmations: list[tuple[str, str]] = []
    confirmed_count = rejected = skipped = 0

    for raw_line, session, inferred in candidates:
        duration = max(1, int((session.end - session.start).total_seconds() // 60))
        console.print(
            f"\n  {session.start:%Y-%m-%d %H:%M} → {session.end:%H:%M}  ({duration}m)\n"
            f"  {session.tool} / {session.model}  ${session.cost_usd:.4f}\n"
            f"  Inferred: [bold cyan]{inferred}[/]"
        )
        choice = typer.prompt("  [y]es / [n]o / [s]kip", default="s").strip().lower()[:1]
        if choice == "y":
            confirmations.append((raw_line, inferred))
            confirmed_count += 1
        elif choice == "n":
            rejected += 1
        else:
            skipped += 1

    if confirmations:
        count = confirm_session_attributions(project_dir, confirmations)
        console.print(f"\n[bold green]{count} session(s) attributed.[/]")
    else:
        console.print("\n[yellow]No attributions confirmed.[/]")

    parts = []
    if rejected:
        parts.append(f"{rejected} rejected")
    if skipped:
        parts.append(f"{skipped} skipped")
    if parts:
        console.print(f"  {', '.join(parts)}")


def _is_valid_project(slug: str, project_dir: Path) -> bool:
    """Return True if slug exists in projects.toml."""
    path = project_dir / "projects.toml"
    if not path.exists():
        return False
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        client_part, _, project_part = slug.partition(":")
        for entry in data.get("project", []):
            if entry.get("slug") == slug:
                return True
            if (
                ":" in slug
                and entry.get("client_slug") == client_part
                and entry.get("slug") == project_part
            ):
                return True
    except Exception as e:
        _log_error("projects.toml parse failed in _is_valid_project", e)
        console.print(
            f"[yellow]Warning:[/] could not parse projects.toml "
            f"({type(e).__name__}). See ~/.halyard/halyard.log."
        )
    return False


_DEFAULT_BUSINESS_NAME = "Your Name Consulting"


def _sanitize_business_name(raw: str) -> str:
    """Make a git user.name safe to embed in a double-quoted TOML string.

    `git config user.name` is attacker-controllable via a cloned repo's
    local .git/config. Strip the only characters that can break out of a
    TOML basic string (`"` and `\\`) plus all control characters, collapse
    whitespace, and length-cap. Empty result → safe default.
    """
    no_ctrl = re.sub(r"[\x00-\x1f\x7f]", " ", raw)
    no_meta = no_ctrl.replace('"', "").replace("\\", "")
    collapsed = " ".join(no_meta.split())[:80].strip()
    return f"{collapsed} Consulting" if collapsed else _DEFAULT_BUSINESS_NAME


def _detect_business_name() -> str:
    try:
        result = subprocess.run(
            ["git", "config", "user.name"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        name = result.stdout.strip()
        if name:
            return _sanitize_business_name(name)
    except Exception as e:
        _log_error("git config user.name failed in _detect_business_name", e)
    return _DEFAULT_BUSINESS_NAME


def _ensure_gitignore(path: Path) -> None:
    """Create or append the Halyard .gitignore block without removing user rules."""
    if not path.exists():
        path.write_text(_GITIGNORE, encoding="utf-8")
        return

    existing = path.read_text(encoding="utf-8")
    existing_lines = set(existing.splitlines())
    missing_lines = [
        line for line in _GITIGNORE.splitlines() if line and line not in existing_lines
    ]

    if not missing_lines:
        return

    separator = "\n" if existing.endswith("\n") else "\n\n"
    path.write_text(existing + separator + "\n".join(missing_lines) + "\n", encoding="utf-8")


def _remove_lines_atomic(path: Path, drop: list[str]) -> None:
    """Remove exactly the lines in *drop* from *path*, once, under a lock.

    Re-reads the file inside the lock and removes each dropped line by
    occurrence count, so sessions a concurrent hook appended between the
    initial snapshot and now are preserved instead of being clobbered.
    Counting (rather than identity) makes duplicate serialized sessions
    unambiguous: drop exactly as many copies as were processed.
    """
    from collections import Counter

    remaining_to_drop: Counter[str] = Counter(drop)
    with locked_file(path, "r+") as f:
        current = f.read().splitlines()
        kept: list[str] = []
        for line in current:
            if remaining_to_drop.get(line, 0) > 0:
                remaining_to_drop[line] -= 1
                continue
            kept.append(line)
        f.seek(0)
        f.truncate()
        if kept:
            f.write("\n".join(kept) + "\n")
