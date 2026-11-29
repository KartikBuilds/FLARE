"""Restricted execution of the analyzer worker (README Phase 3).

Each control is applied only if the platform can enforce it, and `status()` reports which ones
are active so nothing is claimed that is not in force:

* environment allow-list: no inherited secrets; HOME and TMPDIR point into the private work directory
* own session and process group: on timeout the whole group is killed, and strays are reaped after exit
* CPU-time and file-size limits (POSIX rlimits); address-space limit on Linux
* no network: the worker runs in a new, empty network namespace (Linux with unprivileged user namespaces)
"""

import os
import resource
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_ENV_ALLOW = ("PATH", "LANG", "LC_ALL", "LC_CTYPE")


@dataclass(frozen=True)
class Limits:
    cpu_s: int | None = None
    memory_mb: int | None = None
    fsize_mb: int | None = None


@dataclass(frozen=True)
class WorkerRun:
    stdout: str
    returncode: int | None
    timed_out: bool


def worker_env(work: Path) -> dict[str, str]:
    env = {k: os.environ[k] for k in _ENV_ALLOW if k in os.environ}
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p)   # lets the worker import flare
    env["HOME"] = env["TMPDIR"] = str(work)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


@lru_cache(maxsize=1)
def network_isolation_available() -> bool:
    if sys.platform != "linux" or not shutil.which("unshare"):
        return False
    try:
        return subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def status() -> dict[str, bool]:
    return {
        "environment_allow_list": True,
        "process_group_kill": os.name == "posix",
        "cpu_limit": os.name == "posix",
        "file_size_limit": os.name == "posix",
        "memory_limit": sys.platform == "linux",
        "network_isolation": network_isolation_available(),
    }


def _apply_limits(limits: Limits):
    def preexec() -> None:
        if limits.cpu_s:
            resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_s, limits.cpu_s + 1))
        if limits.fsize_mb:
            size = limits.fsize_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_FSIZE, (size, size))
        if limits.memory_mb and sys.platform == "linux":
            size = limits.memory_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (size, size))
    return preexec


def _kill_group(pgid: int) -> None:
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_worker(cmd: list[str], work: Path, timeout_s: float, limits: Limits,
               isolate_network: bool = True) -> WorkerRun:
    """Run `cmd` restricted. Never raises for timeouts; the caller decides what a timeout means."""
    if isolate_network and network_isolation_available():
        cmd = ["unshare", "-rn", *cmd]
    out_path = Path(work) / ".worker-stdout"
    with open(out_path, "wb") as sink:      # a file, not a pipe: a stray child cannot hold the result hostage
        proc = subprocess.Popen(cmd, cwd=work, env=worker_env(Path(work)), stdout=sink,
                                stderr=subprocess.DEVNULL, start_new_session=True,
                                preexec_fn=_apply_limits(limits))
        timed_out = False
        try:
            proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_group(proc.pid)
            proc.wait()
        finally:
            _kill_group(proc.pid)          # reap anything the worker left behind
    return WorkerRun(out_path.read_text(errors="replace"), proc.returncode, timed_out)
