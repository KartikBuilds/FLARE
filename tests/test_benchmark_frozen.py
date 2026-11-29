import json
from pathlib import Path

import pytest

from flare.benchmark import BenchmarkError, load_manifest, verify_frozen

ROOT = Path(__file__).resolve().parent.parent / "benchmark"
CATEGORIES = {"Library Dependencies", "State Transitions", "Transfer Logic", "Withdrawal Failures", "Missing Recovery"}


def test_frozen_hash_matches_current_corpus():
    verify_frozen(ROOT)  # raises BenchmarkError if any file changed after freezing


def test_each_category_has_three_vulnerable_and_three_safe():
    entries = load_manifest(ROOT)
    for category in CATEGORIES:
        vulnerable = [e for e in entries if e["label"] == "vulnerable" and e["category"] == category]
        safe = [e for e in entries if e["label"] == "safe" and e["safe_for"] == category]
        assert len(vulnerable) >= 3, category
        assert len(safe) >= 3, category
    assert len([e for e in entries if e["label"] == "clean"]) >= 3


def test_every_manifest_path_exists_and_is_synthetic_or_incident():
    for e in load_manifest(ROOT):
        assert (ROOT / e["path"]).is_file()
        assert e["origin"] in {"synthetic", "incident-derived"}


def test_modified_file_is_detected(tmp_path):
    import shutil
    copy = tmp_path / "benchmark"
    shutil.copytree(ROOT, copy)
    victim = next(copy.glob("contracts/*/*.sol"))
    victim.write_text(victim.read_text() + "\n// tampered\n")
    with pytest.raises(BenchmarkError) as exc:
        verify_frozen(copy)
    assert victim.name in str(exc.value)
