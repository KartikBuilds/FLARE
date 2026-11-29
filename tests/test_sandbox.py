"""Phase 3: isolation controls are shown by running hostile child processes, not by reading config."""

import os
import signal
import socket
import sys
import time
from pathlib import Path

import pytest

from flare import sandbox
from flare.sandbox import Limits, run_worker, worker_env

LIN = pytest.mark.skipif(sys.platform != "linux", reason="control is enforced on Linux only")
PY = sys.executable


def run(code: str, tmp_path: Path, timeout=20, **limits):
    return run_worker([PY, "-c", code], tmp_path, timeout, Limits(**limits))


def test_environment_is_an_allow_list(tmp_path, monkeypatch):
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "s3cr3t")
    monkeypatch.setenv("GITHUB_TOKEN", "tok")
    monkeypatch.setenv("FLARE_LOG_LEVEL", "DEBUG")
    r = run("import os;print(sorted(os.environ))", tmp_path)
    assert "AWS_SECRET_ACCESS_KEY" not in r.stdout and "GITHUB_TOKEN" not in r.stdout
    assert "AWS_SECRET_ACCESS_KEY" not in worker_env(tmp_path)


def test_home_and_tmp_point_into_the_private_directory(tmp_path):
    env = worker_env(tmp_path)
    assert env["HOME"] == str(tmp_path) and env["TMPDIR"] == str(tmp_path)


