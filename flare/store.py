"""SQLite persistence for scan metadata and findings. Solidity source is never stored.

The schema has no column that could hold source text. Findings keep only FLARE's own fixed
wording, rule references, line numbers and contract/function names.
"""

import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE scans (
    scan_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, status TEXT NOT NULL,
    source_name TEXT, source_sha256 TEXT, size_bytes INTEGER, line_count INTEGER, compiler TEXT,
    error_code TEXT, error_message TEXT, overall_level TEXT, flare_version TEXT, disclaimer TEXT,
    analyzers_json TEXT NOT NULL, not_checked_json TEXT NOT NULL
);
CREATE TABLE findings (
    scan_id TEXT NOT NULL REFERENCES scans(scan_id) ON DELETE CASCADE, position INTEGER NOT NULL,
    detector TEXT, analyzer TEXT, category TEXT, severity TEXT, confidence TEXT,
    line_start INTEGER, line_end INTEGER, description TEXT, rule_id TEXT, rule_version TEXT,
    secondary_category TEXT, recommendation TEXT, evidence_json TEXT, where_json TEXT, classification TEXT,
    PRIMARY KEY (scan_id, position)
);
CREATE TABLE unclassified_findings (
    scan_id TEXT NOT NULL REFERENCES scans(scan_id) ON DELETE CASCADE, position INTEGER NOT NULL,
    detector TEXT, analyzer TEXT, tool_impact TEXT, confidence TEXT,
    line_start INTEGER, line_end INTEGER, title TEXT,
    PRIMARY KEY (scan_id, position)
);
"""

_FINDING = ("detector", "analyzer", "category", "severity", "confidence", "line_start", "line_end",
            "description", "rule_id", "rule_version", "secondary_category", "recommendation",
            "classification")
_UNCLASSIFIED = ("detector", "analyzer", "tool_impact", "confidence", "line_start", "line_end", "title")
_SCAN = ("status", "source_name", "source_sha256", "size_bytes", "line_count", "compiler", "overall_level",
         "flare_version", "disclaimer")


class Store:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        parent = self.path.parent
        if not parent.exists():
            parent.mkdir(parents=True)
            parent.chmod(0o700)
        with closing(self._connect()) as con:
            if con.execute("PRAGMA user_version").fetchone()[0] == 0:
                with con:
                    con.executescript(_SCHEMA)
                    con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        os.chmod(self.path, 0o600)

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path, timeout=10)
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def save(self, result: dict) -> str:
        scan_id = str(uuid.uuid4())
        error = result.get("error") or {}
        with closing(self._connect()) as con, con:
            con.execute(
                "INSERT INTO scans (scan_id, created_at, error_code, error_message, analyzers_json, not_checked_json, "
                + ", ".join(_SCAN) + ") VALUES (?,?,?,?,?,?," + ",".join("?" * len(_SCAN)) + ")",
                (scan_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), error.get("code"),
                 error.get("message"), json.dumps(result["analyzers"]), json.dumps(result["not_checked"]),
                 *[result.get(k) for k in _SCAN]))
            for i, f in enumerate(result["findings"]):
                con.execute(
                    f"INSERT INTO findings (scan_id, position, evidence_json, where_json, {', '.join(_FINDING)}) "
                    f"VALUES (?,?,?,?,{','.join('?' * len(_FINDING))})",
                    (scan_id, i, json.dumps(f["evidence"]), json.dumps(f["where"]), *[f.get(k) for k in _FINDING]))
            for i, u in enumerate(result["unclassified"]):
                con.execute(
                    f"INSERT INTO unclassified_findings (scan_id, position, {', '.join(_UNCLASSIFIED)}) "
                    f"VALUES (?,?,{','.join('?' * len(_UNCLASSIFIED))})",
                    (scan_id, i, *[u.get(k) for k in _UNCLASSIFIED]))
        return scan_id

    def get(self, scan_id: str) -> dict | None:
        with closing(self._connect()) as con:
            con.row_factory = sqlite3.Row
            row = con.execute("SELECT * FROM scans WHERE scan_id = ?", (scan_id,)).fetchone()
            if row is None:
                return None
            findings = []
            for r in con.execute("SELECT * FROM findings WHERE scan_id = ? ORDER BY position", (scan_id,)):
                f = {k: r[k] for k in _FINDING}
                f["evidence"] = json.loads(r["evidence_json"])
                f["where"] = json.loads(r["where_json"])
                findings.append(f)
            unclassified = [{k: r[k] for k in _UNCLASSIFIED} for r in con.execute(
                "SELECT * FROM unclassified_findings WHERE scan_id = ? ORDER BY position", (scan_id,))]
        result = {k: row[k] for k in _SCAN}
        result.update(
            scan_id=scan_id, created_at=row["created_at"], findings=findings, unclassified=unclassified,
            analyzers=json.loads(row["analyzers_json"]), not_checked=json.loads(row["not_checked_json"]),
            error=({"code": row["error_code"], "message": row["error_message"]} if row["error_code"] else None))
        return result
