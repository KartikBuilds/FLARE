"""Measure scan latency against a running FLARE server (Phase 6 performance baseline).

Usage: python scripts/perf_baseline.py [BASE_URL] [OUT_JSON]
Runs each fixture N times one after another (FLARE is a local, one-user tool; concurrency is covered
by tests/test_release_load.py) and prints median and 95th-percentile wall time per request.
Numbers describe the machine they were measured on only.
"""

import json
import platform
import statistics
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = {
    "small vulnerable (locked_ether.sol)": ROOT / "tests/fixtures/locked_ether.sol",
    "small clean (safe_vault.sol)": ROOT / "tests/fixtures/safe_vault.sol",
    "does not compile": ROOT / "tests/fixtures/does_not_compile.sol",
    "benchmark ld_v1_parity_wallet": ROOT / "benchmark/contracts/library-dependencies/ld_v1_parity_wallet.sol",
}
RUNS = 10


def post(base: str, name: str, source: str) -> tuple[float, dict]:
    req = urllib.request.Request(f"{base}/scan", json.dumps({"name": name, "source": source}).encode(),
                                 {"Content-Type": "application/json"})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.load(resp)
    return time.perf_counter() - t, body


def pct(values: list[float], p: float) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, round(p * (len(s) - 1)))]


def main() -> None:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    out = {"machine": f"{platform.system()} {platform.machine()} Python {platform.python_version()}",
           "runs_per_case": RUNS, "cases": {}}
    for label, path in CASES.items():
        if not path.exists():
            sys.exit(f"missing fixture for case {label!r}: {path}")
        times, statuses = [], set()
        for _ in range(RUNS):
            dt, body = post(base, path.name, path.read_text())
            times.append(dt)
            statuses.add(body["status"])
        out["cases"][label] = {"status": sorted(statuses), "median_s": round(statistics.median(times), 3),
                               "p95_s": round(pct(times, 0.95), 3), "max_s": round(max(times), 3)}
        print(f"{label:40} {sorted(statuses)} median {out['cases'][label]['median_s']} s, p95 {out['cases'][label]['p95_s']} s")
    t = time.perf_counter()
    for _ in range(50):
        urllib.request.urlopen(f"{base}/health", timeout=10).read()
    out["health_mean_ms"] = round((time.perf_counter() - t) / 50 * 1000, 1)
    print("health mean", out["health_mean_ms"], "ms")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
