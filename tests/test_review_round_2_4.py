"""Regression tests for the independent Phase 1-4 gate review (docs/reviews/phase-2-4-closure-gate.md)."""
import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from flare import sandbox
from flare.api import create_app
from flare.config import load_settings
from flare.engine import run_scan

FIX = Path(__file__).parent / "fixtures"


def _big_contract(n: int = 700) -> str:
    """Valid Solidity (solc compiles it) that needs more than 96 MB for Slither to analyse."""
    body = "\n".join(f"  function f{i}(uint x) external returns (uint) {{ m[x]=x+{i}; a.push(x); return m[x]*{i}; }}"
                     for i in range(n))
    return ("// SPDX-License-Identifier: MIT\npragma solidity ^0.8.0;\ncontract Big {\n"
            f"  uint[] a; mapping(uint=>uint) m;\n{body}\n  receive() external payable {{}} }}\n")


# I-1: resource exhaustion inside the analyzer must not be reported as the user's compile error.
@pytest.mark.slither
def test_i1_memory_exhaustion_is_not_reported_as_a_compile_error(tmp_path):
    if not sandbox.memory_limit_enforced():
        pytest.skip("memory limit not enforced on this host (status reports it)")
    src = tmp_path / "Big.sol"
    src.write_text(_big_contract())
    r = run_scan(src, timeout_s=60, memory_mb=96)
    assert r.status == "failed" and r.overall_level() is None
    assert r.error["code"] != "COMPILE_FAILED", r.error
    assert r.error["code"] == "ANALYZER_FAILED" and "resource limit" in r.error["message"]


ALL = ("environment_allow_list", "process_group_kill", "cpu_limit", "file_size_limit",
       "memory_limit", "network_isolation", "write_restriction")


def _flags(**off):
    return {k: k not in off for k in ALL}


# I-2: the CLI must disclose missing controls in permissive mode, as the API does.
@pytest.mark.slither
@pytest.mark.parametrize("fmt", ["text", "json"])
def test_i2_cli_permissive_mode_discloses_missing_required_controls(tmp_path, monkeypatch, capsys, fmt):
    from flare import cli
    # Only the reported flags are faked; the real platform is kept, because forcing sys.platform would change
    # how the real worker is launched (network isolation is required on Linux and macOS alike).
    monkeypatch.setattr(sandbox, "status", lambda: _flags(network_isolation=True))
    monkeypatch.setenv("FLARE_SANDBOX_MODE", "permissive")
    cli.main(["scan", str(FIX / "safe_vault.sol"), "--format", fmt])
    out = capsys.readouterr()
    assert "network_isolation" in out.err and "permissive" in out.err
    if fmt == "json":
        data = json.loads(out.out)
        assert data["sandbox"]["mode"] == "permissive" and "network_isolation" in data["sandbox"]["unavailable"]
        assert data["sandbox"]["controls"]["network_isolation"]["enforced"] is False


# I-3: what a stored result can contain from the source. Identifiers (contract and function names) are kept in
# findings' `where`; comments, string literals and statements are not. Docs must say exactly this.
@pytest.mark.slither
def test_i3_stored_result_keeps_identifiers_but_not_comments_literals_or_statements(tmp_path):
    db = tmp_path / "f.db"
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(db), "FLARE_SANDBOX_MODE": "permissive"})))
    src = ("pragma solidity ^0.8.0;\n"
           "// CommentCanary4411 secret note\n"
           "contract IdentCanary9921 {\n"
           "    string note = \"LiteralCanary5512\";\n"
           "    function donateIdentCanary() external payable { uint StatementCanary7 = 1; StatementCanary7; }\n"
           "}\n")
    body = client.post("/scan", json={"name": "c.sol", "source": src}).json()
    assert body["status"] == "complete", body.get("error")
    raw = b"".join(p.read_bytes() for p in tmp_path.glob("f.db*"))
    assert b"IdentCanary9921" in raw                       # identifiers ARE stored (finding location)
    for absent in (b"CommentCanary4411", b"LiteralCanary5512", b"StatementCanary7", b"secret note"):
        assert absent not in raw, absent


