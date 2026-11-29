"""R-12: DNS-rebinding protection. The local server answers only to loopback host names."""

from fastapi.testclient import TestClient

from flare import api as api_module
from flare.api import create_app
from flare.config import load_settings


def _client(tmp_path, base_url):
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})), base_url=base_url)


def test_default_allows_only_loopback_names():
    assert set(api_module.DEFAULT_ALLOWED_HOSTS) == {"127.0.0.1", "localhost", "[::1]"}


def test_loopback_hosts_are_served(tmp_path):
    for base in ("http://127.0.0.1:8000", "http://localhost:8000", "http://[::1]:8000"):
        assert _client(tmp_path, base).get("/health").status_code == 200, base


def test_a_rebinding_host_is_refused_without_data(tmp_path):
    resp = _client(tmp_path, "http://attacker.example:8000").get("/health")
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_HOST"
    assert "sandbox" not in resp.text
