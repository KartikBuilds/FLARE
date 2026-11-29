"""Phase 4: the whole backend path through the HTTP API, with the real compiler and Slither."""

import json
import logging
import re
import threading
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from flare import service
from flare.api import create_app
from flare.config import load_settings

FIX = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.slither


def make_client(tmp_path, **env):
    db = tmp_path / "flare.db"
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(db), **env}))), db


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)[0]


def submit(client, path: Path, name=None):
    return client.post("/scan", json={"name": name or path.name, "source": path.read_text()})


def test_real_contract_gives_a_traceable_stored_result(client):
    resp = submit(client, FIX / "locked_ether.sol")
    assert resp.status_code == 200
    body = resp.json()
    uuid.UUID(body["scan_id"])
    assert body["status"] == "complete" and body["overall_level"] == "High"
    f = body["findings"][0]
    assert (f["rule_id"], f["rule_version"], f["category"]) == ("FL-MR-001", "1", "Missing Recovery")
    assert f["evidence"] and f["recommendation"] and f["line_start"] >= 5
    assert body["analyzers"][0]["name"] == "slither" and body["analyzers"][0]["exit_code"] == 0
    assert body["not_checked"] and body["disclaimer"]
    fetched = client.get(f"/results/{body['scan_id']}")
    assert fetched.status_code == 200 and fetched.json() == body


def test_clean_contract_is_reported_as_none_found_not_safe(client):
    body = submit(client, FIX / "safe_vault.sol").json()
    assert body["status"] == "complete" and body["findings"] == [] and body["overall_level"] == "None found"
    assert "not an audit" in body["disclaimer"]


def test_custom_detector_result_through_the_api(client):
    body = submit(client, ROOT / "benchmark/contracts/withdrawal-failures/wf_v1_lottery.sol").json()
    assert {"FL-WF-001"} <= {f["rule_id"] for f in body["findings"]}


def test_compile_failure_is_stored_and_labelled(client):
    resp = submit(client, FIX / "does_not_compile.sol")
    body = resp.json()
    assert resp.status_code == 200
    assert body["status"] == "failed" and body["error"]["code"] == "COMPILE_FAILED"
    assert body["findings"] == [] and body["overall_level"] is None
    assert client.get(f"/results/{body['scan_id']}").json() == body


def test_timeout_is_labelled_incomplete(tmp_path):
    from flare.config import Settings
    settings = Settings(max_bytes=500_000, max_lines=3000, scan_timeout_s=0.01, log_level="INFO",
                        db_path=tmp_path / "f.db")
    client = TestClient(create_app(settings))
    body = submit(client, FIX / "locked_ether.sol").json()
    assert body["status"] == "incomplete" and body["error"]["code"] == "TIMEOUT"
    assert body["findings"] == [] and body["overall_level"] is None


def test_input_errors_are_rejected_before_analysis_and_not_stored(tmp_path):
    client, db = make_client(tmp_path)
    resp = client.post("/scan", json={"name": "A.sol", "source": "contract A {}"})
    assert resp.status_code == 422 and resp.json()["error"]["code"] == "NO_PRAGMA"
    import sqlite3
    assert sqlite3.connect(db).execute("select count(*) from scans").fetchone()[0] == 0


def test_results_survive_a_restart(tmp_path):
    first, db = make_client(tmp_path)
    scan_id = submit(first, FIX / "locked_ether.sol").json()["scan_id"]
    second, _ = make_client(tmp_path)
    assert second.get(f"/results/{scan_id}").json()["scan_id"] == scan_id


def test_reports_match_the_stored_result(client):
    body = submit(client, FIX / "locked_ether.sol").json()
    sid = body["scan_id"]
    js = client.get(f"/results/{sid}/report", params={"format": "json"})
    # The report is the stored record; the live host sandbox status is not part of what was stored.
    assert js.status_code == 200 and json.loads(js.text) == {k: v for k, v in body.items() if k != "sandbox"}
    md = client.get(f"/results/{sid}/report", params={"format": "md"})
    assert md.status_code == 200 and md.headers["content-type"].startswith("text/markdown")
    assert "FL-MR-001" in md.text and f"lines {body['findings'][0]['line_start']}-" in md.text
    # Phase 5 added PDF (FR-07); its content is checked in tests/test_phase5_api.py.
    assert client.get(f"/results/{sid}/report", params={"format": "pdf"}).status_code == 200
    assert client.get(f"/results/{sid}/report", params={"format": "html"}).status_code == 422
    assert client.get(f"/results/{uuid.uuid4()}/report").status_code == 404


