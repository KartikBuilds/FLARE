"""Phase 4 end-to-end workflow against a live local server, real compiler and real Slither.

Usage: python -m scripts.phase4_smoke [--db PATH]
Starts `uvicorn --factory flare.api:create_app` on 127.0.0.1 (random port), exercises the API, checks
each claim against what the server and the database actually contain, and prints one JSON summary line.
Exit code 0 only if every check passed. Nothing is mocked; a missing compiler makes the scan check fail.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _call(base: str, method: str, path: str, body: dict | None = None) -> tuple[int, str]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data, {"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def _rows(db: Path) -> int:
    con = sqlite3.connect(db)
    try:
        return con.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
    finally:
        con.close()


def run(db: Path) -> dict:
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail[:300]})

    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    env = {**os.environ, "FLARE_DB_PATH": str(db), "FLARE_ALLOW_COMPILER_DOWNLOAD": "0"}
    log = tempfile.NamedTemporaryFile(prefix="flare-smoke-server-", suffix=".log", delete=False)
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "--factory", "flare.api:create_app",
                               "--host", "127.0.0.1", "--port", str(port)],
                              cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        deadline, code, body = time.time() + 40, 0, ""
        while time.time() < deadline:
            try:
                code, body = _call(base, "GET", "/health")
                if code == 200:
                    break
            except OSError:
                time.sleep(0.3)
        check("health", code == 200, f"{code} {body}")

        src = (FIX / "locked_ether.sol").read_text()
        code, body = _call(base, "POST", "/scan", {"name": "locked_ether.sol", "source": src})
        res = json.loads(body) if body.startswith("{") else {}
        rules = {f.get("rule_id") for f in res.get("findings", [])}
        check("scan_known_positive", code == 200 and res.get("status") == "complete"
              and res.get("overall_level") == "High" and "FL-MR-001" in rules,
              f"http={code} status={res.get('status')} level={res.get('overall_level')} rules={sorted(r for r in rules if r)}"
              f" error={res.get('error')}")

        sid = res.get("scan_id", "")
        c2, b2 = _call(base, "GET", f"/results/{sid}")
        check("stored_result_matches_response", c2 == 200 and body and json.loads(b2) == res, f"http={c2}")

        c3, md = _call(base, "GET", f"/results/{sid}/report?format=md")
        check("report_markdown", c3 == 200 and "FL-MR-001" in md and "not an audit" in md.lower()
              and "function donate" not in md, f"http={c3}")

        clean = (FIX / "safe_vault.sol").read_text()
        c4, b4 = _call(base, "POST", "/scan", {"name": "safe_vault.sol", "source": clean})
        r4 = json.loads(b4) if b4.startswith("{") else {}
        check("scan_clean_not_reported_safe", c4 == 200 and r4.get("status") == "complete"
              and r4.get("overall_level") == "None found" and "not an audit" in r4.get("disclaimer", "").lower(),
              f"http={c4} status={r4.get('status')} level={r4.get('overall_level')} error={r4.get('error')}")

        raw = b"".join(p.read_bytes() for p in db.parent.glob(db.name + "*"))
        marker = [ln.strip() for ln in (src + "\n" + clean).splitlines() if len(ln.strip()) >= 12]
        check("source_not_stored", bool(marker) and all(m.encode() not in raw for m in marker)
              and sid.encode() in raw, f"checked {len(raw)} bytes of {db.name}*")

        before = _rows(db)
        c5, b5 = _call(base, "POST", "/scan", {"name": "x.sol", "source": "contract X {}"})
        check("malformed_input_rejected_not_stored", c5 == 422 and json.loads(b5)["error"]["code"] == "NO_PRAGMA"
              and _rows(db) == before, f"http={c5}")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()
        Path(log.name).unlink(missing_ok=True)

    st = subprocess.run([sys.executable, "-m", "flare.sandbox"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    try:
        sandbox = json.loads(st.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        sandbox = {}
    check("sandbox_status_recorded", bool(sandbox), st.stdout.strip()[:200])
    return {"passed": all(c["ok"] for c in checks), "platform": sys.platform, "python": sys.version.split()[0],
            "sandbox": sandbox, "checks": checks}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=None)
    args = ap.parse_args()
    tmp = None
    if args.db is None:
        tmp = tempfile.TemporaryDirectory(prefix="flare-smoke-")
        args.db = Path(tmp.name) / "smoke.db"
    summary = run(args.db)
    print(json.dumps(summary, sort_keys=False))
    if tmp:
        tmp.cleanup()
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
