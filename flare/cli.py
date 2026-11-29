"""Command line: `flare scan <file.sol> [--format json|text] [--timeout SECONDS]`.

Exit codes: 0 complete with no findings, 1 complete with findings,
2 incomplete or failed, usage or configuration error, or an unexpected internal error,
3 refused because a required sandbox control is not enforced (strict mode; FLARE_SANDBOX_MODE=permissive overrides).
"""

import argparse
import json
import sys
from pathlib import Path

from flare import sandbox
import math

from flare.config import ConfigError, load_settings
from flare.engine import run_scan
from flare.errors import FlareError
from flare.models import DISCLAIMER, ScanResult


def _text(result: ScanResult) -> str:
    lines = [f"FLARE scan: {result.source_name}", f"Status: {result.status}"]
    if result.error:
        lines.append(f"Error: {result.error['code']}: {result.error['message']}")
    level = result.overall_level()
    if level:
        lines.append(f"Overall level: {level}")
    for f in result.findings:
        where = f"lines {f.line_start}-{f.line_end}" if f.line_start else "location unknown"
        lines.append(f"  [{f.severity}] {f.category} — {f.detector} @ {where}")
        lines.append(f"      {f.description}")
    lines.append("Not checked:")
    lines.extend(f"  - {item}" for item in result.not_checked)
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def _timeout(value: str) -> float:
    try:
        seconds = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a number of seconds") from None
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError("must be a finite number of seconds greater than 0")
    return seconds


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flare", description="Fund-lock analysis for Solidity.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="Scan one Solidity file.")
    scan.add_argument("path", type=Path)
    scan.add_argument("--format", choices=["text", "json"], default="text")
    scan.add_argument("--timeout", type=_timeout, default=30.0, help="Seconds before the scan is stopped.")
    args = parser.parse_args(argv)

    try:
        mode = load_settings().sandbox_mode
    except ConfigError as exc:
        print(f"{exc.code}: {exc.message}", file=sys.stderr)
        return 2
    try:
        policy = sandbox.enforce(mode)
    except FlareError as exc:
        print(f"{exc.code}: {exc.message}", file=sys.stderr)
        return 3
    for warning in policy["warnings"]:   # same disclosure as the API's sandbox.warnings (review I-2)
        print(f"WARNING sandbox: {warning}", file=sys.stderr)
    try:
        result = run_scan(args.path, timeout_s=args.timeout)
    except Exception as exc:              # type only: an exception message could quote input (D-05)
        print(f"INTERNAL_ERROR: unexpected {type(exc).__name__}; the scan did not complete.", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps({**result.to_dict(), "sandbox": sandbox.describe(mode)}, indent=2))
    else:
        print(_text(result))
    if result.status != "complete":
        return 2
    return 1 if result.findings else 0