# M-1: every status flag comes from a host probe, none is hard-coded.
def test_m1_basic_controls_are_reported_from_probes():
    st = sandbox.status()
    assert st["environment_allow_list"] == sandbox.environment_allow_list_enforced()
    assert st["process_group_kill"] == sandbox.process_group_kill_enforced()
    assert st["cpu_limit"] == sandbox.cpu_limit_enforced()
    assert st["file_size_limit"] == sandbox.file_size_limit_enforced()
    import inspect
    src = inspect.getsource(sandbox.status)
    assert "True," not in src and 'os.name == "posix"' not in src


# M-2: on macOS a control is reported enforced only if the worker is actually wrapped (canary passed).
def test_m2_macos_flags_require_the_worker_wrapper_canary(monkeypatch):
    monkeypatch.setattr(sandbox.sys, "platform", "darwin")
    monkeypatch.setattr(sandbox, "network_isolation_available", lambda: True)
    monkeypatch.setattr(sandbox, "darwin_write_restriction_enforced", lambda: True)
    monkeypatch.setattr(sandbox, "_worker_sandbox_ok", lambda work: False)
    for name in ("environment_allow_list_enforced", "process_group_kill_enforced", "cpu_limit_enforced",
                 "file_size_limit_enforced", "memory_limit_enforced"):
        monkeypatch.setattr(sandbox, name, lambda: True)
    st = sandbox.status()
    assert st["network_isolation"] is False and st["write_restriction"] is False


# M-3: control characters in the file name are rejected before analysis, not a 500.
@pytest.mark.parametrize("name", ["a\u0000b.sol", "a\nb.sol", "a\tb.sol"])
def test_m3_control_characters_in_name_are_rejected_with_422(tmp_path, name):
    db = tmp_path / "f.db"
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(db)})))
    resp = client.post("/scan", json={"name": name, "source": "pragma solidity ^0.8.0; contract C {}"})
    assert resp.status_code == 422 and resp.json()["error"]["code"] == "INVALID_FILE_NAME"


# M-4: CLI exit codes do not collide.
@pytest.mark.parametrize("value", ["nan", "inf", "-1", "0"])
def test_m4_cli_rejects_non_finite_or_non_positive_timeout_as_usage_error(value, capsys):
    from flare import cli
    with pytest.raises(SystemExit) as e:
        cli.main(["scan", str(FIX / "safe_vault.sol"), "--timeout", value])
    assert e.value.code == 2


def test_m4_cli_config_error_exits_2_not_the_sandbox_code(monkeypatch, capsys):
    from flare import cli
    monkeypatch.setenv("FLARE_MAX_BYTES", "abc")
    assert cli.main(["scan", str(FIX / "safe_vault.sol")]) == 2
    assert "CONFIG_INVALID" in capsys.readouterr().err


def test_m4_cli_unexpected_error_exits_2_not_the_findings_code(monkeypatch, capsys):
    from flare import cli

    def boom(*a, **k):
        raise RuntimeError("SecretMsg8842")
    monkeypatch.setattr(cli, "run_scan", boom)
    monkeypatch.setenv("FLARE_SANDBOX_MODE", "permissive")
    assert cli.main(["scan", str(FIX / "safe_vault.sol")]) == 2
    err = capsys.readouterr().err
    assert "INTERNAL_ERROR" in err and "SecretMsg8842" not in err     # type only, never the message


# M-10: a database failure after analysis is a clean 500 envelope; nothing about the source leaks.
@pytest.mark.slither
def test_m10_database_failure_after_analysis_is_a_clean_error(tmp_path, monkeypatch):
    from flare import store as store_mod
    db = tmp_path / "f.db"
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(db), "FLARE_SANDBOX_MODE": "permissive"})),
                        raise_server_exceptions=False)

    def fail(self, result):
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(store_mod.Store, "save", fail)
    src = (FIX / "locked_ether.sol").read_text()
    resp = client.post("/scan", json={"name": "locked_ether.sol", "source": src})
    assert resp.status_code == 500 and resp.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "DonationBox" not in resp.text and "disk I/O" not in resp.text
