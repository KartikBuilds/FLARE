"""Run Mythril over the frozen FLARE benchmark corpus and save raw output (RO3 tool comparison).

Usage: MYTH=/path/to/myth python research/tool-comparison/run_mythril.py OUT_DIR
Mythril is NOT a FLARE dependency: install it in a separate virtual environment.
For each contract the pragma is resolved with FLARE's own compiler policy and the matching pinned solc
is put first on PATH, so Mythril compiles with the same compiler FLARE used. Raw JSON is saved unedited.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from flare.benchmark import load_manifest, verify_frozen  # noqa: E402
from flare.compiler import ensure_solc, installable_versions, resolve_solc_version  # noqa: E402
from flare.source import load_source  # noqa: E402

BENCH = ROOT / "benchmark"
TIMEOUT_S = 120


def main(out: Path) -> None:
    verify_frozen(BENCH)
    myth = os.environ["MYTH"]
    (out / "raw").mkdir(parents=True, exist_ok=False)
    meta = {"tool": "mythril", "version": subprocess.run([myth, "version"], capture_output=True, text=True).stdout.strip(),
            "execution_timeout_s": TIMEOUT_S, "contracts": {}}
    for entry in load_manifest(BENCH):
        path = BENCH / entry["path"]
        src = load_source(path)
        version = resolve_solc_version(src.pragma, installable_versions())
        solc = ensure_solc(version)
        with tempfile.TemporaryDirectory() as bindir:
            os.symlink(solc, Path(bindir) / "solc")
            env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}"}
            t = time.perf_counter()
            proc = subprocess.run([myth, "analyze", str(path), "-o", "json", "--execution-timeout", str(TIMEOUT_S)],
                                  capture_output=True, text=True, env=env, timeout=TIMEOUT_S * 3)
            took = round(time.perf_counter() - t, 1)
        (out / "raw" / f"{entry['id']}.json").write_text(proc.stdout)
        if proc.stderr:
            (out / "raw" / f"{entry['id']}.stderr.txt").write_text(proc.stderr[-4000:])
        meta["contracts"][entry["id"]] = {"solc": version, "exit_code": proc.returncode, "seconds": took}
        print(entry["id"], version, proc.returncode, took, flush=True)
    (out / "run.json").write_text(json.dumps(meta, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