def _dead(pid: int) -> bool:
    """Dead means not running. A killed process whose parent never reaps it stays a zombie ('Z')."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] == "Z"
    except FileNotFoundError:
        return True


def test_timeout_kills_the_whole_process_group(tmp_path):
    pidfile = tmp_path / "pid"
    r = run_worker(["sh", "-c", f"sleep 300 & echo $! > {pidfile}; wait"], tmp_path, 1.5, Limits())
    assert r.timed_out
    pid = int(pidfile.read_text())
    time.sleep(0.3)
    assert _dead(pid)


def test_stray_child_is_reaped_after_normal_exit(tmp_path):
    pidfile = tmp_path / "pid"
    r = run_worker(["sh", "-c", f"sleep 300 & echo $! > {pidfile}"], tmp_path, 10, Limits())
    assert not r.timed_out
    time.sleep(0.3)
    assert _dead(int(pidfile.read_text()))


def test_cpu_limit_stops_a_busy_loop(tmp_path):
    start = time.monotonic()
    r = run("while True: pass", tmp_path, timeout=30, cpu_s=1)
    assert r.returncode != 0 and not r.timed_out
    assert time.monotonic() - start < 10


@LIN
def test_memory_limit_stops_large_allocation(tmp_path):
    r = run("x = bytearray(1024*1024*1024); print('allocated')", tmp_path, memory_mb=300)
    assert "allocated" not in r.stdout and r.returncode != 0


def test_file_size_limit_stops_large_writes(tmp_path):
    r = run("open('big','wb').write(b'x'*(10*1024*1024)); print('written')", tmp_path, fsize_mb=1)
    assert "written" not in r.stdout and r.returncode != 0


def test_network_is_unreachable_from_the_worker(tmp_path):
    """Runs on Linux (network namespace) and macOS (sandbox-exec); skips only where the probe says not enforced."""
    if not sandbox.network_isolation_available():
        pytest.skip("network isolation not available on this host; status reports it as not enforced")
    server = socket.socket(); server.bind(("127.0.0.1", 0)); server.listen(1)
    port = server.getsockname()[1]
    code = (f"import socket;s=socket.socket();s.settimeout(3)\n"
            f"try:\n s.connect(('127.0.0.1',{port}));print('connected')\nexcept OSError:\n print('blocked')")
    try:
        assert run(code, tmp_path).stdout.strip() == "blocked"
        # control: without isolation the same connection succeeds, so the test can fail
        plain = run_worker([PY, "-c", code], tmp_path, 10, Limits(), isolate_network=False)
        assert plain.stdout.strip() == "connected"
    finally:
        server.close()


def test_status_reports_what_is_enforced():
    status = sandbox.status()
    assert set(status) == {"environment_allow_list", "process_group_kill", "cpu_limit", "file_size_limit",
                           "memory_limit", "network_isolation", "write_restriction"}
    assert status["environment_allow_list"] is True and status["process_group_kill"] is True
    assert status["network_isolation"] == sandbox.network_isolation_available()


def test_profile_denies_network_and_writes_outside_work_dir(tmp_path):
    from flare.sandbox import _darwin_profile
    profile = _darwin_profile(tmp_path)
    assert "(deny network*)" in profile and "(deny file-write*)" in profile
    assert f'(subpath "{os.path.realpath(tmp_path)}")' in profile


@pytest.mark.skipif(sys.platform != "darwin", reason="sandbox-exec exists only on macOS")
def test_macos_profile_blocks_writes_outside_work_directory(tmp_path):
    assert sandbox.darwin_write_restriction_enforced(), "probe must confirm the write restriction on macOS"


@pytest.mark.skipif(sys.platform != "darwin", reason="sandbox-exec exists only on macOS")
def test_macos_worker_cannot_write_outside_its_work_directory_but_can_inside(tmp_path):
    """Behavioural, through run_worker (not the probe): the real worker path applies the profile."""
    if not sandbox.darwin_write_restriction_enforced():
        pytest.skip("write restriction not enforced on this host; status reports it")
    outside = Path(os.path.realpath(sandbox.tempfile.gettempdir())) / f"flare-outside-{os.getpid()}-{time.time_ns()}"
    code = (f"import os\n"
            f"open('inside.txt','w').write('x'); print('inside-ok')\n"
            f"try:\n open({str(outside)!r},'w').write('x'); print('outside-written')\n"
            f"except OSError:\n print('outside-blocked')")
    try:
        out = run(code, tmp_path).stdout
        assert "inside-ok" in out and "outside-blocked" in out and not outside.exists()
        # control: outside the sandbox the same path IS writable, so the test can fail
        import subprocess
        subprocess.run([PY, "-c", f"open({str(outside)!r},'w').write('x')"], check=True, cwd=tmp_path)
        assert outside.exists()
    finally:
        outside.unlink(missing_ok=True)


def test_status_flags_match_their_probes():
    st = sandbox.status()
    assert st["memory_limit"] == sandbox.memory_limit_enforced()
    assert st["network_isolation"] == sandbox.network_isolation_available()
    assert st["write_restriction"] == sandbox.darwin_write_restriction_enforced()


def test_explain_reports_the_reason_for_each_probe():
    """The skip in CI must not need guessing: explain() records the raw evidence behind the status flags."""
    info = sandbox.explain()
    assert info["platform"] == sys.platform
    assert set(info["status"]) == set(sandbox.status())
    if sys.platform == "linux":
        probe = info["linux"]["unshare_rn_true"]
        assert set(probe) >= {"returncode", "stderr"}
        assert "max_user_namespaces" in info["linux"]
        assert "apparmor_restrict_unprivileged_userns" in info["linux"]
        assert (probe["returncode"] == 0) == (sandbox.network_isolation_available() or probe["returncode"] == 0)
    if sys.platform == "darwin":
        assert "sandbox_exec" in info["darwin"] and "sw_vers" in info["darwin"]


def test_isolate_network_false_leaves_the_command_unwrapped_on_every_platform(tmp_path, monkeypatch):
    """The flag must mean the same on Linux and macOS (it was ignored on macOS). Command selection only:
    the effect of the wrapper is shown by the behavioural tests above and by the macOS CI job."""
    monkeypatch.setattr(sandbox.sys, "platform", "darwin")
    monkeypatch.setattr(sandbox, "_worker_sandbox_ok", lambda work: True)
    monkeypatch.setattr(sandbox.shutil, "which", lambda name: "/usr/bin/sandbox-exec")
    cmd = ["python", "-c", "pass"]
    assert sandbox.restricted_command(cmd, tmp_path, isolate_network=False) == cmd
    wrapped = sandbox.restricted_command(cmd, tmp_path, isolate_network=True)
    assert wrapped[0] == "/usr/bin/sandbox-exec" and wrapped[-3:] == cmd
