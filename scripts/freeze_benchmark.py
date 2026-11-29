"""Freeze the benchmark corpus: record file hashes and the combined hash.

Run once, before any detector is tuned. After this, tests/test_benchmark_frozen.py
fails if a contract or the manifest changes.
Usage: python -m scripts.freeze_benchmark 2026-11-29
"""

import json
import sys
from pathlib import Path

from flare.benchmark import FROZEN_NAME, combined_hash, file_hashes

ROOT = Path(__file__).resolve().parent.parent / "benchmark"


def main(date: str) -> None:
    hashes = file_hashes(ROOT)
    out = {"frozen_on": date, "algorithm": "sha256 over sorted 'path digest' lines",
           "combined_sha256": combined_hash(hashes), "files": hashes}
    (ROOT / FROZEN_NAME).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(f"frozen {len(hashes)} files; combined {out['combined_sha256']}")


if __name__ == "__main__":
    main(sys.argv[1])