def test_busy_server_rejects_instead_of_queueing(tmp_path, monkeypatch):
    client, _ = make_client(tmp_path, FLARE_MAX_CONCURRENT_SCANS="1")
    started, release = threading.Event(), threading.Event()
    real = service.run_scan_source

    def slow(*a, **k):
        started.set(); release.wait(30)
        return real(*a, **k)
    monkeypatch.setattr(service, "run_scan_source", slow)
    first = {}
    t = threading.Thread(target=lambda: first.update(r=submit(client, FIX / "locked_ether.sol")))
    t.start(); assert started.wait(30)
    try:
        resp = submit(client, FIX / "safe_vault.sol")
        assert resp.status_code == 429 and resp.json()["error"]["code"] == "BUSY"
    finally:
        release.set(); t.join(60)
    assert first["r"].status_code == 200


CANARY = "CANARY_3b7e91c5a2d4"
SECRET_SRC = f'''// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;
// {CANARY}
contract Keeper {{
    string public tag = "{CANARY}";
    receive() external payable {{}}
}}
'''


def test_source_never_reaches_database_logs_or_responses(tmp_path, caplog, capfd):
    client, db = make_client(tmp_path)
    caplog.set_level(logging.DEBUG)
    good = client.post("/scan", json={"name": "K.sol", "source": SECRET_SRC})
    bad = client.post("/scan", json={"name": "B.sol", "source": SECRET_SRC.replace("{}", "{ uint x = \"s\"; }", 1).replace(
        "receive() external payable {}", 'receive() external payable { uint x = "%s"; }' % CANARY)})
    invalid = client.post("/scan", json={"name": "I.sol", "source": SECRET_SRC.replace("pragma solidity 0.8.24;", "")})
    sid = good.json()["scan_id"]
    md = client.get(f"/results/{sid}/report", params={"format": "md"}).text
    assert good.json()["status"] == "complete" and bad.json()["error"]["code"] == "COMPILE_FAILED"
    assert invalid.status_code == 422
    blob = good.text + bad.text + invalid.text + md + caplog.text + "".join(capfd.readouterr())
    assert CANARY not in blob
    raw = b"".join(p.read_bytes() for p in tmp_path.iterdir() if p.is_file())
    assert CANARY.encode() not in raw and raw.startswith(b"SQLite format 3")


def test_no_sample_or_placeholder_findings_in_production_code():
    text = "".join(p.read_text() for p in (ROOT / "flare").rglob("*.py"))
    assert not re.search(r"sample[_ ]findings?|fake[_ ]|mock[_ ]|dummy[_ ]|placeholder finding", text, re.I)


EXPECTED_OPENAPI = {
    ("post", "/scan"): {"200", "413", "422", "429", "500", "503"},
    ("get", "/results/{scan_id}"): {"200", "404", "422", "500"},
    ("get", "/results/{scan_id}/report"): {"200", "404", "422", "500"},
    ("get", "/health"): {"200"},
    ("get", "/"): {"200"},
    ("get", "/recommendations"): {"200"},
    ("get", "/benchmark"): {"200", "404", "500"},
}


def test_openapi_matches_documented_responses(tmp_path):
    """docs/api/CONTRACT.md and the generated OpenAPI document list the same status codes per route,
    and error responses use the FLARE envelope, not FastAPI's default validation schema."""
    app = create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")}))
    spec = app.openapi()
    got = {(m, path): set(op["responses"]) for path, ops in spec["paths"].items() for m, op in ops.items()}
    assert got == EXPECTED_OPENAPI
    assert "HTTPValidationError" not in spec["components"]["schemas"]
    err = spec["paths"]["/scan"]["post"]["responses"]["422"]["content"]["application/json"]["schema"]
    assert err == {"$ref": "#/components/schemas/ErrorEnvelope"}
    assert set(spec["components"]["schemas"]["ErrorBody"]["required"]) == {"code", "message", "request_id"}
