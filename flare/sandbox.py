"""Restricted execution of the analyzer worker (README Phase 3).

Each control is applied only if the platform can enforce it, and `status()` reports which ones
are active so nothing is claimed that is not in force:

* environment allow-list: no inherited secrets; HOME and TMPDIR point into the private work directory
* own session and process group: on timeout the whole group is killed, and strays are reaped after exit
* CPU-time and file-size limits (POSIX rlimits); address-space limit on Linux
* no network: Linux runs the worker in a new, empty network namespace (unprivileged user namespaces);
  macOS runs it under sandbox-exec with network and writes outside the private directory denied

Each control reported by `status()` is confirmed by a probe on the current host, not assumed from the
platform name. A control whose probe fails is reported as not enforced and is never claimed.
"""

import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from contextlib import contextmanager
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


def _darwin_profile(work: Path) -> str:
    """sandbox-exec profile: no network, and file writes only inside the private work directory."""
    root = os.path.realpath(work)
    return (
        "(version 1)\n(allow default)\n"
        "(deny network*)\n"
        "(deny file-write*)\n"
        f'(allow file-write* (subpath "{root}"))\n'
        '(allow file-write* (literal "/dev/null") (literal "/dev/tty") (literal "/dev/dtracehelper"))\n'
    )


def _darwin_wrap(cmd: list[str], work: Path) -> list[str] | None:
    exe = shutil.which("sandbox-exec")
    if not exe:
        return None
    return [exe, "-p", _darwin_profile(work), *cmd]


@contextmanager
def _probe_dir():
    """A scratch directory for one probe run, removed afterwards on every path."""
    d = tempfile.mkdtemp(prefix="flare-probe-")
    try:
        yield Path(d)
    finally:
        shutil.rmtree(d, ignore_errors=True)


@lru_cache(maxsize=1)
def network_isolation_available() -> bool:
    """True only if a probe run on this host shows the worker has no usable network.

    Linux: inside the namespace the only interface is `lo` and it is down. macOS: a socket connect
    from the sandbox fails with a permission error (the sandbox denies it), while the same connect
    outside the sandbox fails only with 'connection refused'.
    """
    with _probe_dir() as work:
        return _network_probe(work)


def _network_probe(work: Path) -> bool:
    if sys.platform == "linux":
        if not shutil.which("unshare"):
            return False
        probe = ("import socket\n"
                 "names = sorted(n for _, n in socket.if_nameindex())\n"
                 "print('IFACES', ','.join(names))\n")
        try:
            out = subprocess.run(["unshare", "-rn", sys.executable, "-c", probe], capture_output=True,
                                 text=True, timeout=20, cwd=work).stdout
        except (OSError, subprocess.TimeoutExpired):
            return False
        m = re.search(r"IFACES(?: (\S*))?", out)
        if not m:
            return False
        names = (m.group(1) or "").split(",") if m.group(1) else []
        # Only loopback may exist in the namespace: there is no route to any other host.
        return set(names) <= {"lo"}
    if sys.platform == "darwin":
        probe = ("import socket\n"
                 "s = socket.socket(); s.settimeout(3)\n"
                 "try:\n s.connect(('127.0.0.1', 9)); print('CONNECTED')\n"
                 "except PermissionError:\n print('DENIED')\n"
                 "except OSError:\n print('OTHER')\n")
        sandboxed = _darwin_wrap([sys.executable, "-c", probe], work)
        open_ = [sys.executable, "-c", probe]
        if sandboxed is None:
            return False
        try:
            inside = subprocess.run(sandboxed, capture_output=True, text=True, timeout=20, cwd=work).stdout.strip()
            outside = subprocess.run(open_, capture_output=True, text=True, timeout=20, cwd=work).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return False
        return inside == "DENIED" and outside in ("OTHER", "CONNECTED")
    return False


