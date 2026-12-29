"""Deterministic delivery orderings for Hub starts. No sleeps or live sockets."""

import json
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from unittest.mock import Mock

import pytest
from freezegun import freeze_time

from halyard import hub_client, orchestration, reports
from halyard.hub_server import HubServer

SLUG = "acme:auth"


@pytest.fixture()
def project(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr("pathlib.Path.home", lambda: home)
    monkeypatch.setattr(reports, "_HALYARD_ACTIVE", home / ".halyard" / "active")
    root = tmp_path / "project"
    root.mkdir()
    (root / "halyard.toml").write_text("[business]\n", encoding="utf-8")
    monkeypatch.setattr("halyard.registry.read_registry", lambda: [root])
    hub = HubServer(root, port=0)
    monkeypatch.setattr(hub, "emit", Mock())
    return root, hub


def _deliver(hub, payload):
    handler = Mock()
    handler._authorized.return_value = True
    handler._read_body.return_value = json.dumps(payload).encode()
    hub._handler()._handle_timer_action(handler)
    if handler._respond_error.called:
        return handler._respond_error.call_args.args
    return handler._respond_json.call_args.args


def _payload(root, request_id):
    return {"action": "start", "project_dir": str(root), "project": SLUG, "request_id": request_id}


@pytest.mark.parametrize("probe", ["stale", "offline"])
def test_late_commit_after_client_timeout(project, monkeypatch, probe):
    root, hub = project
    pending = []

    def request(method, path, *, payload=None, token):
        if method == "POST":
            pending.append(payload)
            return None
        # GET observes no timer. POST commits before GET's stale reply arrives.
        snapshot = hub._state_payload()
        assert snapshot["project"] is None
        with freeze_time("2026-12-29 10:00:00"):
            assert _deliver(hub, pending[0])[0] == HTTPStatus.OK
        return (200, snapshot) if probe == "stale" else None

    monkeypatch.setattr(hub_client, "_request", request)
    with freeze_time("2026-12-29 10:05:00"):
        timer = orchestration.start_timer(root, SLUG)
    assert timer.started == "2026-12-29 10:00:00"
    assert timer.elapsed_minutes == 5
    assert (root / "time.timeclock").read_text().splitlines() == ["i 2026-12-29 10:00:00 acme:auth"]


def test_fallback_wins_then_delayed_hub_request_arrives(project, monkeypatch):
    root, hub = project
    request = Mock(return_value=None)
    monkeypatch.setattr(hub_client, "_request", request)
    timer = orchestration.start_timer(root, SLUG)
    payload = request.call_args_list[0].kwargs["payload"]
    assert _deliver(hub, payload)[0] == HTTPStatus.OK
    assert hub.state.project == SLUG
    assert hub.state.started_at.strftime("%Y-%m-%d %H:%M:%S") == timer.started
    assert len((root / "time.timeclock").read_text().splitlines()) == 1


def test_independent_start_cannot_adopt_same_slug(project, monkeypatch):
    root, hub = project
    assert _deliver(hub, _payload(root, "a" * 32))[0] == 200
    monkeypatch.setattr(
        hub_client, "_request", Mock(side_effect=[None, (200, hub._state_payload())])
    )
    with pytest.raises(orchestration.TimerAlreadyRunning):
        orchestration.start_timer(root, SLUG)
    assert _deliver(hub, _payload(root, "b" * 32))[0] == 409
    assert len((root / "time.timeclock").read_text().splitlines()) == 1


def test_duplicate_delivery_and_replay_after_stop(project):
    root, hub = project
    payload = _payload(root, "c" * 32)
    with ThreadPoolExecutor(max_workers=4) as pool:
        replies = list(pool.map(lambda _: _deliver(hub, payload), range(4)))
    assert replies[0][0] == 200
    assert replies == [replies[0]] * 4
    assert hub.emit.call_count == 2
    assert hub._stop_timer_once(root, None)["was_running"]
    assert _deliver(hub, payload) == replies[0]
    assert hub.state.project is None
    assert reports.read_active_timer() is None
    assert len((root / "time.timeclock").read_text().splitlines()) == 2


@pytest.mark.parametrize("bad_id", [None, "", "a" * 31, "G" * 32, 42])
def test_bad_id_is_rejected_before_mutation(project, bad_id):
    root, hub = project
    assert _deliver(hub, _payload(root, bad_id))[0] == 400
    assert not (root / "time.timeclock").exists()
    assert not reports._HALYARD_ACTIVE.exists()


def test_matching_id_cannot_adopt_another_timeclock(project, monkeypatch):
    root, hub = project
    other = root.parent / "other"
    other.mkdir()
    monkeypatch.setattr("halyard.registry.read_registry", lambda: [root, other])
    assert _deliver(hub, _payload(root, "a" * 32))[0] == 200
    assert _deliver(hub, _payload(other, "a" * 32))[0] == 409
    assert reports.read_active_timer().timeclock == root / "time.timeclock"


def test_start_receipts_are_bounded_and_stop_identity_stays_unique(project, monkeypatch):
    root, hub = project
    monkeypatch.setattr("halyard.hub_server._MAX_START_RESULTS", 1)
    generations = []
    with freeze_time("2026-12-29 10:00:00"):
        for marker in ("a", "b", "a"):
            assert _deliver(hub, _payload(root, marker * 32))[0] == 200
            generations.append(reports.read_active_timer().timer_id)
            assert hub._stop_timer_once(root, None)["was_running"]
    assert len(hub._start_results) == 1
    assert len(set(generations)) == 3
