"""Score stored tool outputs on the frozen corpus (RO3). Reads raw files only; prints JSON.

Usage: python research/tool-comparison/score.py > research/tool-comparison/results/summary.json

For each corpus contract it records:
- FLARE (blind-1): categories flagged by classified findings.
- Slither stock detectors alone (from the same blind-1 raw output): the FLARE rules that come from
  stock Slither detectors (origin "slither": locked-ether, unchecked-transfer) plus every unclassified
  Slither detector that fired. This is what plain Slither 0.11.6 reports, without FLARE's four detectors.
- Mythril (mythril-1): SWC IDs reported.
Mythril and stock Slither have no fund-lock categories, so "flagged" for them means "reported anything
that maps to the category's fund-lock pattern", using the fixed mapping below, which is stated in the
comparison document. Nothing is tuned to the results.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from flare.benchmark import load_manifest  # noqa: E402
from flare.rules import RULES  # noqa: E402

BENCH = ROOT / "benchmark"
STOCK_RULE_IDS = {r.rule_id for r in RULES if r.origin == "slither"}
# Fixed, pattern-based mapping from other tools' outputs to FLARE categories (written before scoring).
SLITHER_STOCK_MAP = {
    "locked-ether": "Missing Recovery",            # P6
    "unchecked-transfer": "Transfer Logic",        # P4 (token variant)
    "calls-loop": "Withdrawal Failures",           # P5 (published pattern)
    "controlled-delegatecall": "Library Dependencies",
    "delegatecall-loop": "Library Dependencies",
}
MYTHRIL_SWC_MAP = {
    "113": "Withdrawal Failures",                  # DoS with failed call (multiple sends)
    "112": "Library Dependencies",                 # delegatecall to untrusted callee
    "104": "Transfer Logic",                       # unchecked call return value
}
CATEGORIES = ["Library Dependencies", "Withdrawal Failures", "Missing Recovery", "State Transitions", "Transfer Logic"]


def per_contract() -> list[dict]:
    rows = []
    for e in load_manifest(BENCH):
        flare = json.loads((BENCH / "results" / "blind-1" / "raw" / f"{e['id']}.json").read_text())
        myth_path = ROOT / "research" / "tool-comparison" / "results" / "mythril-1" / "raw" / f"{e['id']}.json"
        myth = json.loads(myth_path.read_text()) if myth_path.read_text().strip() else {"success": False, "issues": []}
        stock_detectors = sorted({f["detector"] for f in flare["findings"] if f["rule_id"] in STOCK_RULE_IDS}
                                 | {u["detector"] for u in flare["unclassified"]})
        swc = sorted({i["swc-id"] for i in myth.get("issues", [])})
        rows.append({
            "id": e["id"], "label": e["label"], "category": e.get("category") or e.get("safe_for"),
            "flare": sorted({f["category"] for f in flare["findings"]}),
            "slither_stock_detectors": stock_detectors,
            "slither_stock": sorted({SLITHER_STOCK_MAP[d] for d in stock_detectors if d in SLITHER_STOCK_MAP}),
            "mythril_ok": bool(myth.get("success")),
            "mythril_swc": swc,
            "mythril": sorted({MYTHRIL_SWC_MAP[s] for s in swc if s in MYTHRIL_SWC_MAP}),
        })
    return rows


def score(rows: list[dict], tool: str) -> dict:
    out = {}
    for cat in CATEGORIES:
        vuln = [r for r in rows if r["label"] == "vulnerable" and r["category"] == cat]
        controls = [r for r in rows if (r["label"] == "safe" and r["category"] == cat) or r["label"] == "clean"]
        out[cat] = {"detected": sum(cat in r[tool] for r in vuln), "vulnerable": len(vuln),
                    "false_alarms": sum(cat in r[tool] for r in controls), "controls": len(controls),
                    "missed": [r["id"] for r in vuln if cat not in r[tool]]}
    return out


if __name__ == "__main__":
    rows = per_contract()
    run = json.loads((ROOT / "research/tool-comparison/results/mythril-1/run.json").read_text())
    print(json.dumps({"mythril_version": run["version"], "mythril_execution_timeout_s": run["execution_timeout_s"],
                      "slither_version": "0.11.6 (from benchmark/results/blind-1)",
                      "mapping_slither_stock": SLITHER_STOCK_MAP, "mapping_mythril_swc": MYTHRIL_SWC_MAP,
                      "scores": {t: score(rows, t) for t in ("flare", "slither_stock", "mythril")},
                      "per_contract": rows}, indent=2, sort_keys=True))
