"""Second-labeller package: blinding and the agreement calculation (no labels are invented here)."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("annotation_package", ROOT / "research" / "annotation" / "package.py")
pkg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pkg)


def test_kappa_matches_the_textbook_value():
    # po = 0.75, pe = 0.5*0.25 + 0.5*0.75 = 0.5, kappa = (0.75-0.5)/(1-0.5) = 0.5
    assert pkg.cohen_kappa(["y", "y", "n", "n"], ["y", "n", "n", "n"]) == pytest.approx(0.5)
    assert pkg.cohen_kappa(["a", "b"], ["a", "b"]) == pytest.approx(1.0)
    assert pkg.cohen_kappa(["a", "a"], ["a", "a"]) is None  # chance agreement 1: kappa undefined


def test_comments_are_removed_but_strings_kept():
    src = 'pragma solidity 0.8.24;\n// SAFE: bounded\ncontract A { string s = "a // b"; /* VULNERABLE */ }\n'
    out = pkg.strip_comments(src)
    assert "SAFE" not in out and "VULNERABLE" not in out
    assert '"a // b"' in out and "contract A" in out


def test_package_is_blind_and_the_key_stays_outside(tmp_path):
    out = tmp_path / "package"
    key_path = pkg.build(out)
    assert key_path.parent == tmp_path and not (out / key_path.name).exists()
    files = sorted((out / "contracts").glob("*.sol"))
    assert len(files) == 33 and files[0].name == "C01.sol"
    for f in files:
        text = f.read_text()
        assert "//" not in text.replace("http://", "").replace("https://", "") and "/*" not in text
        for word in ("SAFE", "VULNERABLE", "CLEAN", "safe:", "vulnerable:"):
            assert word not in text, (f.name, word)
    # Contract, library and interface names are replaced: several originals hint at the label
    # (closure gate I-1: BoundedLottery, RescueEscrow, PauseOnly ...).
    import re
    originals = set()
    for e in pkg.load_manifest(pkg.BENCH):
        originals |= set(re.findall(r"\b(?:contract|library|interface)\s+([A-Za-z_$][\w$]*)", pkg.strip_comments((pkg.BENCH / e["path"]).read_text())))
    assert originals
    for f in files:
        text = f.read_text()
        for name in originals:
            assert not re.search(rf"\b{re.escape(name)}\b", text), (f.name, name)
    key = json.loads(key_path.read_text())["items"]
    assert len(key) == 33 and all(v["label"] in pkg.LABELS for v in key.values())
    assert (out / "INSTRUCTIONS.md").exists()
    with open(out / "labels.csv") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 33 and all(r["label"] == "" for r in rows)


def test_agreement_requires_real_labels_and_scores_a_perfect_copy_as_one(tmp_path):
    key_path = pkg.build(tmp_path / "package")
    key = json.loads(key_path.read_text())["items"]
    labels = tmp_path / "labels.csv"
    with open(labels, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["contract", "label", "category", "confidence", "rationale"])
        for cid, item in key.items():
            w.writerow([cid, item["label"], item["category"] or "", "high", "test"])
    report = pkg.agree(key_path, labels)
    assert report["label_agreement"] == 1 and report["label_kappa"] == pytest.approx(1.0)
    assert report["disagreements"] == []
    empty = tmp_path / "empty.csv"
    empty.write_text((tmp_path / "package" / "labels.csv").read_text())
    with pytest.raises(ValueError):
        pkg.agree(key_path, empty)
