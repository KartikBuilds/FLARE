from pathlib import Path

from flare.mapping import DETECTOR_MAP
from flare.models import SEVERITY_ORDER
from flare.rules import RULES

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = {"Library Dependencies", "State Transitions", "Transfer Logic", "Withdrawal Failures", "Missing Recovery"}


def test_rules_are_versioned_and_unique():
    assert RULES
    assert len({r.rule_id for r in RULES}) == len(RULES)
    assert len({r.detector for r in RULES}) == len(RULES)
    for r in RULES:
        assert r.version and r.rule_id.startswith("FL-")
        assert r.category in CATEGORIES
        assert r.severity in SEVERITY_ORDER
        assert r.title and r.recommendation and r.pattern


def test_every_rule_cites_evidence_that_exists():
    for r in RULES:
        assert r.evidence, r.rule_id
        for ref in r.evidence:
            path = ref.split("#")[0]
            assert (ROOT / path).is_file(), f"{r.rule_id}: {ref}"


def test_detector_map_is_derived_from_rules():
    assert DETECTOR_MAP == {r.detector: (r.category, r.severity) for r in RULES}


def _skip_until_all_detectors_exist():
    assert {r.category for r in RULES} == CATEGORIES
