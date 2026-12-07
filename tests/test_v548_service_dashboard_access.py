"""Regression coverage for service discovery and authenticated dashboard access."""

from __future__ import annotations

import plistlib
import shlex
from pathlib import Path
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from halyard.cli import app
from halyard.service_providers.launchd import LaunchdProvider
from halyard.service_providers.systemd import SystemdProvider

runner = CliRunner()
TOKEN = "a" * 64


@pytest.fixture()
def service_env(tmp_path, monkeypatch):
    """Use real registry discovery with a home directory outside the project."""
    home = tmp_path / "home"
    home.mkdir()
    project = tmp_path / "registered project"
    project.mkdir()
    (project / "halyard.toml").write_text("[business]\n", encoding="utf-8")
    (project / "ai-sessions.log").touch()
    monkeypatch.chdir(home)
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.setattr("halyard.registry.read_registry", lambda: [project])
    monkeypatch.setattr("halyard.hub.find_hub", lambda: None)
    monkeypatch.setattr("halyard.service._load_or_create_token", lambda: TOKEN)
    install = Mock()
    monkeypatch.setattr("halyard.service.install_service", install)
    return project, install


def test_install_from_home_aggregates_registered_sources(service_env):
    _, install = service_env
    result = runner.invoke(app, ["service", "install", "--port", "7433"])
    assert result.exit_code == 0, result.output
    install.assert_called_once_with(None, port=7433)
    # Rich may wrap the long URL onto another line.
    assert f"http://localhost:7433/?token={TOKEN}" in "".join(result.output.split())


def test_explicit_project_keeps_scope(service_env):
    project, install = service_env
    result = runner.invoke(app, ["service", "install", "--project-dir", str(project)])
    assert result.exit_code == 0, result.output
    install.assert_called_once_with(project.resolve(), port=7432)


def test_no_sources_fails_before_install(service_env, monkeypatch):
    _, install = service_env
    monkeypatch.setattr("halyard.registry.read_registry", lambda: [])
    result = runner.invoke(app, ["service", "install"])
    assert result.exit_code == 1
    assert "halyard init" in result.output
    install.assert_not_called()


def test_invalid_explicit_project_fails_before_install(service_env, tmp_path):
    _, install = service_env
    result = runner.invoke(app, ["service", "install", "--project-dir", str(tmp_path)])
    assert result.exit_code == 1
    assert "halyard.toml" in result.output
    install.assert_not_called()


def test_url_uses_port_from_existing_service(service_env, monkeypatch):
    provider = Mock()
    provider.get_port.return_value = 7433
    monkeypatch.setattr("halyard.service.get_provider", lambda label: provider)
    result = runner.invoke(app, ["service", "url"])
    assert result.exit_code == 0, result.output
    assert result.output == f"http://localhost:7433/?token={TOKEN}\n"


def test_url_port_override_needs_no_service(service_env, monkeypatch):
    provider = Mock(side_effect=AssertionError("must not inspect service"))
    monkeypatch.setattr("halyard.service.get_provider", provider)
    result = runner.invoke(app, ["service", "url", "--port", "7433"])
    assert result.exit_code == 0, result.output
    assert result.output == f"http://localhost:7433/?token={TOKEN}\n"


@pytest.mark.parametrize("port", ["0", "65536"])
def test_url_rejects_invalid_ports(service_env, port):
    result = runner.invoke(app, ["service", "url", "--port", port])
    assert result.exit_code == 2


@pytest.mark.parametrize("scoped", [False, True])
def test_systemd_command_preserves_scope_and_port(tmp_path, scoped):
    project = tmp_path / "project with spaces" if scoped else None
    provider = SystemdProvider("halyard-test")
    unit = provider._unit_file("/opt/tools/halyard", project, 7433)
    command = next(
        line.removeprefix("ExecStart=")
        for line in unit.splitlines()
        if line.startswith("ExecStart=")
    )
    args = shlex.split(command)
    expected = ["/opt/tools/halyard", "dashboard"]
    if scoped:
        expected.extend(["--project-dir", str(project)])
    assert args == [*expected, "--port", "7433"]
    assert "token=" not in unit


@pytest.mark.parametrize("scoped", [False, True])
def test_launchd_command_preserves_scope_and_port(tmp_path, scoped):
    project = tmp_path / "project & spaces" if scoped else None
    provider = LaunchdProvider("halyard-test")
    content = provider._plist("/opt/tools/halyard", project, 7433)
    plist = plistlib.loads(content.encode())
    expected = ["/opt/tools/halyard", "dashboard"]
    if scoped:
        expected.extend(["--project-dir", str(project)])
    assert plist["ProgramArguments"] == [*expected, "--port", "7433"]
    assert "token=" not in content
