import json
from pathlib import Path

import pytest

from flare.engine import run_scan

FIX = Path(__file__).parent / "fixtures"
pytestmark = pytest.mark.slither


def test_classified_finding_carries_rule_evidence_and_recommendation():
    r = run_scan(FIX / "locked_ether.sol")
    f = r.findings[0]
    assert f.rule_id == "FL-MR-001" and f.rule_version == "1"
    assert f.classification == "classified"
    assert f.recommendation and f.evidence
    assert "research/patterns.md" in " ".join(f.evidence)


def test_unmapped_tool_findings_are_kept_as_unclassified_not_discarded():
    r = run_scan(FIX / "classification" / "only_unclassified.sol")
    assert r.status == "complete", r.error
    assert r.findings == []
    assert r.unclassified, "stock detector output must stay visible"
    assert {u.detector for u in r.unclassified} >= {"low-level-calls"}


def test_unclassified_findings_never_affect_the_overall_level():
    r = run_scan(FIX / "classification" / "only_unclassified.sol")
    assert r.overall_level() == "None found"


def test_unclassified_findings_carry_no_source_derived_text():
    r = run_scan(FIX / "classification" / "only_unclassified.sol")
    assert "zzPrivateName" not in json.dumps(r.to_dict()["unclassified"])
