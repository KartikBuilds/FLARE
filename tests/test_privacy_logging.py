import logging

import pytest
from fastapi.testclient import TestClient

from flare import api
from flare.api import create_app
from flare.config import load_settings

MARKER = "SOURCE_MARKER_c81d"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})))


def _all_log_text(caplog):
    parts = []
    for r in caplog.records:
        parts.append(r.getMessage())
        parts.extend(str(v) for v in vars(r).values())
    return "\n".join(parts)


def test_submitted_source_never_reaches_logs(client, caplog):
    caplog.set_level(logging.DEBUG)
    source = f"pragma solidity ^0.8.0;\ncontract A {{ string s = \"{MARKER}\"; }}\n"
    client.post("/scan", json={"name": "A.sol", "source": source})
    client.post("/scan", json={"name": "A.sol", "source": f"import \"{MARKER}.sol\";\n"})
    assert MARKER not in _all_log_text(caplog)


def test_requests_are_logged_with_request_id_and_status(client, caplog):
    caplog.set_level(logging.INFO, logger="flare.api")
    resp = client.get("/health")
    records = [r for r in caplog.records if r.name == "flare.api"]
    assert records, "expected an access log record"
    rec = records[-1]
    assert rec.request_id == resp.headers["X-Request-ID"]
    assert rec.status == 200
    assert rec.path == "/health"


def test_unexpected_error_is_generic_and_logged_with_request_id(monkeypatch, caplog, tmp_path):
    from flare import source as source_mod

    def boom(*a, **k):
        raise RuntimeError(f"internal detail {MARKER}")

    from flare import service
    monkeypatch.setattr(service, "validate_text", boom)   # validation moved into the service in Phase 4
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})), raise_server_exceptions=False)
    caplog.set_level(logging.DEBUG)
    resp = client.post("/scan", json={"name": "A.sol", "source": "pragma solidity ^0.8.0;"})
    assert resp.status_code == 500
    body = resp.json()["error"]
    assert body["code"] == "INTERNAL_ERROR"
    assert "internal detail" not in resp.text and MARKER not in resp.text
    assert body["request_id"] == resp.headers["X-Request-ID"]
    assert MARKER not in _all_log_text(caplog)
    assert any(r.levelno >= logging.ERROR and getattr(r, "request_id", None) == body["request_id"] for r in caplog.records)
