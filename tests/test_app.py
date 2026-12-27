import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from app.main import create_app


def count(path, status="200", method="GET"):
    labels = {"method": method, "path": path, "status": status}
    return REGISTRY.get_sample_value("http_requests_total", labels) or 0


@pytest.fixture
def client():
    return TestClient(create_app(), raise_server_exceptions=False)


def test_home_shows_version(monkeypatch):
    monkeypatch.setenv("APP_VERSION", "abc123")
    response = TestClient(create_app()).get("/")
    assert response.json() == {"service": "launchpad-test-4", "version": "abc123"}
    assert REGISTRY.get_sample_value("app_info", {"version": "abc123"}) == 1


def test_requests_are_counted(client):
    before = count("/")
    client.get("/")
    client.get("/")
    assert count("/") == before + 2


def test_response_time_is_recorded(client):
    labels = {"method": "GET", "path": "/"}
    name = "http_request_duration_seconds_count"
    before = REGISTRY.get_sample_value(name, labels) or 0
    client.get("/")
    assert REGISTRY.get_sample_value(name, labels) == before + 1


def test_unknown_paths_share_one_label(client):
    before = count("unmatched", "404")
    client.get("/x1")
    client.get("/x2")
    assert count("unmatched", "404") == before + 2
    assert count("/x1", "404") == 0


def test_unknown_methods_share_one_label(client):
    before = count("unmatched", "404", method="OTHER")
    client.request("MADEUP1", "/x1")
    client.request("MADEUP2", "/x1")
    assert count("unmatched", "404", method="OTHER") == before + 2


def test_crash_counts_as_500():
    app = create_app()

    @app.get("/crash")
    def crash():
        raise RuntimeError("broken on purpose")

    response = TestClient(app, raise_server_exceptions=False).get("/crash")
    assert response.status_code == 500
    assert count("/crash", "500") == 1


def test_health_and_metrics_not_counted(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert 'path="/healthz"' not in body
    assert 'path="/metrics"' not in client.get("/metrics").text
