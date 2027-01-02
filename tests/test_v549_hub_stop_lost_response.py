"""Committed Hub timer stops retain their result across immediate retries."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from pathlib import Path
from unittest.mock import Mock

import pytest
from freezegun import freeze_time

from halyard import hub_client, orchestration
from halyard.hub_server import HubServer


@pytest.fixture()
def timer(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.chdir(tmp_path)
    active = home / ".halyard" / "active"
    monkeypatch.setattr("halyard.reports._HALYARD_ACTIVE", active)
    project = tmp_path / "project"
    project.mkdir()
    (project / "halyard.toml").write_text("[business]\n", encoding="utf-8")
    monkeypatch.setattr("halyard.registry.read_registry", lambda: [project])
    backfill = Mock(return_value=3)
    monkeypatch.setattr(orchestration, "backfill_window", backfill)
    with freeze_time("2026-12-07 10:00:00"):
        orchestration.start_timer(project, "acme:auth", direct=True)
    hub = HubServer(project, port=0)
    return project, active, hub, backfill


def _request_handler(hub, payload, *, lose_response=False):
    """Drive the real handler without sockets, losing only the response bytes."""
    handler_class = hub._handler()
    handler = handler_class.__new__(handler_class)
    handler._authorized = lambda: True
    handler._read_body = lambda: json.dumps(payload).encode()
    responses = []

    def respond(status, data):
        if lose_response:
            raise ConnectionAbortedError("response lost after commit")
        responses.append((status, data))

    handler._respond_json = respond
    handler._respond_error = lambda status, message: responses.append((status, {"error": message}))
    handler._handle_timer_action()
    return None if lose_response else responses[-1]


def test_lost_stop_response_reports_original_elapsed_and_backfill(timer, monkeypatch):
    project, active, hub, backfill = timer
    calls = []

    def request(method, path, *, payload, token):
        calls.append(payload.copy())
        return _request_handler(hub, payload, lose_response=len(calls) == 1)

    monkeypatch.setattr(hub_client, "_request", request)
    with freeze_time("2026-12-07 10:05:00"):
        result = orchestration.stop_timer(project)
    assert result == orchestration.StopResult(True, "acme:auth", 300.0, 3)
    assert len(calls) == 2
    assert calls[0]["request_id"] == calls[1]["request_id"]
    assert not active.exists()
    assert (project / "time.timeclock").read_text().count("\no ") == 1
    backfill.assert_called_once()


def test_replay_does_not_stop_a_new_timer(timer):
    project, active, hub, backfill = timer
    payload = {"action": "stop", "project_dir": str(project), "request_id": "a" * 32}
    with freeze_time("2026-12-07 10:05:00"):
        first = _request_handler(hub, payload)
        orchestration.start_timer(project, "globex:reports", direct=True)
        hub.state.project = "globex:reports"
        replay = _request_handler(hub, payload)
    assert first == replay
    assert active.exists()
    assert hub.state.project == "globex:reports"
    assert orchestration._reports_mod.read_active_timer(prefer_hub=False).slug == "globex:reports"
    backfill.assert_called_once()


def test_concurrent_duplicate_stops_commit_once(timer):
    project, _, hub, backfill = timer
    barrier = threading.Barrier(2)

    def stop():
        barrier.wait(timeout=5)
        return hub._stop_timer_once(project, "a" * 32)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(stop) for _ in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert results[0] == results[1]
    assert results[0]["was_running"] is True
    backfill.assert_called_once()


@pytest.mark.parametrize("request_id", ["", "wrong", 42, "z" * 32])
def test_invalid_request_id_cannot_stop_timer(timer, request_id):
    project, active, hub, backfill = timer
    response = _request_handler(
        hub, {"action": "stop", "project_dir": str(project), "request_id": request_id}
    )
    assert response[0] == HTTPStatus.BAD_REQUEST
    assert active.exists()
    backfill.assert_not_called()


@pytest.mark.parametrize("identity", [{}, {"request_id": None}])
def test_legacy_request_still_stops(timer, identity):
    project, active, hub, backfill = timer
    response = _request_handler(hub, {"action": "stop", "project_dir": str(project), **identity})
    assert response[0] == HTTPStatus.OK
    assert response[1]["was_running"] is True
    assert not active.exists()
    assert not hub._stop_results
    backfill.assert_called_once()


def test_unavailable_hub_retains_local_fallback(timer, monkeypatch):
    project, active, _, backfill = timer
    request = Mock(return_value=None)
    monkeypatch.setattr(hub_client, "_request", request)
    result = orchestration.stop_timer(project)
    assert result.was_running
    assert not active.exists()
    assert request.call_count == 2
    backfill.assert_called_once()


def test_client_error_is_not_retried(timer, monkeypatch):
    project, active, _, backfill = timer
    request = Mock(return_value=(403, {"error": "rejected"}))
    monkeypatch.setattr(hub_client, "_request", request)
    assert not orchestration.stop_timer(project).was_running
    assert active.exists()
    request.assert_called_once()
    backfill.assert_not_called()


def test_server_error_retries_same_operation(timer, monkeypatch):
    project, _, _, _ = timer
    request = Mock(
        side_effect=[(500, {"error": "lost"}), (200, {"was_running": True, "project": "acme:auth"})]
    )
    monkeypatch.setattr(hub_client, "_request", request)
    assert hub_client.stop_timer(project)["was_running"] is True
    assert (
        request.call_args_list[0].kwargs["payload"] == request.call_args_list[1].kwargs["payload"]
    )


def test_stop_receipts_are_bounded(timer, monkeypatch):
    project, _, hub, _ = timer
    monkeypatch.setattr("halyard.hub_server._MAX_STOP_RESULTS", 2)
    for request_id in ("a" * 32, "b" * 32, "c" * 32):
        hub._stop_timer_once(project, request_id)
    assert len(hub._stop_results) == 2
    assert (project.resolve(), "a" * 32) not in hub._stop_results


def test_unix_to_tcp_retry_replays_original_stop(timer, monkeypatch, tmp_path):
    project, active, hub, backfill = timer
    monkeypatch.setenv("HALYARD_HUB_PORT", "54321")
    socket_path = tmp_path / "hub.sock"
    socket_path.touch()
    monkeypatch.setattr(hub_client, "_hub_disabled", lambda: False)
    monkeypatch.setattr(hub_client, "_unix_socket_path", lambda: socket_path)
    monkeypatch.setattr("halyard.service._load_or_create_token", lambda: "a" * 64)
    payloads = []

    def send(conn, method, path, body, headers):
        payload = json.loads(body)
        payloads.append(payload)
        return _request_handler(hub, payload, lose_response=len(payloads) == 1)

    monkeypatch.setattr(hub_client, "_send", send)
    result = orchestration.stop_timer(project)
    assert result.was_running
    assert result.backfill_count == 3
    assert len(payloads) == 2
    assert payloads[0] == payloads[1]
    assert not active.exists()
    backfill.assert_called_once()


def test_lost_both_responses_preserves_same_second_restart(timer, monkeypatch):
    project, active, hub, backfill = timer
    requests = []

    def request(method, path, *, payload, token):
        requests.append(payload)
        if len(requests) == 1:
            _request_handler(hub, payload, lose_response=True)
            orchestration.start_timer(project, "acme:auth", direct=True)
            hub.state.project = "acme:auth"
        return None

    monkeypatch.setattr(hub_client, "_request", request)
    with freeze_time("2026-12-07 10:00:00"):
        assert not orchestration.stop_timer(project).was_running
    assert active.exists()
    assert len(requests) == 2
    hub._stop_results.clear()
    assert not _request_handler(hub, requests[1])[1]["was_running"]
    assert hub.state.project == "acme:auth"
    assert active.exists()
    assert (project / "time.timeclock").read_text().count("\no ") == 1
    backfill.assert_called_once()


def test_legacy_active_file_can_still_stop_offline(timer, monkeypatch):
    project, active, _, backfill = timer
    active.write_text("\n".join(active.read_text().splitlines()[:3]) + "\n")
    monkeypatch.setattr(hub_client, "_request", Mock(return_value=None))
    assert orchestration.stop_timer(project).was_running
    assert not active.exists()
    backfill.assert_called_once()