@lru_cache(maxsize=1)
def memory_limit_enforced() -> bool:
    """True only if a 64 MB address-space limit stops a 300 MB allocation on this host."""
    if sys.platform != "linux":
        return False
    with _probe_dir() as work:
        r = run_worker([sys.executable, "-c", "x = bytearray(300 * 1024 * 1024); print('ALLOCATED')"],
                       work, 20, Limits(memory_mb=64), isolate_network=False)
    return "ALLOCATED" not in r.stdout and r.returncode != 0


@lru_cache(maxsize=1)
def darwin_write_restriction_enforced() -> bool:
    """macOS: a sandboxed process can write inside its work directory but not outside it."""
    if sys.platform != "darwin":
        return False
    with _probe_dir() as work:
        return _write_probe(work)


def _write_probe(work: Path) -> bool:
    outside = Path(tempfile.gettempdir()) / f"flare-outside-{os.getpid()}"
    code = (f"open({str(outside)!r}, 'w').write('x'); print('WROTE-OUTSIDE')")
    cmd = _darwin_wrap([sys.executable, "-c", code], work)
    if cmd is None:
        return False
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, cwd=work)
    outside.unlink(missing_ok=True)
    return "WROTE-OUTSIDE" not in r.stdout and r.returncode != 0


def _probe_run(code: str, timeout: float, **limits) -> "WorkerRun | None":
    try:
        with _probe_dir() as work:
            return run_worker([sys.executable, "-c", code], work, timeout, Limits(**limits), isolate_network=False)
    except Exception:          # a probe that cannot run proves nothing: the control is not reported
        return None


@lru_cache(maxsize=1)
def environment_allow_list_enforced() -> bool:
    """A variable set in this process is not visible to the worker."""
    key = "FLARE_PROBE_SECRET_ENV"
    old = os.environ.get(key)
    os.environ[key] = "present"
    try:
        r = _probe_run(f"import os; print('SEEN' if os.environ.get({key!r}) else 'ABSENT')", 20)
    finally:
        if old is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = old
    return r is not None and r.stdout.strip() == "ABSENT"


@lru_cache(maxsize=1)
def cpu_limit_enforced() -> bool:
    """A busy loop with a 1 s CPU limit is stopped by the kernel, not by the wall-clock timeout."""
    r = _probe_run("while True: pass", 15, cpu_s=1)
    return r is not None and r.returncode not in (0, None) and not r.timed_out


@lru_cache(maxsize=1)
def file_size_limit_enforced() -> bool:
    """Writing 2 MB with a 1 MB file-size limit fails."""
    r = _probe_run("open('big','wb').write(b'x'*(2*1024*1024)); print('WRITTEN')", 20, fsize_mb=1)
    return r is not None and "WRITTEN" not in r.stdout and r.returncode != 0


def _pid_dead(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    try:                                           # a zombie is dead; nobody may have reaped it yet
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] == "Z"
    except OSError:
        out = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
        return out == "" or out.startswith("Z")


