"""R-01: the API must say which sandbox controls are active and which are not. Never imply a missing control ran."""
import pytest

from flare import sandbox
from flare.api import create_app
from flare.config import load_settings
from fastapi.testclient import TestClient

CONTROLS = {"environment_allow_list", "process_group_kill", "cpu_limit", "file_size_limit",
            "memory_limit", "network_isolation", "write_restriction"}


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})))


def test_describe_lists_every_control_with_enforced_flag_and_reason():
    d = sandbox.describe()
    assert set(d["controls"]) == CONTROLS
    for name, c in d["controls"].items():
        assert isinstance(c["enforced"], bool) and c["reason"], name
    assert d["controls"]["memory_limit"]["enforced"] == sandbox.status()["memory_limit"]


def test_unavailable_lists_exactly_the_controls_not_enforced(monkeypatch):
    fake = {k: True for k in CONTROLS}
    fake["memory_limit"] = False
    fake["network_isolation"] = False
    monkeypatch.setattr(sandbox, "status", lambda: fake)
    d = sandbox.describe()
    assert sorted(d["unavailable"]) == ["memory_limit", "network_isolation"]
    assert d["controls"]["network_isolation"]["enforced"] is False
    assert "did not apply" in d["controls"]["network_isolation"]["reason"]


def test_health_reports_sandbox_status(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["version"]
    assert set(body["sandbox"]["controls"]) == CONTROLS
    assert body["sandbox"]["unavailable"] == sandbox.describe()["unavailable"]
    assert "not an audit" not in str(body)


@pytest.mark.slither
def test_scan_result_carries_sandbox_status_for_the_scan_that_ran(client):
    from pathlib import Path
    src = (Path(__file__).parent / "fixtures" / "safe_vault.sol").read_text()
    body = client.post("/scan", json={"name": "safe_vault.sol", "source": src}).json()
    assert body["status"] == "complete"
    assert set(body["sandbox"]["controls"]) == CONTROLS
    got = client.get(f"/results/{body['scan_id']}").json()
    assert got["sandbox"] == body["sandbox"]
