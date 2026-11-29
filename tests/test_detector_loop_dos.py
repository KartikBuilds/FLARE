import pytest

from tests.helpers import findings_for

pytestmark = pytest.mark.slither
DETECTOR = "flare-withdraw-loop-dos"


@pytest.mark.parametrize("fixture", ["wf_pos_airdrop.sol","wf_pos_require_call.sol"])
def test_positive_fixture_is_flagged(fixture):
    found = [f for f in findings_for(fixture) if f.detector == DETECTOR]
    assert found, f"{DETECTOR} did not flag {fixture}"
    f = found[0]
    assert f.rule_id == "FL-WF-001" and f.line_start and f.recommendation and f.evidence


@pytest.mark.parametrize("fixture", ["wf_neg_no_loop.sol","wf_neg_bounded.sol","wf_neg_continue.sol","wf_neg_pull_alternative.sol"])
def test_negative_fixture_is_not_flagged(fixture):
    assert DETECTOR not in {f.detector for f in findings_for(fixture)}
