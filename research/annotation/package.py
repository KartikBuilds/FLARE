"""Second-labeller package for the frozen benchmark corpus (independent labelling, RO2/RO3).

  python research/annotation/package.py build OUT_DIR
      Writes a blinded package for the second labeller: files renamed C01..C33 in a shuffled order,
      every comment removed (the corpus comments state the intended label) and every contract,
      library and interface renamed Unit1, Unit2, ... (the original names hint at the label), the
      labelling instructions, and an empty labels.csv. The answer key (which C-number is which
      corpus entry, and the first labeller's labels) is written to OUT_DIR/../coordinator-key.json,
      outside the package, and must not be shared with the labeller.

  python research/annotation/package.py agree KEY_JSON LABELS_CSV
      After the second labeller returns labels.csv, computes agreement with the first labeller:
      per-category Cohen's kappa on "vulnerable for this category" (yes/no) and raw agreement on the
      three-way label. Prints a JSON report. Nothing is computed before real labels exist.

Labels follow benchmark/README.md: vulnerable (one category), safe (look-alike for one category,
must not be flagged for it) or clean.
"""

import csv
import json
import random
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from flare.benchmark import load_manifest, verify_frozen  # noqa: E402

BENCH = ROOT / "benchmark"
CATEGORIES = ["Library Dependencies", "Withdrawal Failures", "Missing Recovery", "State Transitions", "Transfer Logic"]
LABELS = ("vulnerable", "safe", "clean")
SEED = 20261130  # fixed so the package is reproducible; the order is still unrelated to the corpus order

_STRING = r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''


def strip_comments(source: str) -> str:
    """Remove // and /* */ comments but keep string literals and the SPDX/pragma lines' code."""
    out, pos = [], 0
    pattern = re.compile(rf"({_STRING})|(//[^\n]*)|(/\*.*?\*/)", re.S)
    for m in pattern.finditer(source):
        out.append(source[pos:m.start()])
        if m.group(1):
            out.append(m.group(1))
        elif m.group(3):
            out.append("\n" * m.group(3).count("\n"))
        pos = m.end()
    out.append(source[pos:])
    text = "".join(out)
    return "\n".join(line.rstrip() for line in text.splitlines()).strip() + "\n"


_DECL = re.compile(r"\b(?:contract|library|interface)\s+([A-Za-z_$][\w$]*)")


def neutral_names(source: str) -> str:
    """Rename every declared contract, library and interface to Unit1, Unit2, ... (in order of
    declaration). Contract names in the corpus hint at the label; function and variable names are kept
    because they are part of the code a reviewer has to read."""
    names = list(dict.fromkeys(_DECL.findall(source)))
    for n, name in enumerate(names, 1):
        source = re.sub(rf"(?<![\w$]){re.escape(name)}(?![\w$])", f"Unit{n}", source)
    return source


def build(out: Path) -> Path:
    verify_frozen(BENCH)
    entries = load_manifest(BENCH)
    order = list(range(len(entries)))
    random.Random(SEED).shuffle(order)
    out.mkdir(parents=True, exist_ok=False)
    (out / "contracts").mkdir()
    key = {"seed": SEED, "corpus": "benchmark/FROZEN.json", "items": {}}
    for n, idx in enumerate(order, 1):
        e = entries[idx]
        cid = f"C{n:02d}"
        text = neutral_names(strip_comments((BENCH / e["path"]).read_text(encoding="utf-8")))
        (out / "contracts" / f"{cid}.sol").write_text(text, encoding="utf-8")
        key["items"][cid] = {"id": e["id"], "label": e["label"], "category": e.get("category") or e.get("safe_for"),
                             "safe_for": e.get("safe_for")}
    with open(out / "labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["contract", "label", "category", "confidence", "rationale"])
        for n in range(1, len(entries) + 1):
            w.writerow([f"C{n:02d}", "", "", "", ""])
    shutil.copy(Path(__file__).with_name("INSTRUCTIONS.md"), out / "INSTRUCTIONS.md")
    key_path = out.parent / "coordinator-key.json"
    key_path.write_text(json.dumps(key, indent=2, sort_keys=True))
    return key_path


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    """Cohen's kappa for two raters over the same items. None when chance agreement is 1."""
    if len(a) != len(b) or not a:
        raise ValueError("both raters must label the same, non-empty list of items")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    cats = set(a) | set(b)
    expected = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    if expected == 1:
        return None
    return (observed - expected) / (1 - expected)


def read_labels(path: Path) -> dict[str, dict]:
    rows = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            label = (r.get("label") or "").strip().lower()
            category = (r.get("category") or "").strip()
            if label not in LABELS:
                raise ValueError(f"{r['contract']}: label must be one of {LABELS}, got {label!r}")
            if label in ("vulnerable", "safe") and category not in CATEGORIES:
                raise ValueError(f"{r['contract']}: a {label} label needs one of the five categories")
            rows[r["contract"].strip()] = {"label": label, "category": category if label != "clean" else None}
    return rows


def agree(key_path: Path, labels_path: Path) -> dict:
    key = json.loads(key_path.read_text())["items"]
    second = read_labels(labels_path)
    missing = sorted(set(key) - set(second))
    if missing:
        raise ValueError(f"labels missing for {missing}")
    ids = sorted(key)
    first_lab = [key[c]["label"] for c in ids]
    second_lab = [second[c]["label"] for c in ids]
    first_cat = [key[c]["category"] if key[c]["label"] == "vulnerable" else None for c in ids]
    second_cat = [second[c]["category"] if second[c]["label"] == "vulnerable" else None for c in ids]
    report = {"items": len(ids),
              "label_agreement": sum(x == y for x, y in zip(first_lab, second_lab)) / len(ids),
              "label_kappa": cohen_kappa(first_lab, second_lab), "per_category": {}, "disagreements": []}
    for cat in CATEGORIES:
        a = ["yes" if c == cat else "no" for c in first_cat]
        b = ["yes" if c == cat else "no" for c in second_cat]
        report["per_category"][cat] = {"kappa_vulnerable": cohen_kappa(a, b),
                                       "agreement": sum(x == y for x, y in zip(a, b)) / len(ids)}
    for c in ids:
        f = (key[c]["label"], key[c]["category"] if key[c]["label"] != "clean" else None)
        s = (second[c]["label"], second[c]["category"])
        if f != s:
            report["disagreements"].append({"contract": c, "corpus_id": key[c]["id"], "first": f, "second": s})
    return report


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        print(build(Path(sys.argv[2])))
    elif len(sys.argv) == 4 and sys.argv[1] == "agree":
        print(json.dumps(agree(Path(sys.argv[2]), Path(sys.argv[3])), indent=2))
    else:
        sys.exit(__doc__)
