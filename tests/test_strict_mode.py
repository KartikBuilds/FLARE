"""Strict sandbox mode: fail closed when a required control is missing; optional gaps are warned about."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from flare import sandbox
from flare.api import create_app
from flare.config import ConfigError, load_settings
from flare.errors import FlareError

FIX = Path(__file__).parent / "fixtures"
ALL = {"environment_allow_list", "process_group_kill", "cpu_limit", "file_size_limit",
       "memory_limit", "network_isolation", "write_restriction"}


def flags(**off):
    return {k: k not in off for k in ALL}


# ---- policy truth table: pure function, flags and platform injected ----

def test_linux_requires_network_and_memory_but_not_write_restriction():
    p = sandbox.policy("strict", flags(write_restriction=True), "linux")
    assert sorted(p["required"]) == sorted(ALL - {"write_restriction"})
    assert p["missing_required"] == [] and p["scan_permitted"] is True
    assert p["warnings"] == []          # write_restriction does not apply on Linux: not a warning either


def test_macos_requires_network_and_write_restriction_but_memory_is_optional():
    p = sandbox.policy("strict", flags(memory_limit=True), "darwin")
    assert "memory_limit" not in p["required"] and "write_restriction" in p["required"]
    assert p["scan_permitted"] is True
    assert any("memory_limit" in w for w in p["warnings"])


@pytest.mark.parametrize("platform,missing", [("linux", "network_isolation"), ("linux", "memory_limit"),
                                              ("darwin", "network_isolation"), ("darwin", "write_restriction"),
                                              ("linux", "cpu_limit")])
def test_strict_refuses_when_a_required_control_is_missing(platform, missing):
    p = sandbox.policy("strict", flags(**{missing: True}), platform)
    assert p["scan_permitted"] is False and missing in p["missing_required"]


def test_unsupported_platform_is_refused_in_strict_mode():
    p = sandbox.policy("strict", {k: False for k in ALL}, "win32")
    assert p["scan_permitted"] is False and p["missing_required"]


def test_permissive_permits_but_discloses_every_missing_required_control():
    p = sandbox.policy("permissive", flags(network_isolation=True), "linux")
    assert p["scan_permitted"] is True and p["mode"] == "permissive"
    assert any("network_isolation" in w and "required" in w for w in p["warnings"])


def test_enforce_raises_a_clear_error_naming_the_missing_controls():
    with pytest.raises(FlareError) as e:
        sandbox.enforce("strict", flags(network_isolation=True), "linux")
    assert e.value.code == "SANDBOX_UNAVAILABLE" and "network_isolation" in e.value.message
    assert sandbox.enforce("permissive", flags(network_isolation=True), "linux")["scan_permitted"] is True


def test_a_control_is_never_reported_enforced_when_its_flag_is_false():
    d = sandbox.describe("strict", flags(network_isolation=True), "linux")
    assert d["controls"]["network_isolation"]["enforced"] is False
    assert d["controls"]["network_isolation"]["required"] is True
    assert "network_isolation" in d["unavailable"] and d["scan_permitted"] is False


# ---- configuration ----

def test_sandbox_mode_defaults_to_strict_and_rejects_unknown_values():
    assert load_settings({}).sandbox_mode == "strict"
    assert load_settings({"FLARE_SANDBOX_MODE": "permissive"}).sandbox_mode == "permissive"
    with pytest.raises(ConfigError, match="FLARE_SANDBOX_MODE"):
        load_settings({"FLARE_SANDBOX_MODE": "off"})


# ---- real host: the API behaves according to what THIS host actually enforces ----

def _client(tmp_path, mode):
    db = tmp_path / "f.db"
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(db), "FLARE_SANDBOX_MODE": mode}))), db


def _rows(db):
    import sqlite3
    if not db.exists():
        return 0
    con = sqlite3.connect(db)
    try:
        return con.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
    finally:
        con.close()


@pytest.mark.slither
def test_strict_scan_follows_this_hosts_real_controls(tmp_path):
    client, db = _client(tmp_path, "strict")
    missing = sandbox.policy("strict")["missing_required"]
    src = (FIX / "safe_vault.sol").read_text()
    resp = client.post("/scan", json={"name": "safe_vault.sol", "source": src})
    if missing:
        assert resp.status_code == 503, resp.text
        err = resp.json()["error"]
        assert err["code"] == "SANDBOX_UNAVAILABLE" and all(m in err["message"] for m in missing)
        assert src not in resp.text and _rows(db) == 0          # refused: nothing analysed, nothing stored
    else:
        assert resp.status_code == 200 and resp.json()["status"] == "complete"
        assert resp.json()["sandbox"]["scan_permitted"] is True


@pytest.mark.slither
def test_permissive_mode_scans_and_discloses_mode_and_gaps(tmp_path):
    client, _ = _client(tmp_path, "permissive")
    body = client.post("/scan", json={"name": "safe_vault.sol", "source": (FIX / "safe_vault.sol").read_text()}).json()
    assert body["status"] == "complete" and body["sandbox"]["mode"] == "permissive"
    assert body["sandbox"]["unavailable"] == sandbox.describe("permissive")["unavailable"]


def test_health_reports_scan_permission_for_the_configured_mode(tmp_path):
    client, _ = _client(tmp_path, "strict")
    s = client.get("/health").json()["sandbox"]
    assert s["mode"] == "strict" and s["scan_permitted"] == (not sandbox.policy("strict")["missing_required"])


def test_cli_refuses_with_exit_3_when_strict_and_a_required_control_is_missing(tmp_path, monkeypatch, capsys):
    from flare import cli
    monkeypatch.setattr(sandbox, "status", lambda: flags(network_isolation=True))
    monkeypatch.setattr(sandbox.sys, "platform", "linux")
    monkeypatch.setenv("FLARE_SANDBOX_MODE", "strict")
    src = tmp_path / "C.sol"
    src.write_text("pragma solidity ^0.8.0; contract C {}")
    assert cli.main(["scan", str(src)]) == 3
    out = capsys.readouterr()
    assert "SANDBOX_UNAVAILABLE" in out.err and "network_isolation" in out.err
