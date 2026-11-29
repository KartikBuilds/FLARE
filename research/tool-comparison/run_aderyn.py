"""Run Aderyn over the frozen FLARE benchmark corpus, one contract per folder, saving raw JSON (RO3).

Usage: python research/tool-comparison/run_aderyn.py OUT_DIR   (needs `aderyn` on PATH)
Aderyn is not a FLARE dependency; CI installs it with the official installer in
.github/workflows/tool-comparison.yml. Raw output is saved unedited.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from flare.benchmark import load_manifest, verify_frozen  # noqa: E402

BENCH = ROOT / "benchmark"


def main(out: Path) -> None:
    verify_frozen(BENCH)
    (out / "raw").mkdir(parents=True, exist_ok=False)
    version = subprocess.run(["aderyn", "--version"], capture_output=True, text=True).stdout.strip()
    meta = {"tool": "aderyn", "version": version, "contracts": {}}
    for entry in load_manifest(BENCH):
        with tempfile.TemporaryDirectory() as work:
            src_dir = Path(work) / "src"
            src_dir.mkdir()
            shutil.copy(BENCH / entry["path"], src_dir / Path(entry["path"]).name)
            report = Path(work) / "report.json"
            t = time.perf_counter()
            proc = subprocess.run(["aderyn", work, "-o", str(report)], capture_output=True, text=True, timeout=600)
            took = round(time.perf_counter() - t, 1)
            if report.exists():
                shutil.copy(report, out / "raw" / f"{entry['id']}.json")
            (out / "raw" / f"{entry['id']}.log.txt").write_text((proc.stdout + proc.stderr)[-4000:])
        meta["contracts"][entry["id"]] = {"exit_code": proc.returncode, "seconds": took, "report": report.exists() or False}
        print(entry["id"], proc.returncode, took, flush=True)
    (out / "run.json").write_text(json.dumps(meta, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
