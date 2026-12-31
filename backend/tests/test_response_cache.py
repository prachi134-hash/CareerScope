from flask import Flask, abort, jsonify

from app.services import response_cache as rc


def setup_cache(monkeypatch, version=1):
    rc._store.clear()
    rc._data_version = None
    rc._last_version_check = 0.0

    current = {"value": version}

    monkeypatch.setattr(
        rc,
        "fetch_all",
        lambda sql, params=None: [{"v": current["value"]}],
    )

    return current


def make_app(calls):
    app = Flask(__name__)

    @app.get("/x")
    @rc.cached_json
    def x():
        calls.append(1)
        return jsonify(value=len(calls))

    @app.get("/bad")
    @rc.cached_json
    def bad():
        calls.append(1)
        abort(400)

    return app


def test_identical_requests_are_served_from_cache(monkeypatch):
    setup_cache(monkeypatch)
    calls = []
    client = make_app(calls).test_client()

    a = client.get("/x?role=A").get_json()
    b = client.get("/x?role=A").get_json()

    assert a == b == {"value": 1}
    assert len(calls) == 1

    client.get("/x?role=B")

    assert len(calls) == 2


def test_errors_are_not_cached(monkeypatch):
    setup_cache(monkeypatch)
    calls = []
    client = make_app(calls).test_client()

    first = client.get("/bad")
    second = client.get("/bad")

    assert first.status_code == 400
    assert second.status_code == 400
    assert len(calls) == 2


def test_cache_is_cleared_when_data_version_changes(monkeypatch):
    current = setup_cache(monkeypatch)

    monkeypatch.setattr(rc, "VERSION_CHECK_INTERVAL", -1)

    calls = []
    client = make_app(calls).test_client()

    first = client.get("/x").get_json()
    second = client.get("/x").get_json()

    assert first == second == {"value": 1}
    assert len(calls) == 1

    current["value"] = 2

    updated = client.get("/x").get_json()

    assert updated == {"value": 2}
    assert len(calls) == 2
    assert rc._data_version == 2
