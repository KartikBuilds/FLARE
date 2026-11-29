"""Run the real FLARE engine over the frozen benchmark and compute metrics with a script.

Usage: python scripts/run_benchmark.py RUN_LABEL

* Refuses to run if the corpus differs from benchmark/FROZEN.json.
* Saves each contract's raw ScanResult JSON untouched under benchmark/results/RUN_LABEL/raw/.
* Never overwrites an existing run directory.
* Metrics are computed here, from the saved raw files, using the definitions in benchmark/README.md.
"""

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flare import __version__  # noqa: E402
from flare.benchmark import load_manifest, verify_frozen, combined_hash, file_hashes  # noqa: E402
from flare.engine import run_scan  # noqa: E402

BENCH = ROOT / "benchmark"
CATEGORIES = ["Library Dependencies", "State Transitions", "Transfer Logic", "Withdrawal Failures", "Missing Recovery"]


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return "unknown"


def run(label: str) -> Path:
    verify_frozen(BENCH)
    out = BENCH / "results" / label
    if out.exists():
        sys.exit(f"{out} already exists; results are never overwritten. Choose a new label.")
    (out / "raw").mkdir(parents=True)
    for entry in load_manifest(BENCH):
        result = run_scan(BENCH / entry["path"], timeout_s=120)
        (out / "raw" / f"{entry['id']}.json").write_text(json.dumps(result.to_dict(), indent=2, sort_keys=True))
    return out


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)


def compute(out: Path) -> dict:
    manifest = load_manifest(BENCH)
    per_contract, failures = [], []
    for entry in manifest:
        raw = json.loads((out / "raw" / f"{entry['id']}.json").read_text())
        if raw["status"] != "complete":
            failures.append({"id": entry["id"], "status": raw["status"], "error": raw["error"]})
        cats = sorted({f["category"] for f in raw["findings"]})
        per_contract.append({"id": entry["id"], "label": entry["label"], "category": entry["category"],
                             "safe_for": entry["safe_for"], "status": raw["status"],
                             "flagged_categories": cats,
                             "rules": sorted({f["rule_id"] for f in raw["findings"]}),
                             "unclassified": sorted({u["detector"] for u in raw["unclassified"]})})
    ok = {c["id"]: c for c in per_contract if c["status"] == "complete"}
    metrics = {}
    for cat in CATEGORIES:
        vuln = [c for c in ok.values() if c["label"] == "vulnerable" and c["category"] == cat]
        controls = [c for c in ok.values() if (c["label"] == "safe" and c["safe_for"] == cat) or c["label"] == "clean"]
        other_vuln = [c for c in ok.values() if c["label"] == "vulnerable" and c["category"] != cat]
        tp = [c["id"] for c in vuln if cat in c["flagged_categories"]]
        fn = [c["id"] for c in vuln if cat not in c["flagged_categories"]]
        fp = [c["id"] for c in controls if cat in c["flagged_categories"]]
        cross = [c["id"] for c in other_vuln if cat in c["flagged_categories"]]
        n_pos, n_ctl = len(vuln), len(controls)
        flagged = len(tp) + len(fp)
        metrics[cat] = {
            "vulnerable_contracts": n_pos, "controls": n_ctl,
            "true_positive": tp, "false_negative": fn, "false_positive_on_controls": fp,
            "flagged_on_other_categories_vulnerable (not counted as TP or FP)": cross,
            "recall": (len(tp) / n_pos) if n_pos else None, "recall_95ci_wilson": wilson(len(tp), n_pos),
            "precision": (len(tp) / flagged) if flagged else None,
            "false_alarm_rate_on_controls": (len(fp) / n_ctl) if n_ctl else None,
        }
    any_cat = [{"id": c["id"], "label": c["label"], "flagged_categories": c["flagged_categories"]}
               for c in ok.values() if c["label"] in ("safe", "clean") and c["flagged_categories"]]
    return {"run_label": out.name, "safe_or_clean_flagged_in_any_category": any_cat, "flare_version": __version__, "git_commit": git_commit(),
            "corpus_sha256": combined_hash(file_hashes(BENCH)), "contracts": len(manifest),
            "tool_failures": failures, "metrics": metrics, "per_contract": per_contract,
            "caveats": ["Synthetic contracts written by the project; n=3 vulnerable per category.",
                        "Intervals are Wilson 95% and are wide; do not generalise beyond this corpus."]}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] == "--recompute":
        out = BENCH / "results" / sys.argv[1]      # metrics only; raw files are never touched
    elif len(sys.argv) == 2:
        out = run(sys.argv[1])
    else:
        sys.exit(__doc__)
    summary = compute(out)
    (out / "metrics.json").write_text(json.dumps(summary, indent=2, sort_keys=True))
    for cat, m in summary["metrics"].items():
        print(f"{cat:22} recall {m['recall']} FN={m['false_negative']} FP={m['false_positive_on_controls']}")
    print("tool failures:", summary["tool_failures"])