@lru_cache(maxsize=1)
def process_group_kill_enforced() -> bool:
    """On timeout, a child the worker spawned is killed together with the worker."""
    try:
        with _probe_dir() as work:
            code = ("import subprocess, sys, time\n"
                    "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                    "open('child.pid', 'w').write(str(p.pid)); print('STARTED', flush=True); time.sleep(60)")
            r = run_worker([sys.executable, "-c", code], work, 3, Limits(), isolate_network=False)
            pid_file = Path(work) / "child.pid"
            if not r.timed_out or not pid_file.exists():
                return False
            pid = int(pid_file.read_text())
            for _ in range(20):
                if _pid_dead(pid):
                    return True
                import time
                time.sleep(0.1)
            return False
    except Exception:
        return False


def status() -> dict[str, bool]:
    """Every flag comes from a probe run on this host (review M-1). None is assumed."""
    net = network_isolation_available()
    write = darwin_write_restriction_enforced()
    if sys.platform == "darwin" and (net or write):
        # The worker is wrapped only if the canary passes; report only what the worker actually gets (M-2).
        with _probe_dir() as work:
            wrapped = _worker_sandbox_ok(work)
        net, write = net and wrapped, write and wrapped
    return {
        "environment_allow_list": environment_allow_list_enforced(),
        "process_group_kill": process_group_kill_enforced(),
        "cpu_limit": cpu_limit_enforced(),
        "file_size_limit": file_size_limit_enforced(),
        "memory_limit": memory_limit_enforced(),
        "network_isolation": net,
        "write_restriction": write,
    }


def _read(path: str) -> str | None:
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def _run_capture(cmd: list[str]) -> dict:
    """Run a diagnostic command; record exit code and stderr, never raise."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return {"returncode": r.returncode, "stdout": r.stdout.strip()[:500], "stderr": r.stderr.strip()[:500]}
    except FileNotFoundError:
        return {"returncode": None, "stdout": "", "stderr": "command not found"}
    except subprocess.TimeoutExpired:
        return {"returncode": None, "stdout": "", "stderr": "timed out"}


def explain() -> dict:
    """Raw host evidence behind each status flag, so a disabled control has a stated cause.

    Contains only host facts (kernel settings, command exit codes and stderr); no submitted source.
    """
    info: dict = {"platform": sys.platform, "status": status(), "uid": os.getuid() if os.name == "posix" else None}
    if sys.platform == "linux":
        osr = _read("/etc/os-release") or ""
        m = re.search(r'^PRETTY_NAME="?([^"\n]*)"?', osr, re.M)
        info["linux"] = {
            "os": m.group(1) if m else None,
            "kernel": os.uname().release,
            "unshare": shutil.which("unshare"),
            "unshare_rn_true": _run_capture(["unshare", "-rn", "true"]),
            "max_user_namespaces": _read("/proc/sys/user/max_user_namespaces"),
            "unprivileged_userns_clone": _read("/proc/sys/kernel/unprivileged_userns_clone"),
            "apparmor_restrict_unprivileged_userns": _read("/proc/sys/kernel/apparmor_restrict_unprivileged_userns"),
        }
    if sys.platform == "darwin":
        info["darwin"] = {
            "sandbox_exec": shutil.which("sandbox-exec"),
            "sw_vers": _run_capture(["sw_vers"])["stdout"],
            "machine": os.uname().machine,
        }
    return info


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


@lru_cache(maxsize=1)
def _worker_sandbox_ok(work: Path) -> bool:
    """Use the macOS profile only if it still lets Python run and blocks network. Otherwise run unsandboxed
    and status() says so."""
    if not network_isolation_available() or not darwin_write_restriction_enforced():
        return False
    with _probe_dir() as d:
        probe = _darwin_wrap([sys.executable, "-c", "print('CANARY-OK')"], d)
        if probe is None:
            return False
        r = subprocess.run(probe, capture_output=True, text=True, timeout=20, cwd=d)
        return "CANARY-OK" in r.stdout


def restricted_command(cmd: list[str], work: Path, isolate_network: bool = True) -> list[str]:
    """The command to execute: wrapped in the host's isolation (network namespace on Linux, sandbox-exec
    profile on macOS) only when isolate_network is true and a probe on this host confirmed the control."""
    if not isolate_network:
        return cmd
    if sys.platform == "linux" and network_isolation_available():
        return ["unshare", "-rn", *cmd]
    if sys.platform == "darwin" and _worker_sandbox_ok(Path(work)):
        return _darwin_wrap(cmd, Path(work)) or cmd
    return cmd


def run_worker(cmd: list[str], work: Path, timeout_s: float, limits: Limits,
               isolate_network: bool = True) -> WorkerRun:
    """Run `cmd` restricted. Never raises for timeouts; the caller decides what a timeout means."""
    cmd = restricted_command(cmd, Path(work), isolate_network)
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


if __name__ == "__main__":  # python -m flare.sandbox: print what this host actually enforces
    import json
    print(json.dumps(explain() if "--explain" in sys.argv else status(), sort_keys=True, indent=None))


_DETAIL = {
    "environment_allow_list": "The worker receives only an allow-listed environment.",
    "process_group_kill": "Timed-out workers and their children are killed as a process group.",
    "cpu_limit": "The worker's CPU time is capped by an rlimit.",
    "file_size_limit": "The worker's written file size is capped by an rlimit.",
    "memory_limit": "The worker's address space is capped at the memory limit. Linux only.",
    "network_isolation": "The worker runs with no usable network (Linux network namespace, or macOS sandbox-exec profile).",
    "write_restriction": "The worker can write only inside its private work directory (macOS sandbox-exec profile).",
}


_COMMON_REQUIRED = ("environment_allow_list", "process_group_kill", "cpu_limit", "file_size_limit", "network_isolation")
_REQUIRED = {
    "linux": _COMMON_REQUIRED + ("memory_limit",),
    # macOS cannot enforce an address-space limit (probe false on every macOS host tested), so it is optional there.
    "darwin": _COMMON_REQUIRED + ("write_restriction",),
}
# Controls that exist only on one platform: absent elsewhere is "not applicable", not a warning.
_PLATFORM_ONLY = {"write_restriction": "darwin", "memory_limit": "linux"}
MODES = ("strict", "permissive")


def required_controls(platform: str | None = None) -> tuple[str, ...]:
    return _REQUIRED.get(platform or sys.platform, _COMMON_REQUIRED)


def policy(mode: str = "strict", flags: dict[str, bool] | None = None, platform: str | None = None) -> dict:
    """Which controls this host must have, which it lacks, and whether a scan may run.

    strict: a scan is permitted only when every required control is enforced. permissive: a scan is always
    permitted, and every missing required control is disclosed as a warning. A flag counts as enforced only
    if its host probe passed (status()).
    """
    flags = status() if flags is None else flags
    platform = platform or sys.platform
    required = required_controls(platform)
    missing_required = [c for c in required if not flags.get(c)]
    warnings = []
    for c in missing_required:
        if mode == "permissive":
            warnings.append(f"{c}: required but not enforced on this host; the scan ran anyway because "
                            "FLARE_SANDBOX_MODE=permissive.")
    for c in _DETAIL:
        if c in required or flags.get(c):
            continue
        only = _PLATFORM_ONLY.get(c)
        if only and only != platform and c != "memory_limit":
            continue                      # does not exist on this platform
        warnings.append(f"{c}: optional here and not enforced on this host; the scan ran without it.")
    return {"mode": mode, "platform": platform, "required": list(required),
            "missing_required": missing_required, "warnings": warnings,
            "scan_permitted": mode == "permissive" or not missing_required}


def enforce(mode: str = "strict", flags: dict[str, bool] | None = None, platform: str | None = None) -> dict:
    """Return the policy, or raise FlareError SANDBOX_UNAVAILABLE (strict mode, required control missing)."""
    from flare.errors import FlareError
    p = policy(mode, flags, platform)
    if not p["scan_permitted"]:
        raise FlareError("SANDBOX_UNAVAILABLE",
                         "Scan refused: required sandbox controls are not enforced on this host: "
                         + ", ".join(p["missing_required"]) + ". Nothing was analysed or stored. "
                         "See GET /health for the host's sandbox status.")
    return p


def describe(mode: str = "strict", flags: dict[str, bool] | None = None, platform: str | None = None) -> dict:
    """Per-control status for API responses. A control is enforced only if its probe confirmed it on this host.

    Controls with enforced=false did NOT apply to the scans this host ran. Calls status(), which is cached
    after the first probe run.
    """
    flags = status() if flags is None else flags
    pol = policy(mode, flags, platform)
    controls = {}
    for name, detail in _DETAIL.items():
        on = bool(flags.get(name))
        reason = detail if on else f"Not enforced on this host, so it did not apply to scans. {detail}"
        controls[name] = {"enforced": on, "required": name in pol["required"], "reason": reason}
    return {
        "platform": pol["platform"],
        "mode": mode,
        "scan_permitted": pol["scan_permitted"],
        "controls": controls,
        "unavailable": [n for n, c in controls.items() if not c["enforced"]],
        "warnings": pol["warnings"],
    }
