"""Phase 3: failure modes, cleanup, privacy canary and concurrency, against the real analyzer."""

import json
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from flare import engine
from flare.engine import run_scan
from flare.errors import FlareError
from flare.limits import ScanLimiter

FIX = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.slither


@pytest.fixture
def private_tmp(tmp_path, monkeypatch):
    """Point temp files at an empty directory so leftovers are visible."""
    d = tmp_path / "t"; d.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(d))
    return d


def assert_not_a_success(r, code):
    assert r.status in ("failed", "incomplete") and r.error["code"] == code
    assert r.findings == [] and r.overall_level() is None


# ---- failure modes: clear failure, never a normal-looking result -------------------------

@pytest.mark.parametrize("script,timeout,code", [
    ("import os,signal;os.kill(os.getpid(),signal.SIGKILL)", 20, "ANALYZER_FAILED"),
    ("print('not json at all')", 20, "ANALYZER_FAILED"),
    ("import sys;sys.exit(3)", 20, "ANALYZER_FAILED"),
    ("import time;time.sleep(60)", 1, "TIMEOUT"),
])
def test_worker_failures_are_labelled(monkeypatch, private_tmp, script, timeout, code):
    monkeypatch.setattr(engine, "worker_command", lambda target, solc: [sys.executable, "-c", script])
    assert_not_a_success(run_scan(FIX / "locked_ether.sol", timeout_s=timeout), code)
    assert list(private_tmp.iterdir()) == []


def test_memory_exhaustion_is_a_failure_not_a_result(private_tmp):
    """16 MB is below the address space the interpreter needs on every supported Python (measured: 3.11 and
    3.13 both fail to start at 32 MB), so the worker cannot run and the scan must be a labelled failure.
    A smaller limit does not prove much on its own; a larger one (64 MB) lets Python 3.11 finish a
    scan, so it must not be used as the 'too small' case. The probe skips this test on hosts that do not
    enforce the limit."""
    from flare import sandbox
    if not sandbox.memory_limit_enforced():
        pytest.skip("memory limit not enforced on this host (see sandbox.status()['memory_limit'])")
    assert_not_a_success(run_scan(FIX / "locked_ether.sol", memory_mb=16), "ANALYZER_FAILED")


# ---- cleanup on every path ---------------------------------------------------------------

def test_temp_files_removed_after_success(private_tmp):
    assert run_scan(FIX / "locked_ether.sol").status == "complete"
    assert list(private_tmp.iterdir()) == []


def test_temp_files_removed_after_compile_failure(private_tmp):
    assert run_scan(FIX / "does_not_compile.sol").error["code"] == "COMPILE_FAILED"
    assert list(private_tmp.iterdir()) == []


def test_temp_files_removed_when_the_engine_itself_raises(monkeypatch, private_tmp):
    def boom(*a, **k):
        raise RuntimeError("unexpected")
    monkeypatch.setattr(engine, "run_worker", boom)
    with pytest.raises(RuntimeError):
        run_scan(FIX / "locked_ether.sol")
    assert list(private_tmp.iterdir()) == []


# ---- privacy canary ----------------------------------------------------------------------

CANARY = "CANARY_8c1f4e27d9a3"
GOOD = f'''// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;
// note: {CANARY}
contract Donations {{
    string public tag = "{CANARY}";
    receive() external payable {{}}
}}
'''
BAD = GOOD.replace("receive() external payable {}", "receive() external payable { uint x = \"%s\"; }" % CANARY)


def test_source_text_absent_from_results_logs_and_stderr(tmp_path, caplog, capfd):
    import logging
    caplog.set_level(logging.DEBUG)
    results = []
    for name, text in (("good.sol", GOOD), ("bad.sol", BAD)):
        p = tmp_path / name; p.write_text(text)
        results.append(run_scan(p))
    assert results[0].status == "complete" and results[1].error["code"] == "COMPILE_FAILED"
    blob = json.dumps([r.to_dict() for r in results]) + caplog.text + "".join(capfd.readouterr())
    assert CANARY not in blob


def test_source_text_absent_from_timeout_result(tmp_path):
    p = tmp_path / "t.sol"; p.write_text(GOOD)
    r = run_scan(p, timeout_s=0.01)
    assert r.status == "incomplete" and CANARY not in json.dumps(r.to_dict())


# ---- concurrency -------------------------------------------------------------------------

def test_concurrent_scans_do_not_mix_results(private_tmp):
    files = [FIX / "locked_ether.sol", FIX / "safe_vault.sol",
             ROOT / "benchmark/contracts/withdrawal-failures/wf_v1_lottery.sol",
             ROOT / "benchmark/contracts/transfer-logic/tl_v1_escrow.sol"]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run_scan, files))
    assert [r.source_name for r in results] == [f.name for f in files]
    assert all(r.status == "complete" for r in results)
    cats = [sorted({f.category for f in r.findings}) for r in results]
    assert cats[0] == ["Missing Recovery"] and cats[1] == []
    assert "Withdrawal Failures" in cats[2] and "Transfer Logic" in cats[3]
    assert list(private_tmp.iterdir()) == []


def test_limiter_rejects_beyond_capacity_and_recovers():
    limiter = ScanLimiter(2)
    with limiter.slot():
        with limiter.slot():
            with pytest.raises(FlareError) as exc:
                with limiter.slot():
                    pass
            assert exc.value.code == "BUSY"
    with limiter.slot():
        pass


def test_limiter_releases_when_the_scan_raises():
    limiter = ScanLimiter(1)
    with pytest.raises(ValueError):
        with limiter.slot():
            raise ValueError
    with limiter.slot():
        pass
