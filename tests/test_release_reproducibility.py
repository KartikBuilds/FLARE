"""Phase 6: the published benchmark result reproduces from the repository.

Runs the real engine over the frozen corpus into a temporary folder (never into benchmark/results)
and checks that every contract gets the same categories and rules as the stored blind-1 run, so the
metrics on the Benchmark page are reproducible, not just stored.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from flare.benchmark import load_manifest, verify_frozen
from flare.engine import run_scan

pytestmark = pytest.mark.slither
ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"


def _runner():
    spec = importlib.util.spec_from_file_location("run_benchmark", ROOT / "scripts" / "run_benchmark.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_blind_1_reproduces_from_the_repository(tmp_path):
    verify_frozen(BENCH)
    out = tmp_path / "repro"
    (out / "raw").mkdir(parents=True)
    for entry in load_manifest(BENCH):
        result = run_scan(BENCH / entry["path"], timeout_s=120)
        (out / "raw" / f"{entry['id']}.json").write_text(json.dumps(result.to_dict()))
    fresh = _runner().compute(out)
    stored = json.loads((BENCH / "results" / "blind-1" / "metrics.json").read_text())

    assert fresh["tool_failures"] == []
    assert fresh["corpus_sha256"] == stored["corpus_sha256"]
    key = lambda c: (c["id"], tuple(c["flagged_categories"]), tuple(c["rules"]))  # noqa: E731
    assert sorted(map(key, fresh["per_contract"])) == sorted(map(key, stored["per_contract"]))
    for cat, m in stored["metrics"].items():
        for field in ("true_positive", "false_negative", "false_positive_on_controls", "recall", "precision"):
            assert fresh["metrics"][cat][field] == m[field], (cat, field)
