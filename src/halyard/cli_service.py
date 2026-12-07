"""halyard service — platform-agnostic background service management."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

console = Console()

app = typer.Typer(
    name="service", help="Manage the Halyard background services (The Hub / Dashboard)."
)


@app.command(name="install")
def service_install(
    port: int = typer.Option(7432, "--port", min=1, max=65535, help="Dashboard port."),
    project_dir: Path | None = typer.Option(
        None, "--project-dir", help="Show one project instead of all registered sources."
    ),
) -> None:
    """Install the dashboard as a login service, from any directory."""
    from halyard.reports import aggregate_session_dirs
    from halyard.service import dashboard_url, install_service

    if project_dir is not None:
        project_dir = project_dir.resolve()
        if not (project_dir / "halyard.toml").is_file():
            console.print("[bold red]Error:[/] --project-dir must contain halyard.toml.")
            raise typer.Exit(code=1)
    elif not aggregate_session_dirs():
        console.print(
            "[bold red]Error:[/] No Halyard project found. Run [bold]halyard init[/] "
            "first, or use [bold]--project-dir[/] for an existing project."
        )
        raise typer.Exit(code=1)

    try:
        url = dashboard_url(port)
        install_service(project_dir, port=port)
    except Exception as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(code=1) from exc

    console.print("[bold green]Service installed.[/] Halyard will start at login.")
    typer.echo(f"Dashboard: {url}")
    console.print("\nTo uninstall: [bold]halyard service uninstall[/]")


@app.command(name="uninstall")
def service_uninstall() -> None:
    """Uninstall the Halyard background service."""
    from halyard.service import uninstall_service

    try:
        removed = uninstall_service()
    except Exception as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(code=1) from exc

    if removed:
        console.print("[bold green]Service uninstalled.[/]")
    else:
        console.print("[yellow]Service is not installed.[/]")


@app.command(name="status")
def service_status_cmd() -> None:
    """Show background service status."""
    from halyard.service import service_status

    try:
        running, info = service_status()
        if running:
            console.print(f"[bold green]Running[/]  {info}")
        else:
            console.print(f"[yellow]Stopped[/]  {info}")
    except Exception as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(code=1) from exc


@app.command(name="url")
def service_url(
    port: int | None = typer.Option(
        None, "--port", min=1, max=65535, help="Override the installed service port."
    ),
) -> None:
    """Print the authenticated dashboard URL for this machine."""
    from halyard.service import dashboard_url

    try:
        typer.echo(dashboard_url(port))
    except Exception as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(code=1) from exc
