import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"


def test_blind_run_matches_frozen_corpus():
    metrics = json.loads((BENCH / "results/blind-1/metrics.json").read_text())
    frozen = json.loads((BENCH / "FROZEN.json").read_text())
    assert metrics["corpus_sha256"] == frozen["combined_sha256"]
    assert metrics["contracts"] == len(list((BENCH / "results/blind-1/raw").glob("*.json")))


def test_metrics_are_reproducible_from_raw_files(tmp_path):
    saved = BENCH / "results/blind-1/metrics.json"
    before = saved.read_text()
    try:
        subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"), "blind-1", "--recompute"],
                       check=True, capture_output=True, cwd=ROOT)
        assert json.loads(saved.read_text())["metrics"] == json.loads(before)["metrics"]
    finally:
        saved.write_text(before)   # keep the committed file byte-identical


def test_existing_run_is_never_overwritten():
    proc = subprocess.run([sys.executable, str(ROOT / "scripts/run_benchmark.py"), "blind-1"],
                          capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode != 0 and "never overwritten" in proc.stdout + proc.stderr
