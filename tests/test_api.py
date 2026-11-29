import uuid

import pytest
from fastapi.testclient import TestClient

from flare.api import create_app
from flare.config import load_settings

VALID = "pragma solidity ^0.8.20;\ncontract Vault { uint256 public x; }\n"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "flare.db")})))


def _assert_envelope(resp, code):
    body = resp.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]
    assert body["error"]["request_id"] == resp.headers["X-Request-ID"]


def test_health_reports_ok_without_secrets(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert "version" in resp.json()
    assert "secret" not in resp.text.lower()


def test_root_lists_documented_endpoints(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["name"] == "FLARE"


# Phase 1 asserted 501 ANALYSIS_NOT_CONNECTED for valid source. Superseded in Phase 4, when analysis was
# connected by design (docs/api/CONTRACT.md); the replacement behavior is tested in tests/test_api_scan.py.


@pytest.mark.parametrize(
    "source, name, status, code",
    [
        ("contract A {}\n", "A.sol", 422, "NO_PRAGMA"),
        ("import \"./Other.sol\";\n" + VALID, "A.sol", 422, "UNRESOLVED_IMPORT"),
        ("   \n", "A.sol", 422, "EMPTY_SOURCE"),
        (VALID, "A.txt", 422, "UNSUPPORTED_FILE_TYPE"),
        ("pragma solidity ^0.8.0;\n" + "// x\n" * 3001, "A.sol", 413, "TOO_MANY_LINES"),
        ("pragma solidity ^0.8.0;\n" + "a" * 600_000, "A.sol", 413, "FILE_TOO_LARGE"),
    ],
)
def test_invalid_source_is_rejected_with_documented_code(client, source, name, status, code):
    resp = client.post("/scan", json={"name": name, "source": source})
    assert resp.status_code == status
    _assert_envelope(resp, code)


def test_oversized_request_body_is_refused_before_parsing(client):
    resp = client.post("/scan", content=b"x" * 1_200_000, headers={"Content-Type": "application/json"})
    assert resp.status_code == 413
    _assert_envelope(resp, "FILE_TOO_LARGE")


def test_malformed_json_gives_generic_validation_error(client):
    resp = client.post("/scan", content=b"{not json", headers={"Content-Type": "application/json"})
    assert resp.status_code == 422
    _assert_envelope(resp, "VALIDATION_ERROR")
    assert "not json" not in resp.text


def test_missing_source_field_is_validation_error_without_echo(client):
    resp = client.post("/scan", json={"name": "A.sol"})
    assert resp.status_code == 422
    _assert_envelope(resp, "VALIDATION_ERROR")


def test_error_message_never_echoes_submitted_source(client):
    marker = "PRIVATE_MARKER_7f3a"
    resp = client.post("/scan", json={"name": "A.sol", "source": f"import \"{marker}.sol\";\n"})
    assert resp.status_code == 422
    assert marker not in resp.text


def test_unknown_scan_returns_not_found_not_sample_data(client):
    resp = client.get(f"/results/{uuid.uuid4()}")
    assert resp.status_code == 404
    _assert_envelope(resp, "SCAN_NOT_FOUND")


def test_malformed_scan_id_is_rejected(client):
    resp = client.get("/results/not-an-id")
    assert resp.status_code == 422
    _assert_envelope(resp, "INVALID_SCAN_ID")


def test_unregistered_routes_do_not_exist(client):
    # Phase 1-4 asserted /benchmark and /recommendations were absent (the prototype served sample data).
    # Phase 5 registers them backed only by generated metrics and the rule catalogue; that behavior is
    # tested in tests/test_phase5_api.py. Unknown paths are still 404.
    assert client.get("/sample-findings").status_code == 404
    assert client.get("/api/benchmark").status_code == 404
