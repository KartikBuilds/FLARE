"""Run one scan: input checks, compiler, Slither in a killable child process."""

import importlib.metadata
import json
import sys
import tempfile
import time
from pathlib import Path

from flare.compiler import ensure_solc, installable_versions, resolve_solc_version
from flare.errors import FlareError
from flare.models import AnalyzerRun, Finding, ScanResult, UnclassifiedFinding
from flare.rules import RULE_BY_DETECTOR
from flare.sandbox import Limits, run_worker
from flare.source import SourceFile, load_source

NOT_CHECKED = [
    "Contracts reached through imports or external addresses",
    "Runtime behavior (FLARE does not execute code)",
    "Pattern P2 (a mandatory external dependency on every exit path) has no detector yet",
    "Funds other than ETH: tokens held by the contract are not checked for being locked",
    "State-machine check understands only enum and bool state variables guarded by require/assert of simple comparisons; if/revert guards and other state encodings are not analyzed",
    "delegatecall written in inline assembly was not tested and may be missed",
]


def _slither_version() -> str:
    return importlib.metadata.version("slither-analyzer")


def _finding(item: dict) -> Finding:
    rule = RULE_BY_DETECTOR[item["check"]]
    return Finding(
        detector=rule.detector, analyzer="slither" if rule.origin == "slither" else "flare",
        category=rule.category, severity=rule.severity, confidence=item.get("confidence", ""),
        line_start=item.get("line_start"), line_end=item.get("line_end"),
        description=rule.title, rule_id=rule.rule_id, rule_version=rule.version,
        secondary_category=rule.secondary, recommendation=rule.recommendation,
        evidence=rule.evidence, where=tuple(item.get("where", [])),
    )


def _unclassified(item: dict) -> UnclassifiedFinding:
    return UnclassifiedFinding(
        detector=item["check"], analyzer="slither", tool_impact=item.get("impact", ""),
        confidence=item.get("confidence", ""), line_start=item.get("line_start"),
        line_end=item.get("line_end"), title=item.get("title", ""),
    )


def parse_worker_output(stdout: str) -> dict:
    """Read the worker's last line. Anything unreadable or incomplete is a failure, never a success."""
    failure = {"ok": False, "code": "ANALYZER_FAILED", "message": "The analyzer stopped unexpectedly."}
    lines = stdout.strip().splitlines()
    if not lines:
        return failure
    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError:
        return failure
    if not isinstance(payload, dict) or "ok" not in payload:
        return failure
    if payload["ok"]:
        if "slither_version" not in payload or not isinstance(payload.get("detectors"), list):
            return failure
        payload["detectors"] = [d for d in payload["detectors"] if isinstance(d, dict) and d.get("check")]
    return payload


FSIZE_MB = 50
DEFAULT_MEMORY_MB = 2048


def worker_command(target: Path, solc_path: Path) -> list[str]:
    return [sys.executable, "-m", "flare.worker", str(target), str(solc_path)]


def run_scan(path: Path, timeout_s: float = 30.0, memory_mb: int | None = DEFAULT_MEMORY_MB) -> ScanResult:
    path = Path(path)
    try:
        source = load_source(path)
    except FlareError as exc:
        return ScanResult(status="failed", source_name=path.name, source_sha256=None, size_bytes=None,
                          line_count=None, compiler=None, analyzers=[], findings=[],
                          error={"code": exc.code, "message": exc.message}, not_checked=list(NOT_CHECKED))
    return run_scan_source(source, timeout_s, memory_mb)


def run_scan_source(source: SourceFile, timeout_s: float = 30.0,
                    memory_mb: int | None = DEFAULT_MEMORY_MB) -> ScanResult:
    """Analyze already-validated source. Used by the CLI path and the API."""
    result = ScanResult(status="failed", source_name=source.name, source_sha256=source.sha256,
                        size_bytes=source.size_bytes, line_count=source.line_count, compiler=None,
                        analyzers=[], findings=[], error=None, not_checked=list(NOT_CHECKED))
    try:
        version = resolve_solc_version(source.pragma, installable_versions())
        solc_path = ensure_solc(version)
        result.compiler = version
    except FlareError as exc:
        result.error = {"code": exc.code, "message": exc.message}
        return result

    # Analyze a private copy so analyzer artifacts never land next to the user's file.
    with tempfile.TemporaryDirectory(prefix="flare-") as work:
        target = Path(work) / source.name
        target.write_text(source.text, encoding="utf-8")
        started = time.monotonic()
        shown = ("python", "-m", "flare.worker", "<source>", f"solc-{version}")
        limits = Limits(cpu_s=int(timeout_s) + 5, memory_mb=memory_mb, fsize_mb=FSIZE_MB)
        proc = run_worker(worker_command(target, solc_path), Path(work), timeout_s, limits)
        if proc.timed_out:
            result.status = "incomplete"
            result.analyzers = [AnalyzerRun("slither", _slither_version(), "timed_out", None,
                                            int((time.monotonic() - started) * 1000), shown)]
            result.error = {"code": "TIMEOUT", "message": f"Analysis did not finish within {timeout_s:g} s."}
            return result

    payload = parse_worker_output(proc.stdout)
    duration_ms = int((time.monotonic() - started) * 1000)

    if not payload.get("ok"):
        result.analyzers = [AnalyzerRun("slither", _slither_version(), "failed", proc.returncode, duration_ms, shown)]
        result.error = {"code": payload.get("code", "ANALYZER_FAILED"), "message": payload.get("message", "")}
        return result

    result.analyzers = [AnalyzerRun("slither", payload["slither_version"], "completed", proc.returncode, duration_ms, shown)]
    result.findings = [_finding(r) for r in payload["detectors"] if r.get("check") in RULE_BY_DETECTOR]
    result.unclassified = [_unclassified(r) for r in payload["detectors"] if r.get("check") not in RULE_BY_DETECTOR]
    result.status = "complete"
    return result
