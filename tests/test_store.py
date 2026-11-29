import json
import sqlite3

import pytest

from flare.store import Store, SCHEMA_VERSION

RESULT = {
    "status": "complete", "source_name": "A.sol", "source_sha256": "ab" * 32, "size_bytes": 120, "line_count": 9,
    "compiler": "0.8.24",
    "analyzers": [{"name": "slither", "version": "0.11.6", "status": "completed", "exit_code": 0,
                   "duration_ms": 900, "command": ["python", "-m", "flare.worker", "<source>", "solc-0.8.24"]}],
    "findings": [{"detector": "locked-ether", "analyzer": "slither", "category": "Missing Recovery",
                  "severity": "High", "confidence": "High", "line_start": 5, "line_end": 11,
                  "description": "d", "rule_id": "FL-MR-001", "rule_version": "1", "secondary_category": None,
                  "recommendation": "r", "evidence": ["research/patterns.md#P6"], "where": ["Box", "Box.donate"],
                  "classification": "classified"}],
    "error": None, "not_checked": ["x", "y"],
    "unclassified": [{"detector": "low-level-calls", "analyzer": "slither", "tool_impact": "Informational",
                      "confidence": "High", "line_start": 7, "line_end": 7, "title": "Low level calls"}],
    "flare_version": "0.1.0", "overall_level": "High", "disclaimer": "d",
}


def test_fresh_database_applies_schema(tmp_path):
    store = Store(tmp_path / "f.db")
    con = sqlite3.connect(tmp_path / "f.db")
    assert con.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert {"scans", "findings", "unclassified_findings"} <= tables


def test_opening_twice_is_idempotent(tmp_path):
    Store(tmp_path / "f.db").save(RESULT)
    Store(tmp_path / "f.db")
    assert sqlite3.connect(tmp_path / "f.db").execute("select count(*) from scans").fetchone()[0] == 1


def test_roundtrip_returns_what_was_saved(tmp_path):
    store = Store(tmp_path / "f.db")
    scan_id = store.save(RESULT)
    got = store.get(scan_id)
    assert got.pop("scan_id") == scan_id and got.pop("created_at")
    assert got == json.loads(json.dumps(RESULT))


def test_failed_result_roundtrips_without_findings(tmp_path):
    failed = {**RESULT, "status": "failed", "findings": [], "unclassified": [], "overall_level": None,
              "error": {"code": "COMPILE_FAILED", "message": "m"}}
    store = Store(tmp_path / "f.db")
    got = store.get(store.save(failed))
    assert got["status"] == "failed" and got["overall_level"] is None and got["error"]["code"] == "COMPILE_FAILED"


def test_unknown_scan_returns_none(tmp_path):
    assert Store(tmp_path / "f.db").get("00000000-0000-0000-0000-000000000000") is None


def test_schema_has_no_place_for_source(tmp_path):
    Store(tmp_path / "f.db")
    con = sqlite3.connect(tmp_path / "f.db")
    columns = [r[1].lower() for t in ("scans", "findings", "unclassified_findings")
               for r in con.execute(f"pragma table_info({t})")]
    assert not [c for c in columns if "source_text" in c or c in ("source", "text", "code", "content")]


def test_database_directory_is_created_private(tmp_path):
    Store(tmp_path / "sub" / "f.db")
    assert (tmp_path / "sub").stat().st_mode & 0o077 == 0
