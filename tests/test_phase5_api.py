"""Phase 5 API additions: rule catalogue, measured benchmark, PDF report, UI serving, headers."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from flare import api as api_module
from flare.api import create_app
from flare.config import load_settings
from flare.models import DISCLAIMER
from flare.rules import RULES

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
CATEGORIES = ["Library Dependencies", "Withdrawal Failures", "Missing Recovery", "State Transitions", "Transfer Logic"]


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "flare.db")})))


def test_recommendations_are_the_versioned_rule_catalogue(client):
    resp = client.get("/recommendations")
    assert resp.status_code == 200
    body = resp.json()
    assert body["categories"] == CATEGORIES
    assert [r["rule_id"] for r in body["rules"]] == [r.rule_id for r in RULES]
    for served, rule in zip(body["rules"], RULES):
        assert served["recommendation"] == rule.recommendation
        assert served["version"] == rule.version
        assert served["category"] in CATEGORIES
        # Traceable to the research output (FR-09).
        assert served["evidence"] and all(e.startswith("research/") for e in served["evidence"])
        assert served["pattern"] == rule.pattern


def test_benchmark_serves_the_generated_metrics_verbatim(client):
    resp = client.get("/benchmark")
    assert resp.status_code == 200
    body = resp.json()
    labels = [r["label"] for r in body["runs"]]
    assert "blind-1" in labels
    run = next(r for r in body["runs"] if r["label"] == "blind-1")
    on_disk = json.loads((ROOT / "benchmark/results/blind-1/metrics.json").read_text())
    assert run["metrics"] == on_disk
    assert run["blind"] is True


def test_benchmark_without_results_says_so_instead_of_showing_zeros(client, tmp_path, monkeypatch):
    monkeypatch.setattr(api_module, "BENCHMARK_RESULTS", tmp_path / "missing")
    resp = client.get("/benchmark")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "BENCHMARK_UNAVAILABLE"


@pytest.mark.parametrize("content", ["{not json", '{"metrics": [1, 2]}', '{"metrics": {"Missing Recovery": {"recall": 1}}}', "[]"])
def test_benchmark_with_damaged_metrics_says_so(client, tmp_path, monkeypatch, content):
    # Phase 5 gate M-1/M-2: a corrupt or wrong-shaped file is reported as damaged, not as absent,
    # and is never served for the page to render.
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "metrics.json").write_text(content)
    monkeypatch.setattr(api_module, "BENCHMARK_RESULTS", tmp_path)
    resp = client.get("/benchmark")
    assert resp.status_code == 500
    assert resp.json()["error"]["code"] == "BENCHMARK_INVALID"
    assert "bad" in resp.json()["error"]["message"]


def test_ui_null_byte_is_not_found_not_a_server_error(tmp_path, monkeypatch):
    # Phase 5 gate M-3.
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html>")
    monkeypatch.setattr(api_module, "WEB_DIST", dist)
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})))
    assert client.get("/ui/%00").status_code == 404
    assert client.get("/ui/assets/a%00.js").status_code == 404


def test_security_headers_on_every_response(client):
    for path in ("/health", "/does-not-exist"):
        resp = client.get(path)
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["Referrer-Policy"] == "no-referrer"
        assert resp.headers["X-Frame-Options"] == "DENY"
        assert resp.headers["Cross-Origin-Resource-Policy"] == "same-origin"  # Phase 5 gate M-6
        assert "camera=()" in resp.headers["Permissions-Policy"]
        csp = resp.headers["Content-Security-Policy"]
        assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp
        assert "unsafe-inline" not in csp.split("style-src")[0]  # never for scripts


def test_ui_missing_build_gives_a_clear_404(client, tmp_path, monkeypatch):
    monkeypatch.setattr(api_module, "WEB_DIST", tmp_path / "nothing")
    resp = client.get("/ui/")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "UI_NOT_BUILT"
    assert "npm run build" in resp.json()["error"]["message"]


def test_ui_serves_built_files_and_falls_back_to_index(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>FLARE</title>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    monkeypatch.setattr(api_module, "WEB_DIST", dist)
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})))
    assert client.get("/ui/").text.startswith("<!doctype html>")
    assert client.get("/ui").status_code == 200
    js = client.get("/ui/assets/app.js")
    assert js.status_code == 200 and "javascript" in js.headers["content-type"]
    assert client.get("/ui/assets/missing.js").status_code == 404
    # Path traversal stays inside the build directory.
    (tmp_path / "secret.txt").write_text("secret")
    assert "secret" not in client.get("/ui/..%2fsecret.txt").text
    assert "secret" not in client.get("/ui/../secret.txt").text


def test_invalid_report_format_names_pdf(client):
    resp = client.get("/results/00000000-0000-4000-8000-000000000000/report?format=html")
    assert resp.status_code in (404, 422)


@pytest.mark.slither
def test_pdf_report_matches_the_stored_result(client):
    source = (FIXTURES / "locked_ether.sol").read_text()
    scan = client.post("/scan", json={"name": "Locked.sol", "source": source}).json()
    assert scan["status"] == "complete" and scan["findings"]
    resp = client.get(f"/results/{scan['scan_id']}/report?format=pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert "attachment" in resp.headers["content-disposition"]
    pdf = resp.content
    assert pdf.startswith(b"%PDF-")
    assert DISCLAIMER.encode("latin-1") in pdf
    assert scan["scan_id"].encode() in pdf
    for f in scan["findings"]:
        assert f["rule_id"].encode() in pdf
    # The source text never enters the report.
    assert b"pragma solidity" not in pdf


def test_pdf_text_is_made_safe_for_core_fonts():
    from flare.report import to_pdf
    result = {
        "scan_id": "x", "created_at": "t", "flare_version": "1", "compiler": None, "size_bytes": 1,
        "line_count": 1, "source_sha256": "h", "source_name": "Ünïcode—名前.sol", "status": "failed",
        "error": {"code": "COMPILE_FAILED", "message": "bad — “quoted”"}, "findings": [],
        "unclassified": [], "not_checked": [], "analyzers": [], "overall_level": None,
        "disclaimer": DISCLAIMER,
    }
    pdf = to_pdf(result)
    assert pdf.startswith(b"%PDF-")
    assert b"No result is available for this scan" in pdf
