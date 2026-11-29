"""RO3: the stored tool-comparison summary is recomputed from stored raw outputs, not hand-edited."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_summary_matches_a_fresh_scoring_of_the_raw_files():
    fresh = subprocess.run([sys.executable, str(ROOT / "research/tool-comparison/score.py")],
                           capture_output=True, text=True, check=True).stdout
    stored = (ROOT / "research/tool-comparison/results/summary.json").read_text()
    assert json.loads(fresh) == json.loads(stored)


def test_every_corpus_contract_has_a_mythril_result():
    raw = ROOT / "research/tool-comparison/results/mythril-1/raw"
    summary = json.loads((ROOT / "research/tool-comparison/results/summary.json").read_text())
    assert len(summary["per_contract"]) == 33
    for row in summary["per_contract"]:
        assert (raw / f"{row['id']}.json").exists() and row["mythril_ok"], row["id"]
